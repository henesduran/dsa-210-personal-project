"""
Load raw exports into tidy DataFrames in local time.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

TZ = "Europe/Istanbul"
REPO = Path(__file__).resolve().parents[1]
RAW = REPO.parent / "raw"


def latest(pattern):
    """Newest file matching pattern under RAW (dates in file names sort correctly)."""
    files = sorted(RAW.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No file matching {RAW / pattern}")
    return files[-1]


def _events(bucket):
    df = pd.json_normalize(bucket.get("events", []))
    if df.empty:
        return df
    df["start"] = pd.to_datetime(df["timestamp"], utc=True, format="ISO8601").dt.tz_convert(TZ)
    df["end"] = df["start"] + pd.to_timedelta(df["duration"], unit="s")
    df.columns = [c.replace("data.", "") for c in df.columns]
    return df.drop(columns=["timestamp", "id"], errors="ignore").sort_values("start").reset_index(drop=True)


def load_aw(path):
    """Return {bucket name without hostname: events DataFrame}."""
    buckets = json.loads(Path(path).read_text(encoding="utf-8"))["buckets"]
    return {bid.split("_")[0]: _events(b) for bid, b in buckets.items()}


def clip_to_active(win, afk):
    """Keep only the parts of window events that overlap not-afk periods.

    ActivityWatch keeps logging the focused window while I'm away, and the PC
    often sits on the lock screen for hours, so raw window time overstates use.
    Both inputs are sorted interval lists, so one forward sweep is enough.
    """
    act = afk[afk["status"] == "not-afk"].sort_values("start")
    a_s = act["start"].values.astype("datetime64[ns]")
    a_e = act["end"].values.astype("datetime64[ns]")
    w_s = win["start"].values.astype("datetime64[ns]")
    w_e = win["end"].values.astype("datetime64[ns]")

    rows, j0 = [], 0
    for i in range(len(win)):
        while j0 < len(a_e) and a_e[j0] <= w_s[i]:  # active periods that ended before this window
            j0 += 1
        j = j0
        while j < len(a_s) and a_s[j] < w_e[i]:      # every active period overlapping this window
            s, e = max(w_s[i], a_s[j]), min(w_e[i], a_e[j])
            if e > s:
                rows.append((i, s, e))
            j += 1

    idx = [r[0] for r in rows]
    out = win.iloc[idx].copy()
    out["start"] = pd.to_datetime(np.array([r[1] for r in rows])).tz_localize("UTC").tz_convert(TZ)
    out["end"] = pd.to_datetime(np.array([r[2] for r in rows])).tz_localize("UTC").tz_convert(TZ)
    out["duration"] = (out["end"] - out["start"]).dt.total_seconds()
    return out.reset_index(drop=True)


def load_desktop():
    """Active (non-AFK, non-lock-screen) desktop window events."""
    aw = load_aw(latest("activitywatch/desktop_*.json"))
    win = aw["aw-watcher-window"]
    win = win[win["app"] != "LockApp.exe"]
    return clip_to_active(win, aw["aw-watcher-afk"])


def load_phone():
    """Phone foreground-app events and unlock events."""
    aw = load_aw(latest("activitywatch/mobile_*.json"))
    return aw["aw-watcher-android"], aw["aw-watcher-android-unlock"]


def load_scrobbles():
    s = pd.read_csv(latest("lastfm/scrobbles_*.csv"))
    s["start"] = pd.to_datetime(s["uts"], unit="s", utc=True).dt.tz_convert(TZ)
    return s.sort_values("start").reset_index(drop=True)
