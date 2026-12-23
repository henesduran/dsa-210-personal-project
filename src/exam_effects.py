"""One shared way to ask: is this measure different before exams?

Used by the notebooks and by the site, so every number comes from the same code.

1. Exams at most 2 days apart form one cluster (13, 14, 15 Nov is one event).
2. For each cluster: mean over its window (3 days before, plus exam days) minus
   the mean of nearby days (within 10 days, and in no exam window).
   That gives ONE number per cluster. The sample size is 7 clusters, not 76 days.
3. Two checks on the mean of those numbers:
   - sign flip: if exams did nothing, each difference was equally likely to be
     + or -. With 7 clusters there are 128 combinations, so p can't go below 2/128.
   - shifted calendar: slide the whole exam calendar along the semester and
     recompute. Real exams should beat fake ones.
"""
import itertools

import numpy as np
import pandas as pd

DAY = pd.Timedelta(days=1)


def clusters(dates, gap=2):
    """[(first exam day, last exam day)] with exams <= gap days apart merged."""
    dates = sorted(pd.to_datetime(list(dates)))
    out = [[dates[0], dates[0]]]
    for d in dates[1:]:
        if (d - out[-1][1]).days <= gap:
            out[-1][1] = d
        else:
            out.append([d, d])
    return [tuple(c) for c in out]


def per_cluster(series, dates, pre=3, radius=10, gap=2, exam_days=True):
    """One row per exam cluster: window mean, nearby mean, difference."""
    dates = pd.to_datetime(list(dates))
    cl = clusters(dates, gap)
    in_window = set().union(*[pd.date_range(a - pre * DAY, b) for a, b in cl])
    rows = []
    for a, b in cl:
        window = pd.date_range(a - pre * DAY, b)
        if not exam_days:
            window = window[~window.isin(dates)]
        window = series.reindex(window).dropna()
        near = [d for d in pd.date_range(a - radius * DAY, b + radius * DAY) if d not in in_window]
        near = series.reindex(near).dropna()
        if len(window) >= 2 and len(near) >= 3:
            rows.append({"first_exam": a, "window": window.mean(), "nearby": near.mean(),
                         "diff": window.mean() - near.mean(),
                         "n_window": len(window), "n_nearby": len(near)})
    return pd.DataFrame(rows)


def sign_flip_p(diffs):
    """Exact two-sided p over all 2^k sign combinations."""
    d = np.asarray(diffs)
    means = np.array([(d * s).mean() for s in itertools.product([1, -1], repeat=len(d))])
    return float((np.abs(means) >= abs(d.mean()) - 1e-9).mean())


def shifted_calendars(series, dates, **kw):
    """Mean effect for every circular shift of the exam calendar over the covered days."""
    s = series.dropna()
    pos = [s.index.get_loc(d) for d in pd.to_datetime(list(dates)) if d in s.index]
    n = len(s)
    return np.array([per_cluster(s, [s.index[(p + k) % n] for p in pos], **kw)["diff"].mean()
                     for k in range(1, n)])


def shift_p(series, dates, **kw):
    obs = per_cluster(series, dates, **kw)["diff"].mean()
    null = shifted_calendars(series, dates, **kw)
    return float(((np.abs(null) >= abs(obs)).sum() + 1) / (len(null) + 1))


def remove_weekday(series):
    """Subtract each weekday's own mean (most exams were on weekends)."""
    return series - series.groupby(series.index.dayofweek).transform("mean")


def summary(df, columns, dates):
    """One row per measure, null results included."""
    rows = []
    for col, label in columns.items():
        s = df[col].dropna()
        t = per_cluster(s, dates)
        adj = per_cluster(remove_weekday(s), dates)["diff"]
        rows.append({"measure": label, "window": t["window"].mean(), "nearby": t["nearby"].mean(),
                     "diff": t["diff"].mean(), "diff_in_sd": t["diff"].mean() / s.std(),
                     "same_direction": f"{(np.sign(t['diff']) == np.sign(t['diff'].mean())).sum()}/{len(t)}",
                     "p_sign_flip": sign_flip_p(t["diff"]), "p_weekday_adj": sign_flip_p(adj),
                     "p_shifted_calendar": shift_p(s, dates)})
    return pd.DataFrame(rows)


def all_setups(series, dates):
    """The same comparison under every reasonable choice I could have made."""
    rows = []
    for adj, pre, radius, gap, exam_days in itertools.product(
            (False, True), (1, 2, 3, 4, 5), (7, 10, 14), (2, 4), (True, False)):
        s = remove_weekday(series.dropna()) if adj else series.dropna()
        t = per_cluster(s, dates, pre, radius, gap, exam_days)
        if len(t) >= 4:
            rows.append({"weekday_adj": adj, "pre": pre, "radius": radius, "gap": gap, "exam_days": exam_days,
                         "clusters": len(t), "effect": t["diff"].mean(), "p": sign_flip_p(t["diff"])})
    return pd.DataFrame(rows)
