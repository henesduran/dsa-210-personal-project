"""Write a review sheet of the window titles the rules are least sure about.

    python scripts/make_label_sheet.py

Output: ../labels/review_titles.csv (outside the repo: it contains titles).
Fill activity_fix / context_fix only where the guess is wrong, then save it as
../labels/title_overrides.csv. Rows already in the overrides file are skipped.
"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from categorize import LABELS, OVERRIDES, categorize_desktop  # noqa: E402
from load import load_desktop  # noqa: E402

UNSURE_ACTIVITY = {"browsing", "other"}


def main(max_rows=150):
    desk = categorize_desktop(load_desktop())
    desk = desk[desk["app"] != "claude.exe"] 

    by_title = (desk.groupby(["app", "title", "activity", "context"])["duration"].sum() / 60).round(1)
    by_title = by_title.rename("minutes").reset_index().sort_values("minutes", ascending=False)
    total = by_title["minutes"].sum()

    unsure = by_title[by_title["activity"].isin(UNSURE_ACTIVITY) | (by_title["context"] == "other")]
    if OVERRIDES.exists():
        done = pd.read_csv(OVERRIDES, encoding="utf-8-sig")[["app", "title"]]
        unsure = unsure.merge(done, how="left", indicator=True).query("_merge == 'left_only'").drop(columns="_merge")
    sheet = unsure.head(max_rows).copy()
    sheet["activity_fix"] = ""
    sheet["context_fix"] = ""

    LABELS.mkdir(exist_ok=True)
    out = LABELS / "review_titles.csv"
    sheet.to_csv(out, index=False, encoding="utf-8-sig")  # utf-8-sig so Excel shows Turkish characters

    print(f"Rule-labelled with confidence: {100 - unsure['minutes'].sum() / total * 100:.1f}% of non-Claude-app time")
    print(f"Review sheet: {len(sheet)} rows covering {sheet['minutes'].sum() / total * 100:.1f}% of that time -> {out}")


if __name__ == "__main__":
    main()
