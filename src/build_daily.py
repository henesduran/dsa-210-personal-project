"""Build the daily table: one row per day, numbers only.

    python src/build_daily.py

Writes data/processed/daily.csv. Contains no titles, apps or tracks, so it is
safe to commit.
"""
import pandas as pd

from categorize import categorize_desktop
from claude_labels import label_turns
from load import REPO, load_desktop, load_music, load_phone

# desktop activities that get their own column; everything else goes to pc_other_h
MAIN_ACTIVITIES = ["ai_chat", "coding", "study_material"]


def per_day(df, col=None):
    day = df["start"].dt.date
    return df.groupby(day)[col].sum() if col else df.groupby(day).size()


def desktop_by_activity(desk):
    """Hours per day for each main activity, plus the remainder."""
    act = desk["activity"].where(desk["activity"].isin(MAIN_ACTIVITIES), "pc_other")
    hours = desk.groupby([desk["start"].dt.date, act])["duration"].sum().unstack(fill_value=0) / 3600
    return hours.rename(columns=lambda c: f"{c}_h")


def main():
    desk = categorize_desktop(load_desktop())
    phone, unlocks = load_phone()
    music = load_music()
    claude = label_turns(desk)

    daily = pd.DataFrame({
        "pc_active_h": per_day(desk, "duration") / 3600,
        "phone_h": per_day(phone, "duration") / 3600,
        "unlocks": per_day(unlocks),
        "music_plays": per_day(music),
        "claude_msgs": per_day(claude.rename(columns={"ts": "start"})),
    }).join(desktop_by_activity(desk))

    # full calendar from first to last observed day
    days = pd.date_range(min(daily.index), max(daily.index)).date
    daily = daily.reindex(days)
    # Inside a source's coverage, a day with no events is a real zero (e.g. no
    # Claude messages that day). Outside it there is no data, so it stays empty.
    for col in daily:
        first, last = daily[col].first_valid_index(), daily[col].last_valid_index()
        daily.loc[first:last, col] = daily.loc[first:last, col].fillna(0)
    daily = daily.round(2)
    daily.index.name = "date"
    cols = ["pc_active_h"] + [f"{a}_h" for a in MAIN_ACTIVITIES] + ["pc_other_h", "phone_h", "unlocks", "music_plays", "claude_msgs"]
    daily = daily[cols]

    out = REPO / "data" / "processed" / "daily.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out)

    # messages per day and course, kept long so new courses don't add columns
    by_course = (claude.groupby([claude["ts"].dt.date.rename("date"), "context"]).size()
                 .rename("claude_msgs").reset_index())
    by_course.to_csv(out.parent / "claude_msgs_by_course.csv", index=False)
    src = claude["source"].value_counts(normalize=True).mul(100).round(1)
    print("Claude message labels by source (%):", src.to_dict())

    print(f"{len(daily)} days -> {out.relative_to(REPO)}")
    print(daily.describe().loc[["count", "mean", "min", "max"]].round(1).to_string())


if __name__ == "__main__":
    main()
