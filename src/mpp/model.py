"""Unsupervised anomaly detection and evaluation with injected errors."""
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, roc_auc_score

from .motion import make_pairs, observation_plausibility


def features(obs: pd.DataFrame) -> pd.DataFrame:
    lag_days = (obs.uploaded - obs.time).dt.total_seconds() / 86400
    return pd.DataFrame({
        "log_speed": np.log1p(obs.speed_kmh),
        "log_dist": np.log1p(obs.dist_km),
        "log_gap": np.log1p(obs.gap_h),
        "log_accuracy": np.log1p(obs.accuracy_m.fillna(obs.accuracy_m.median()).fillna(0)),
        "log_lag": np.log1p(lag_days.clip(lower=0)),
    }, index=obs.index)


def anomaly_scores(obs: pd.DataFrame, seed=0) -> pd.Series:
    """Higher = more unusual. Only observations with a neighbour within 24 h are scored."""
    x = features(obs[obs.speed_kmh.notna()])
    forest = IsolationForest(n_estimators=200, random_state=seed).fit(x)
    return pd.Series(-forest.score_samples(x), index=x.index).reindex(obs.index)


def inject(df: pd.DataFrame, kind: str, share: float, rng) -> tuple[pd.DataFrame, set]:
    """Corrupt a share of the observations that have a same-user neighbour within 24 h."""
    df = df.copy()
    base = observation_plausibility(df, make_pairs(df))
    candidates = base.obs_id[base.speed_kmh.notna()].to_numpy()
    chosen = rng.choice(candidates, max(1, int(share * len(candidates))), replace=False)
    m = df.obs_id.isin(chosen)
    n = int(m.sum())
    if kind == "location":       # pin moved by 0.5 to 3 degrees
        angle, r = rng.uniform(0, 2 * np.pi, n), rng.uniform(0.5, 3, n)
        df.loc[m, "lat"] += r * np.sin(angle)
        df.loc[m, "lon"] += r * np.cos(angle)
    elif kind == "clock":        # wrong timestamp, 1 to 12 hours
        hours = rng.uniform(1, 12, n) * rng.choice([-1, 1], n)
        df.loc[m, "time"] += pd.to_timedelta((hours * 3600).round(), unit="s")
    else:
        raise ValueError(kind)
    return df, set(chosen)


def evaluate(df: pd.DataFrame, runs=30, share=0.05) -> pd.DataFrame:
    """Compare detectors over several random injections (mean of ranking metrics)."""
    rows = []
    for kind in ("location", "clock"):
        for seed in range(runs):
            bad, truth = inject(df, kind, share, np.random.default_rng(seed))
            pairs = make_pairs(bad)
            hi = observation_plausibility(bad, pairs, "max")
            lo = observation_plausibility(bad, pairs, "min")
            scores = {"speed rule (max)": hi.speed_kmh, "speed rule (min)": lo.speed_kmh,
                      "isolation forest": anomaly_scores(hi, seed)}
            y = hi.obs_id.isin(truth)
            for name, s in scores.items():
                s = s.fillna(-1)          # unassessable ranks last
                rows.append({"error": kind, "method": name, "roc_auc": roc_auc_score(y, s),
                             "avg_precision": average_precision_score(y, s), "base_rate": y.mean()})
    return pd.DataFrame(rows).groupby(["error", "method"]).mean().round(3).reset_index()
