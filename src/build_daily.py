"""Build the daily coverage table: one row per day, numbers only.

    python src/build_daily.py

Writes data/processed/daily_coverage.csv. Contains no titles, apps or tracks.
"""
import pandas as pd

from load import REPO, load_desktop, load_phone, load_scrobbles


def per_day(df, col=None):
    day = df["start"].dt.date
    return df.groupby(day)[col].sum() if col else df.groupby(day).size()


def main():
    desk = load_desktop()
    phone, unlocks = load_phone()
    music = load_scrobbles()

    daily = pd.DataFrame({
        "pc_active_h": per_day(desk, "duration") / 3600,
        "phone_h": per_day(phone, "duration") / 3600,
        "unlocks": per_day(unlocks),
        "scrobbles": per_day(music),
    })
    # full calendar from first to last observed day, so gaps show up as empty rows
    days = pd.date_range(min(daily.index), max(daily.index)).date
    daily = daily.reindex(days).round(2)
    daily.index.name = "date"

    out = REPO / "data" / "processed" / "daily_coverage.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out)

    print(f"{len(daily)} days -> {out.relative_to(REPO)}")
    print(daily.notna().sum().rename("days with data").to_string())
    print(daily.describe().loc[["mean", "min", "max"]].round(1).to_string())


if __name__ == "__main__":
    main()
