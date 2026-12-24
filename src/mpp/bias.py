"""Coverage and contribution biases: what the dataset over- or under-represents."""
import numpy as np
import pandas as pd

CELL_DEG = 0.5


def gini(counts) -> float:
    """0 = everyone contributes equally, towards 1 = one person contributes everything."""
    x = np.sort(np.asarray(counts, dtype=float))
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


def bias_report(df: pd.DataFrame) -> dict:
    counts = df.user.value_counts()
    timed = df.dropna(subset=["time"])
    lag = (timed.uploaded - timed.time).dt.total_seconds() / 86400
    return {
        "observations": len(df),
        "users": len(counts),
        "contribution_gini": round(gini(counts), 3),
        "share_of_top_10pct_users": round(float(counts.head(max(1, len(counts) // 10)).sum() / len(df)), 3),
        "share_missing_time": round(float(df.time.isna().mean()), 3),
        "share_obscured": round(float(df.obscured.mean()), 3),
        "share_weekend_utc": round(float((timed.time.dt.dayofweek >= 5).mean()), 3),
        "median_upload_lag_days": round(float(lag.median()), 1),
        "by_month_utc": {int(k): int(v) for k, v in timed.time.dt.month.value_counts().sort_index().items()},
    }


def grid_layer(obs: pd.DataFrame) -> dict:
    """GeoJSON cells a geographic digital twin could load as an overlay."""
    d = obs[~obs.obscured].dropna(subset=["lat", "lon"]).copy()
    d["y"] = np.floor(d.lat / CELL_DEG) * CELL_DEG
    d["x"] = np.floor(d.lon / CELL_DEG) * CELL_DEG
    features = []
    for (y, x), c in d.groupby(["y", "x"]):
        known = c.plausibility.dropna()
        features.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [[
                [x, y], [x + CELL_DEG, y], [x + CELL_DEG, y + CELL_DEG], [x, y + CELL_DEG], [x, y]]]},
            "properties": {
                "n_observations": len(c),
                "n_users": int(c.user.nunique()),
                "top_user_share": round(float(c.user.value_counts().iloc[0] / len(c)), 3),
                "assessed_share": round(len(known) / len(c), 3),
                "mean_plausibility": round(float(known.mean()), 3) if len(known) else None,
            }})
    return {"type": "FeatureCollection", "features": features}
