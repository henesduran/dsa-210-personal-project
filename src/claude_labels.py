"""Label every message I sent to Claude with the course (context) it was about.

Three sources of evidence, tried in order for each message:

1. content  - keywords in my message plus Claude's reply (the reply is long
              and on-topic, my messages are often just "devam et").
2. carried  - no keywords in this turn: take the label of the nearest labelled
              turn in the same conversation (topics rarely switch mid-chat).
              If no turn in the conversation has keywords, use its title.
3. screen   - deleted conversations come with timestamps but no text. For
              those, look at which course was on my screen +-10 minutes
              around the message. Checked against messages whose content we
              do know (see `validate_screen`).

Anything still unknown is "other". Conversation names and message text never
leave this module; the output is timestamps, labels and label sources only.
"""
import json
import re
import zipfile

import pandas as pd

from categorize import CONTEXT_RULES
from load import RAW, TZ

# The title rules work on chat text too, except "step": it marks Google's STEP
# internship in a window title but appears in every "step by step" in a reply.
TEXT_RULES = [(re.compile(p.replace(r"|\bstep\b", ""), re.I), c) for p, c in CONTEXT_RULES]
MIN_SHARE = 0.6               # winning course must hold >= 60% of keyword hits
SCREEN_WINDOW = pd.Timedelta(minutes=10)


def keyword_label(text):
    """Course with most keyword hits in `text`, or None if no clear winner."""
    hits = {}
    for pattern, course in TEXT_RULES:
        n = len(pattern.findall(text or ""))
        if n:
            hits[course] = hits.get(course, 0) + n
    if not hits:
        return None
    best = max(hits, key=hits.get)
    return best if hits[best] / sum(hits.values()) >= MIN_SHARE else None


def _load_merged_convs():
    """Merge all Claude conversation exports so deleted chats from older exports are preserved."""
    zips = sorted(RAW.glob("claude/conversations-*.zip"), key=lambda p: p.stat().st_mtime)
    if not zips:
        raise FileNotFoundError(f"No Claude exports under {RAW / 'claude'}")
    by_id = {}
    for zp in zips:
        with zipfile.ZipFile(zp) as z:
            for c in json.loads(z.read("conversations.json")):
                cid = c["uuid"]
                prev = by_id.get(cid)
                # Prefer newer export when it has at least as many messages (or if prev was empty)
                if prev is None or len(c["chat_messages"]) >= len(prev["chat_messages"]):
                    by_id[cid] = c
    return list(by_id.values())


def load_turns():
    """One row per message I sent: conversation id, time, content-based label."""
    convs = _load_merged_convs()

    rows = []
    for c in convs:
        msgs = c["chat_messages"]
        deleted = not c["name"] and not any((m.get("text") or "").strip() for m in msgs)
        title_label = keyword_label(f"{c['name'] or ''} {c.get('summary') or ''}")
        for i, m in enumerate(msgs):
            if m["sender"] != "human":
                continue
            nxt = msgs[i + 1] if i + 1 < len(msgs) else None
            reply = nxt.get("text", "") if nxt and nxt["sender"] == "assistant" else ""
            rows.append({
                "conv": c["uuid"],
                "ts": pd.Timestamp(m["created_at"]).tz_convert(TZ),
                "deleted": deleted,
                "content_label": keyword_label(f"{m.get('text') or ''} {reply[:4000]}"),
                "title_label": title_label,
            })
    return pd.DataFrame(rows).sort_values(["conv", "ts"]).reset_index(drop=True)


def screen_label(ts, screen):
    """Course most on screen within +-SCREEN_WINDOW of `ts`, or None."""
    lo, hi = ts - SCREEN_WINDOW, ts + SCREEN_WINDOW
    w = screen[(screen["end"] > lo) & (screen["start"] < hi)]
    if w.empty:
        return None
    overlap = (w["end"].clip(upper=hi) - w["start"].clip(lower=lo)).dt.total_seconds()
    per_course = overlap.groupby(w["context"].values).sum()
    best = per_course.idxmax()
    return best if per_course[best] / per_course.sum() >= MIN_SHARE else None


def course_screen(desk):
    """Desktop events that tell us which course was on screen (not the Claude app itself)."""
    return desk[(desk["app"] != "claude.exe") & (desk["context"] != "other")][["start", "end", "context"]]


def label_turns(desk):
    """Final label and its source for every message I sent."""
    t = load_turns()
    by_conv = t.groupby("conv")["content_label"]
    carried = by_conv.ffill().fillna(by_conv.bfill())

    t["context"], t["source"] = t["content_label"], "content"
    for values, source in [(carried, "carried"), (t["title_label"], "title")]:
        fill = t["context"].isna() & values.notna()
        t.loc[fill, "context"], t.loc[fill, "source"] = values[fill], source

    screen = course_screen(desk)
    todo = t["context"].isna() & t["deleted"]
    t.loc[todo, "context"] = t.loc[todo, "ts"].apply(screen_label, screen=screen)
    t.loc[todo & t["context"].notna(), "source"] = "screen"

    unknown = t["context"].isna()
    t.loc[unknown, "context"], t.loc[unknown, "source"] = "other", "none"
    return t[["ts", "context", "source", "deleted"]]


def validate_screen(desk, n=400, seed=0):
    """How often the screen method agrees with the content label, on messages where we know both."""
    t = load_turns()
    known = t[t["content_label"].notna() & ~t["deleted"]].sample(n, random_state=seed)
    screen = course_screen(desk)
    guess = known["ts"].apply(screen_label, screen=screen)
    judged = guess.notna()
    return {
        "checked": n,
        "screen_confident": int(judged.sum()),
        "agreement": float((guess[judged] == known.loc[judged, "content_label"]).mean()),
    }
