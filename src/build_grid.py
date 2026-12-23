"""Compress the semester into five-minute slots (one letter per slot).

    python src/build_grid.py

Writes data/processed/grid_5min.csv: one row per day, 288 letters per day.
  a AI chat   c coding   m course material   o other laptop use
  s phone feeds and video   p other phone use   . nothing on
  ? laptop idle and phone not logged yet (before 7 Nov)   blank: not logged at all
A slot gets the category with most seconds in it, if anything was on for 30+ s.
No app names, titles or sites.
"""
import numpy as np
import pandas as pd

from categorize import categorize_desktop
from load import REPO, TZ, load_desktop, load_phone

SLOTS, SLOT_S = 288, 300
LAPTOP = {"ai_chat": "a", "coding": "c", "study_material": "m"}
AI_APPS = {"Claude", "ChatGPT", "Gemini"}
FEED_APPS = {"TikTok", "Instagram", "YouTube ReVanced", "YouTube", "X", "Reddit", "LinkedIn"}
LETTERS = "acmosp"


def add(seconds, day0, starts, ends, letters):
    """Spread each event's seconds over the five-minute slots it touches."""
    for s, e, c in zip((starts - day0).dt.total_seconds(), (ends - day0).dt.total_seconds(), letters):
        k = LETTERS.index(c)
        i = int(s // SLOT_S)
        while i * SLOT_S < e and i < len(seconds):
            if i >= 0:
                seconds[i, k] += max(0, min(e, (i + 1) * SLOT_S) - max(s, i * SLOT_S))
            i += 1


def main():
    desk = categorize_desktop(load_desktop())
    phone, _ = load_phone()
    first = desk["start"].min().normalize()
    days = pd.date_range(first.tz_localize(None), desk["end"].max().tz_localize(None).normalize())

    seconds = np.zeros((len(days) * SLOTS, len(LETTERS)))
    add(seconds, first, desk["start"], desk["end"], desk["activity"].map(LAPTOP).fillna("o"))
    add(seconds, first, phone["start"], phone["end"],
        ["a" if a in AI_APPS else "s" if a in FEED_APPS else "p" for a in phone["app"]])

    slot = lambda t: int((t - first).total_seconds() // SLOT_S)
    out = np.array(list(LETTERS))[seconds.argmax(axis=1)]
    out[seconds.sum(axis=1) < 30] = "."
    idle = out == "."
    out[: slot(phone["start"].min())][idle[: slot(phone["start"].min())]] = "?"
    out[: slot(desk["start"].min())] = " "
    out[slot(max(desk["end"].max(), phone["end"].max())) + 1:] = " "

    grid = pd.DataFrame({"date": days.date, "slots": ["".join(r) for r in out.reshape(len(days), SLOTS)]})
    path = REPO / "data" / "processed" / "grid_5min.csv"
    grid.to_csv(path, index=False)
    print(f"{len(grid)} days x {SLOTS} slots -> {path.relative_to(REPO)}")
    print(pd.Series(out).value_counts().to_string())


if __name__ == "__main__":
    main()
