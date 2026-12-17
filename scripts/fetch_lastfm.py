"""
Fetch full Last.fm scrobble history into a CSV.

Usage:
    python scripts/fetch_lastfm.py --user YOUR_USERNAME --key YOUR_API_KEY
    python scripts/fetch_lastfm.py --user YOUR_USERNAME --key YOUR_API_KEY --from 2026-09-01

Output: ../raw/lastfm/scrobbles_YYYY-MM-DD.csv (outside the repo) (one row per scrobble, UTC timestamps)
Stdlib only, no pip install needed.
"""
import argparse
import csv
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://ws.audioscrobbler.com/2.0/"
FIELDS = ["uts", "timestamp_utc", "artist", "artist_mbid", "track", "track_mbid",
          "album", "album_mbid", "loved"]


RETRYABLE = {8, 11, 16, 29}  # Last.fm: backend error, service offline, temporary, rate limit


def call(params, retries=5):
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "dsa210-personal-project"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                data = json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            # Last.fm puts the real reason in the JSON body of 4xx/5xx responses
            try:
                data = json.loads(e.read().decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                data = {"error": None, "message": f"HTTP {e.code} {e.reason}"}
            if data.get("error") not in RETRYABLE and e.code < 500:
                raise SystemExit(f"Last.fm error {data.get('error')}: {data.get('message')}")
        except (urllib.error.URLError, TimeoutError) as e:
            data = {"error": None, "message": str(e)}
        if "error" not in data:
            return data
        if data["error"] is not None and data["error"] not in RETRYABLE:
            raise SystemExit(f"Last.fm error {data['error']}: {data.get('message')}")
        wait = 2 ** attempt
        print(f"  retry {attempt + 1}/{retries} in {wait}s ({data.get('message')})")
        time.sleep(wait)
    raise SystemExit("Too many failures, try again later.")


def row_from(t):
    if t.get("@attr", {}).get("nowplaying") == "true":
        return None  # currently playing, has no timestamp
    uts = int(t["date"]["uts"])
    artist = t.get("artist", {})
    return {
        "uts": uts,
        "timestamp_utc": datetime.fromtimestamp(uts, tz=timezone.utc).isoformat(),
        "artist": artist.get("name") or artist.get("#text", ""),
        "artist_mbid": artist.get("mbid", ""),
        "track": t.get("name", ""),
        "track_mbid": t.get("mbid", ""),
        "album": t.get("album", {}).get("#text", ""),
        "album_mbid": t.get("album", {}).get("mbid", ""),
        "loved": t.get("loved", "0"),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--from", dest="since", help="YYYY-MM-DD, optional lower bound")
    ap.add_argument("--out", default=f"../raw/lastfm/scrobbles_{datetime.now():%Y-%m-%d}.csv")
    args = ap.parse_args()

    base = {"method": "user.getrecenttracks", "user": args.user, "api_key": args.key,
            "format": "json", "limit": 200, "extended": 1}
    if args.since:
        base["from"] = int(datetime.strptime(args.since, "%Y-%m-%d")
                           .replace(tzinfo=timezone.utc).timestamp())

    first = call({**base, "page": 1})
    meta = first["recenttracks"]["@attr"]
    total_pages, total = int(meta["totalPages"]), int(meta["total"])
    print(f"{total} scrobbles across {total_pages} pages")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    seen, n = set(), 0
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        for page in range(1, total_pages + 1):
            data = first if page == 1 else call({**base, "page": page})
            tracks = data["recenttracks"].get("track", [])
            if isinstance(tracks, dict):
                tracks = [tracks]
            for t in tracks:
                r = row_from(t)
                if r is None:
                    continue
                key = (r["uts"], r["artist"], r["track"])
                if key in seen:  # pages can overlap if you scrobble mid-run
                    continue
                seen.add(key)
                w.writerow(r)
                n += 1
            print(f"  page {page}/{total_pages}  rows so far: {n}")
            time.sleep(0.25)  # stay well under the rate limit

    print(f"Done: {n} rows -> {out.resolve()}")


if __name__ == "__main__":
    main()
