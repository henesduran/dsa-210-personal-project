"""Can a model tell from my behaviour alone that an exam is close?

    python src/exam_model.py        (about a minute; writes data/processed/exam_model.json)

Walk forward: to judge day t, train only on days before t. One model and one
setup, chosen before looking at the score. The score is then compared with the
same model trained on 75 shifted, fake exam calendars.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from exam_effects import DAY, clusters

DATA = Path(__file__).resolve().parents[1] / "data"
FEATURES = ["claude_msgs", "ai_chat_h", "coding_h", "study_material_h", "pc_other_h",
            "app_switches_per_h", "focus_median_min", "music_plays"]
FIRST_TRAIN_DAYS = 30


def table(daily):
    """Each measure today, plus today minus the mean of the previous 7 days."""
    x = daily.loc[daily["pc_active_h"].notna(), FEATURES]
    return pd.concat([x, (x - x.shift(1).rolling(7, min_periods=3).mean()).add_suffix("_vs_last_week")],
                     axis=1).dropna()


def exam_near(index, dates):
    """1 for exam days and the 3 days before them."""
    y = pd.Series(0, index=index)
    for a, b in clusters(dates):
        y[(index >= a - 3 * DAY) & (index <= b)] = 1
    return y


def walk_forward(x, y):
    p = {}
    for i in range(FIRST_TRAIN_DAYS, len(x)):
        if y.iloc[:i].nunique() == 2:
            m = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", C=0.1))
            p[x.index[i]] = m.fit(x.iloc[:i], y.iloc[:i]).predict_proba(x.iloc[[i]])[0, 1]
    return pd.Series(p)


def run():
    daily = pd.read_csv(DATA / "processed" / "features_daily.csv", index_col="date", parse_dates=True)
    dates = pd.read_csv(DATA / "exams.csv", parse_dates=["date"])["date"]
    x = table(daily)
    y = exam_near(x.index, dates)
    p = walk_forward(x, y)
    true, pred = y[p.index], (p > 0.5).astype(int)

    days = daily.index[daily["pc_active_h"].notna()]
    fake = []
    for k in range(1, len(days)):
        yk = exam_near(x.index, [days[(days.get_loc(d) + k) % len(days)] for d in dates])
        pk = walk_forward(x, yk)
        fake.append(balanced_accuracy_score(yk[pk.index], pk > 0.5))
    score = balanced_accuracy_score(true, pred)
    return {"days": len(p), "exam_near_days": int(true.sum()),
            "accuracy": round(accuracy_score(true, pred), 3),
            "always_same_answer_accuracy": round(max(true.mean(), 1 - true.mean()), 3),
            "balanced_accuracy": round(score, 3), "confusion": confusion_matrix(true, pred).tolist(),
            "fake_scores": [round(v, 3) for v in fake],
            "p_fake": round((sum(v >= score for v in fake) + 1) / (len(fake) + 1), 3)}


if __name__ == "__main__":
    out = run()
    (DATA / "processed" / "exam_model.json").write_text(json.dumps(out))
    print({k: v for k, v in out.items() if k != "fake_scores"}, "mean fake:", round(np.mean(out["fake_scores"]), 3))
