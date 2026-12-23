"""Put the derived tables into site/template.html and write docs/index.html (GitHub Pages).

    python src/exam_model.py     (once, takes about a minute)
    python src/build_site.py

The page recomputes its tests in the browser from the daily numbers embedded here.
"""
import base64
import json

import pandas as pd

from exam_effects import clusters, per_cluster, sign_flip_p, summary
from exam_model import DATA

ROOT = DATA.parent
MEASURES = {
    "claude_msgs": ("Claude messages", "{:.0f}"), "ai_chat_h": ("AI chat on laptop", "{:.1f} h"),
    "study_material_h": ("Course material", "{:.1f} h"), "focus_max_min": ("Longest focus block", "{:.0f} min"),
    "pc_active_h": ("Total laptop time", "{:.1f} h"), "quiet_duration_h": ("Overnight silence", "{:.1f} h"),
    "music_plays": ("Songs played", "{:.0f}"), "quiet_start_h": ("When silence starts", "clock"),
    "interruption_rate_per_h": ("Phone breaks per work hour", "{:.1f}"),
    "app_switches_per_h": ("App switches per hour", "{:.0f}"), "phone_h": ("Phone time", "{:.1f} h"),
    "coding_h": ("Coding", "{:.1f} h"), "unlocks": ("Phone unlocks", "{:.0f}"),
    "music_repeat_rate": ("Songs repeated that day", "pct"), "pc_other_h": ("Other laptop use", "{:.1f} h"),
    "focus_median_min": ("Typical focus block", "{:.1f} min"), "focus_blocks_20m": ("Focus blocks over 20 min", "{:.1f}"),
    "deep_work_share": ("Laptop time in long blocks", "pct"), "phone_interruptions": ("Phone breaks during work", "{:.0f}"),
    "return_gap_median_s": ("Time to return to work", "{:.0f} s"), "quiet_end_h": ("When silence ends", "clock"),
    "music_sessions": ("Listening sessions", "{:.1f}"), "music_session_median_tracks": ("Songs per session", "{:.1f}"),
    "music_during_work_share": ("Songs played while working", "pct"),
}


def show(value, how):
    if how == "clock":
        return f"{int(value):02d}:{round(value % 1 * 60):02d}"
    return f"{value * 100:.0f}%" if how == "pct" else how.format(value)


def main():
    daily = pd.read_csv(DATA / "processed" / "features_daily.csv", index_col="date", parse_dates=True)
    daily = daily[daily["pc_active_h"].notna()]
    grid = pd.read_csv(DATA / "processed" / "grid_5min.csv", parse_dates=["date"], index_col="date")["slots"]
    exams = pd.read_csv(DATA / "exams.csv", parse_dates=["date"])
    model = json.loads((DATA / "processed" / "exam_model.json").read_text())
    assert (grid.index == daily.index).all()
    # every measure in the table is reported, whatever its result
    assert set(MEASURES) == set(daily.columns) - {"is_exam_day", "is_pre_exam_3d", "days_to_next_exam"}

    # share of the change that is about the examined course
    msgs = (pd.read_csv(DATA / "processed" / "claude_msgs_by_course.csv", parse_dates=["date"])
            .pivot(index="date", columns="context", values="claude_msgs").reindex(daily.index).fillna(0))
    own = []
    for i, (a, b) in enumerate(clusters(exams["date"])):
        courses = exams.loc[exams["date"].between(a, b), "course"].unique()
        mine = msgs[courses].sum(axis=1)
        own.append([per_cluster(s, exams["date"])["diff"][i] for s in (mine, msgs.sum(axis=1) - mine)])
    own = pd.DataFrame(own)

    stats = summary(daily, {k: k for k in MEASURES}, exams["date"]).sort_values("diff_in_sd", ascending=False)
    flat = [{"name": MEASURES[r.measure][0], "sd": round(r.diff_in_sd, 3),
             "w": show(r.window, MEASURES[r.measure][1]), "n": show(r.nearby, MEASURES[r.measure][1]),
             "pass": bool(max(r.p_sign_flip, r.p_weekday_adj, r.p_shifted_calendar) < 0.05)}
            for r in stats.itertuples()]

    near = set().union(*[pd.date_range(a - pd.Timedelta(days=3), b) for a, b in clusters(exams["date"])])
    ai = grid.map(lambda s: s.count("a") / 12)
    (tn, fp), (fn, tp) = model["confusion"]
    data = {
        "days": [f"{d:%Y-%m-%d}" for d in grid.index], "slots": list(grid),
        "exams": [{"date": f"{e.date:%Y-%m-%d}", "course": e.course} for e in exams.itertuples()],
        "m": {k: list(daily[k]) for k in ("claude_msgs", "ai_chat_h", "coding_h", "study_material_h")},
        "quiet": [None if pd.isna(a) else [a, b] for a, b in zip(daily["quiet_start_h"], daily["quiet_end_h"])],
        "own": own.round(1).values.tolist(), "flat": flat, "cm": model["confusion"],
        "v": {"quiet_h": f"{daily['quiet_duration_h'].mean():.1f}", "ai_pile": round(ai["2026-11-08":].sum()),
              "ai_win": f"{ai[ai.index.isin(near)].mean():.1f}", "ai_oth": f"{ai[~ai.index.isin(near)].mean():.1f}",
              "own": round(own[0].mean()), "rest": round(own[1].mean()),
              "hit": tp, "hitn": tp + fn, "ok": tn, "okn": tn + fp,
              "bal": f"{model['balanced_accuracy'] * 100:.0f}%",
              "fake": f"{sum(model['fake_scores']) / len(model['fake_scores']) * 100:.0f}%"},
    }
    html = (ROOT / "site" / "template.html").read_text(encoding="utf-8")
    html = html.replace("__FONT__", base64.b64encode((ROOT / "site" / "archivo.woff2").read_bytes()).decode())
    html = html.replace("__DATA__", json.dumps(data, separators=(",", ":")))
    html = html.replace("__JS__", (ROOT / "site" / "page.js").read_text(encoding="utf-8"))
    out = ROOT / "docs" / "index.html"
    out.write_text(html, encoding="utf-8", newline="\n")
    print(f"{out.relative_to(ROOT)} {len(html) // 1024} KB; examined course p={sign_flip_p(own[0]):.3f}, rest p={sign_flip_p(own[1]):.3f}")
    print(data["v"])
    print(len(flat), "measures, passing all checks:", [f["name"] for f in flat if f["pass"]])


if __name__ == "__main__":
    main()
