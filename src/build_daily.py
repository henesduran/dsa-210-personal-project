"""Build the daily table: one row per day, numbers only.

    python src/build_daily.py

Writes data/processed/daily.csv. Contains no titles, apps or tracks, so it is
safe to commit.
"""
import pandas as pd

from categorize import categorize_desktop
from load import REPO, load_desktop, load_phone, load_scrobbles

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
    music = load_scrobbles()

    daily = pd.DataFrame({
        "pc_active_h": per_day(desk, "duration") / 3600,
        "phone_h": per_day(phone, "duration") / 3600,
        "unlocks": per_day(unlocks),
        "scrobbles": per_day(music),
    }).join(desktop_by_activity(desk))

    # full calendar from first to last observed day, so gaps show up as empty rows
    days = pd.date_range(min(daily.index), max(daily.index)).date
    daily = daily.reindex(days).round(2)
    daily.index.name = "date"
    cols = ["pc_active_h"] + [f"{a}_h" for a in MAIN_ACTIVITIES] + ["pc_other_h", "phone_h", "unlocks", "scrobbles"]
    daily = daily[cols]

    out = REPO / "data" / "processed" / "daily.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out)

    print(f"{len(daily)} days -> {out.relative_to(REPO)}")
    print(daily.describe().loc[["count", "mean", "min", "max"]].round(1).to_string())


if __name__ == "__main__":
    main()
