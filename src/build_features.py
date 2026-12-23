"""Build event-level daily features and course-level desktop breakdown.

    python src/build_features.py

Reads raw exports via load.py + data/exams.csv + data/processed/daily.csv and writes:
- data/processed/features_daily.csv   (daily.csv + attention, quiet window, music, exam window features)
- data/processed/desktop_by_course.csv (hours per day, course context, and activity)

Contains no raw titles, apps, or track names, so it is safe to commit.
"""
import numpy as np
import pandas as pd

from categorize import categorize_desktop
from load import REPO, TZ, load_desktop, load_music, load_phone

WORK_ACTS = {"ai_chat", "coding", "study_material"}


def _merge_intervals(intervals, max_gap_s=0):
    """Merge sorted (start, end) Timestamp pairs separated by <= max_gap_s."""
    if not intervals:
        return []
    merged = [list(intervals[0])]
    for s, e in intervals[1:]:
        if (s - merged[-1][1]).total_seconds() <= max_gap_s:
            if e > merged[-1][1]:
                merged[-1][1] = e
        else:
            merged.append([s, e])
    return [(s, e) for s, e in merged]


def desktop_focus_features(desk):
    """Compute daily app-switch rate and uninterrupted work-block metrics."""
    d = desk.sort_values("start").reset_index(drop=True)
    d["date"] = d["start"].dt.date

    # App switches: consecutive events with different app and gap <= 5 min
    gap_s = (d["start"] - d["end"].shift()).dt.total_seconds()
    is_switch = (d["app"] != d["app"].shift()) & (gap_s <= 300)
    switches = d.groupby("date").apply(lambda g: is_switch.loc[g.index].sum(), include_groups=False)
    active_h = d.groupby("date")["duration"].sum() / 3600
    app_switches_per_h = (switches / active_h.replace(0, np.nan)).rename("app_switches_per_h")

    # Merge consecutive same-activity events (gap <= 30s) into blocks
    new_block = (d["activity"] != d["activity"].shift()) | (gap_s > 30) | gap_s.isna()
    d["block_id"] = new_block.cumsum()
    blocks = d.groupby("block_id", as_index=False).agg(
        start=("start", "min"),
        end=("end", "max"),
        activity=("activity", "first"),
        active_s=("duration", "sum"),
    )
    blocks["date"] = blocks["start"].dt.date
    work = blocks[blocks["activity"].isin(WORK_ACTS) & (blocks["active_s"] >= 10)].copy()
    work["active_min"] = work["active_s"] / 60.0

    # Median block duration over blocks >= 2 min (ignores brief alt-tab flickers)
    substantial = work[work["active_min"] >= 2.0]
    focus_median_min = substantial.groupby("date")["active_min"].median().rename("focus_median_min")
    focus_max_min = work.groupby("date")["active_min"].max().rename("focus_max_min")
    deep_blocks = work[work["active_min"] >= 20.0]
    focus_blocks_20m = deep_blocks.groupby("date").size().rename("focus_blocks_20m")
    deep_h = deep_blocks.groupby("date")["active_s"].sum() / 3600
    deep_work_share = (deep_h / active_h.replace(0, np.nan)).rename("deep_work_share")

    out = pd.concat([app_switches_per_h, focus_median_min, focus_max_min, focus_blocks_20m, deep_work_share], axis=1)
    out["focus_blocks_20m"] = out["focus_blocks_20m"].fillna(0)
    out["deep_work_share"] = out["deep_work_share"].fillna(0)
    return out, work


