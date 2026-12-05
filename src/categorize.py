"""Two-axis labels for desktop window events.

activity: WHAT I was doing  (ai_chat, coding, study_material, communication, social, video, ...)
context:  WHAT FOR           (a course code, research, career, side_project, other)
"""
import re

import pandas as pd

from load import REPO

LABELS = REPO.parent / "labels"
OVERRIDES = LABELS / "title_overrides.csv"

AI_TITLES = r"- Claude -|Google Gemini|Gemini Notebook|ChatGPT|NotebookLM|Perplexity"

# (app regex, title regex, activity)
ACTIVITY_RULES = [
    (r"^(claude|ChatGPT)\.exe$", "", "ai_chat"),
    ("", AI_TITLES, "ai_chat"),
    (r"^(Code|Antigravity|WindowsTerminal|javaw|idea64|pycharm64)\.exe$", "", "coding"),
    (r"^WINWORD\.EXE$", r"(?i)hw|report|ödev", "study_material"),
    ("", r"JupyterLab|Colab|GitHub|Overleaf|OnlineCPP|Compiler|auto-w", "coding"),
    ("", r"\.pdf|Lecture|Chapter \d|SUCourse|Ders Notu|slides", "study_material"),
    ("", r"Mail|Outlook|Gmail|WhatsApp|Teams|Discord", "communication"),
    (r"^Zoom\.exe$", "", "communication"),
    ("", r"LinkedIn|Instagram|Twitter| / X|Reddit|Ekşi|TikTok", "social"),
    ("", r"YouTube|Netflix|Twitch|Prime Video|Disney", "video"),
    ("", r"Google'da Ara|Google Search|Bing", "search"),
    (r"^(explorer|Taskmgr|ApplicationFrameHost|SystemSettings|Photos)\.exe$", "", "system"),
    (r"^(WINWORD|EXCEL|POWERPNT)\.EXE$", "", "office"),
]

# (title regex, context)
CONTEXT_RULES = [
    (r"cs ?303|digital design|boolean|logic gate|mano|verilog|vivado|fpga|karnaugh|flip.?flop|icarus", "CS303"),
    (r"cs ?204|c\+\+|pointer|linked ?list", "CS204"),
    (r"cs ?435|quantum|kuantum|qiskit|qubit|bloch|ry gate|deutsch|simon|fallfest|^q\d+_|qworld", "CS435"),
    (r"cs ?411|cs ?507|kriptograf|şifre|modular|modüler|gf\(|z_\d+|congruence|crypt|sayılar teorisi", "CS411"),
    (r"dsa ?210|hypothesis|hipotez|p-value", "DSA210"),
    (r"\becon|nash|taş kağıt|dixit|strateji|game theory|oyun teorisi|alt oyun", "ECON201"),
    (r"pdlp|dolap|spmm|spmv|pdhg|\bcsr\b|batched|lpwork|\blp\b|primal weight|mps\.cpp", "research"),
    (r"linkedin|canditech|internship|\bintern\b|staj|\bcv\b|midas|vodafone|kariyer|mülakat|\bstep\b", "career"),
    (r"minitorch|neurips|char-gpt|research-radar|sucourse planner", "side_project"),
]


def _activity(app, title):
    title = title if isinstance(title, str) else ""
    for app_re, title_re, label in ACTIVITY_RULES:
        if (not app_re or re.search(app_re, app or "")) and (not title_re or re.search(title_re, title or "")):
            return label
    return "browsing" if app in ("chrome.exe", "msedge.exe") else "other"


def _context(title):
    title = title if isinstance(title, str) else ""
    for title_re, label in CONTEXT_RULES:
        if re.search(title_re, title, flags=re.IGNORECASE):
            return label
    return "other"


def categorize_desktop(df):
    """Add `activity` and `context` columns; apply manual overrides if present."""
    df = df.copy()
    df["activity"] = [_activity(a, t) for a, t in zip(df["app"], df["title"])]
    df["context"] = [_context(t) for t in df["title"]]

    if OVERRIDES.exists():
        ov = pd.read_csv(OVERRIDES, encoding="utf-8-sig")
        key = list(zip(df["app"], df["title"]))
        for col in ("activity", "context"):
            fixes = ov.dropna(subset=[col + "_fix"]).set_index(["app", "title"])[col + "_fix"].to_dict()
            df[col] = [fixes.get(k, v) for k, v in zip(key, df[col])]
    return df