def interruption_features(desk, work_blocks, unlocks):
    """Count phone unlocks that interrupt active desktop work (>= 5 min blocks)."""
    phone_days = set(unlocks["start"].dt.date)
    desk_days = set(desk["start"].dt.date)
    both_days = sorted(phone_days & desk_days)
    if not both_days:
        return pd.DataFrame()

    long_work = work_blocks[work_blocks["active_min"] >= 5.0].sort_values("start").reset_index(drop=True)
    w_s = long_work["start"].values.astype("datetime64[ns]")
    w_e = long_work["end"].values.astype("datetime64[ns]")

    d_s = desk["start"].values.astype("datetime64[ns]")
    d_e = desk["end"].values.astype("datetime64[ns]")

    # Deduplicate unlocks within 60s of each other
    u_times = unlocks["start"].sort_values().reset_index(drop=True)
    dedup_u = []
    for ts in u_times:
        if not dedup_u or (ts - dedup_u[-1]).total_seconds() > 60:
            dedup_u.append(ts)

    rows = []
    for ts in dedup_u:
        t_ns = np.datetime64(ts.tz_convert("UTC").tz_localize(None), "ns")
        # Check if unlock occurs inside a work block (after first 30s) or within 60s after it ends
        in_block = (w_s + np.timedelta64(30, "s") <= t_ns) & (t_ns <= w_e + np.timedelta64(60, "s"))
        if not in_block.any():
            continue
        # Measure laptop pause around this unlock (between last desktop event <= t+5s and next > t)
        prev_idx = np.searchsorted(d_s, t_ns + np.timedelta64(5, "s"), side="right") - 1
        next_idx = np.searchsorted(d_s, t_ns, side="right")
        pause_s = np.nan
        if prev_idx >= 0 and next_idx < len(d_s):
            gap = (d_s[next_idx] - d_e[prev_idx]) / np.timedelta64(1, "s")
            if 1 <= gap <= 1800:  # exclude >30m breaks (likely end of session)
                pause_s = float(gap)
        rows.append({"date": ts.date(), "pause_s": pause_s})

    intr = pd.DataFrame(rows)
    work_h = desk[desk["activity"].isin(WORK_ACTS)].groupby(desk["start"].dt.date)["duration"].sum() / 3600

    res = pd.DataFrame(index=both_days)
    if not intr.empty:
        res["phone_interruptions"] = intr.groupby("date").size().reindex(both_days, fill_value=0)
        res["return_gap_median_s"] = intr.groupby("date")["pause_s"].median().reindex(both_days)
    else:
        res["phone_interruptions"] = 0
        res["return_gap_median_s"] = np.nan
    res["interruption_rate_per_h"] = res["phone_interruptions"] / work_h.reindex(both_days).replace(0, np.nan)
    return res


def quiet_features(desk, phone, music):
    """Longest overnight gap with laptop, phone and music all silent: a proxy for sleep, not sleep.

    Only computed from the day after phone coverage begins so a missing device
    is never mistaken for sleep.
    """
    phone_start = phone["start"].dt.date.min()
    desk_end = desk["start"].dt.date.max()
    phone_end = phone["start"].dt.date.max()
    last_day = min(desk_end, phone_end)

    # Combine active intervals across laptop, phone (>=5s foreground), and music (3-min play)
    p_sig = phone[phone["duration"] >= 5]
    all_iv = (
        list(zip(desk["start"], desk["end"]))
        + list(zip(p_sig["start"], p_sig["end"]))
        + [(s, s + pd.Timedelta(minutes=3)) for s in music["start"]]
    )
    all_iv.sort(key=lambda x: x[0])
    merged = _merge_intervals(all_iv, max_gap_s=0)

    # Quiet gaps between consecutive active intervals
    gaps = [(merged[i][1], merged[i + 1][0]) for i in range(len(merged) - 1)]

    days = pd.date_range(pd.Timestamp(phone_start) + pd.Timedelta(days=1), last_day).date
    rows = []
    for d in days:
        win_lo = pd.Timestamp(d, tz=TZ) - pd.Timedelta(hours=3)   # D-1 21:00
        win_hi = pd.Timestamp(d, tz=TZ) + pd.Timedelta(hours=14)  # D   14:00
        midnight = pd.Timestamp(d, tz=TZ)
        best = None
        best_dur = 0.0
        for gs, ge in gaps:
            if ge <= win_lo or gs >= win_hi:
                continue
            dur_h = (ge - gs).total_seconds() / 3600.0
            mid = gs + (ge - gs) / 2
            # Night gap: midpoint between D-1 22:00 and D 12:00, duration 3h..14h
            if (midnight - pd.Timedelta(hours=2)) <= mid <= (midnight + pd.Timedelta(hours=12)):
                if 3.0 <= dur_h <= 14.0 and dur_h > best_dur:
                    best_dur = dur_h
                    best = (gs, ge, dur_h)
        if best is not None:
            gs, ge, dur_h = best
            rows.append({
                "date": d,
                "quiet_start_h": (gs - midnight).total_seconds() / 3600.0,
                "quiet_end_h": (ge - midnight).total_seconds() / 3600.0,
                "quiet_duration_h": dur_h,
            })
    return pd.DataFrame(rows).set_index("date") if rows else pd.DataFrame()


def music_features(music, desk):
    """Compute daily music listening session, repeat, and work-overlap metrics."""
    m = music.sort_values("start").reset_index(drop=True)
    m["date"] = m["start"].dt.date
    gap_s = (m["start"] - m["start"].shift()).dt.total_seconds()
    m["session_id"] = (gap_s.isna() | (gap_s > 1200)).cumsum()  # 20-min session gap

    sess_counts = m.groupby(["date", "session_id"]).size().rename("tracks").reset_index()
    music_sessions = sess_counts.groupby("date").size().rename("music_sessions")
    music_session_median_tracks = sess_counts.groupby("date")["tracks"].median().rename("music_session_median_tracks")

    # Same-day repeat rate
    m["track_key"] = m["artist"].fillna("") + "|" + m["title"].fillna("")
    is_rep = m.groupby("date")["track_key"].transform(lambda s: s.duplicated(keep="first"))
    music_repeat_rate = is_rep.groupby(m["date"]).mean().rename("music_repeat_rate")

    # No new-artist rate: Last.fm and the phone spell artists differently, so that
    # number jumps at the 18 Nov source switch without any change in listening.

    # Share of plays during active desktop work (+-60s)
    w_desk = desk[desk["activity"].isin(WORK_ACTS)]
    w_s = w_desk["start"].values.astype("datetime64[ns]") - np.timedelta64(60, "s")
    w_e = w_desk["end"].values.astype("datetime64[ns]") + np.timedelta64(60, "s")
    m_ns = m["start"].values.astype("datetime64[ns]")
    during_work = []
    for t in m_ns:
        idx = np.searchsorted(w_s, t, side="right") - 1
        during_work.append(1.0 if (idx >= 0 and t <= w_e[idx]) else 0.0)
    m["during_work"] = during_work
    # Only defined on days where laptop is covered
    desk_days = set(desk["start"].dt.date)
    work_share = m[m["date"].isin(desk_days)].groupby("date")["during_work"].mean().rename("music_during_work_share")

    return pd.concat([
        music_sessions, music_session_median_tracks, music_repeat_rate,
        work_share
    ], axis=1)


def exam_window_features(dates, exams):
    """Add exam proximity and clustered exam-window flags (exams <3 days apart = 1 cluster)."""
    ex = exams.sort_values("date").reset_index(drop=True)
    ex["date_d"] = ex["date"].dt.date
    ex["cluster"] = (ex["date"].diff().dt.days.fillna(99) > 3).cumsum()

    exam_dates = set(ex["date_d"])
    # Pre-exam window: 1 to 3 days before any exam (excluding exam days themselves if desired,
    # or union of [exam_date - 3d, exam_date - 1d] minus other exam days)
    pre_window_dates = set()
    for ed in ex["date_d"]:
        for k in (1, 2, 3):
            cand = (pd.Timestamp(ed) - pd.Timedelta(days=k)).date()
            if cand not in exam_dates:
                pre_window_dates.add(cand)

    ex_sorted = sorted(exam_dates)
    days_to_next = []
    for d in dates:
        future = [ed for ed in ex_sorted if ed >= d]
        days_to_next.append((future[0] - d).days if future else np.nan)

    return pd.DataFrame({
        "is_exam_day": [1 if d in exam_dates else 0 for d in dates],
        "is_pre_exam_3d": [1 if d in pre_window_dates else 0 for d in dates],
        "days_to_next_exam": days_to_next,
    }, index=dates)


def main():
    daily = pd.read_csv(REPO / "data" / "processed" / "daily.csv", index_col="date")
    daily.index = pd.to_datetime(daily.index).date
    exams = pd.read_csv(REPO / "data" / "exams.csv", parse_dates=["date"])

    desk = categorize_desktop(load_desktop())
    phone, unlocks = load_phone()
    music = load_music()

    focus_df, work_blocks = desktop_focus_features(desk)
    intr_df = interruption_features(desk, work_blocks, unlocks)
    quiet_df = quiet_features(desk, phone, music)
    music_df = music_features(music, desk)
    exam_df = exam_window_features(daily.index, exams)

    feat = daily.join([focus_df, intr_df, quiet_df, music_df, exam_df])
    feat.index.name = "date"
    feat = feat.round(3)

    out_feat = REPO / "data" / "processed" / "features_daily.csv"
    feat.to_csv(out_feat)

    # Course-level desktop hours breakdown
    desk["date"] = desk["start"].dt.date
    by_course = (
        desk.groupby(["date", "context", "activity"])["duration"]
        .sum()
        .div(3600)
        .round(4)
        .rename("hours")
        .reset_index()
    )
    out_course = REPO / "data" / "processed" / "desktop_by_course.csv"
    by_course.to_csv(out_course, index=False)

    print(f"Saved {feat.shape} -> {out_feat.relative_to(REPO)}")
    print(f"Saved {len(by_course)} rows -> {out_course.relative_to(REPO)}")
    print("\nFeature summary (non-null counts & means):")
    new_cols = [c for c in feat.columns if c not in daily.columns]
    print(feat[new_cols].describe().loc[["count", "mean", "std", "min", "max"]].round(2).to_string())


if __name__ == "__main__":
    main()
