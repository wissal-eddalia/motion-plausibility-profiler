"""Implied speed between consecutive observations and plausibility per observation."""
import numpy as np
import pandas as pd

MAX_GAP_H = 24        # longer gaps say almost nothing about speed
SOFT_KMH, HARD_KMH = 25, 200
CLASSES = [(5, "<5"), (10, "<10"), (25, "<25"), (80, "<80"), (200, "<200"), (np.inf, ">=200")]


def haversine_km(lat1, lon1, lat2, lon2):
    """Great-circle distance; works on numbers or arrays."""
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


def speed_class(speed, gap_h, dist_km) -> str:
    if gap_h <= 0:
        return "dt=0 conflict" if dist_km > 0 else "dt=0 same place"
    if speed == 0:
        return "0"
    return next(label for limit, label in CLASSES if speed < limit)


def make_pairs(df: pd.DataFrame) -> pd.DataFrame:
    """One row per pair of time-consecutive usable observations of the same user."""
    d = df[df.status == "ok"].sort_values(["user", "time", "obs_id"])
    prev = d.groupby("user")[["obs_id", "lat", "lon", "time", "accuracy_m"]].shift()
    keep = prev.obs_id.notna()
    d, prev = d[keep], prev[keep]
    p = pd.DataFrame({"user": d.user, "obs_a": prev.obs_id.astype("int64"), "obs_b": d.obs_id})
    p["dist_km"] = haversine_km(prev.lat, prev.lon, d.lat, d.lon)
    p["gap_h"] = (d.time - pd.to_datetime(prev.time, utc=True)).dt.total_seconds() / 3600
    # Uncertainty: subtract both GPS radii, giving the smallest speed consistent with the data.
    slack = (d.accuracy_m.fillna(0) + prev.accuracy_m.astype(float).fillna(0)) / 1000
    p["min_dist_km"] = (p.dist_km - slack).clip(lower=0)
    hours = p.gap_h.clip(lower=1 / 60)          # one-minute floor: timestamps are coarse
    p["speed_kmh"] = p.min_dist_km / hours
    p["class"] = [speed_class(*x) for x in zip(p.speed_kmh, p.gap_h, p.min_dist_km)]
    return p.reset_index(drop=True)


def speed_to_plausibility(speed):
    """1 up to 25 km/h, 0 from 200 km/h, logarithmic in between."""
    s = np.clip(speed, SOFT_KMH, HARD_KMH)
    return 1 - np.log(s / SOFT_KMH) / np.log(HARD_KMH / SOFT_KMH)


def observation_plausibility(df: pd.DataFrame, pairs: pd.DataFrame, combine="max") -> pd.DataFrame:
    """Attach a plausibility in [0,1] to each observation; NaN means 'cannot be assessed'.

    combine="max": flag both ends of a fast pair (sensitive).
    combine="min": flag only if every neighbouring pair is fast (isolated spikes).
    """
    p = pairs[pairs.gap_h <= MAX_GAP_H]
    ends = pd.concat([p.assign(obs_id=p.obs_a), p.assign(obs_id=p.obs_b)])
    g = ends.groupby("obs_id").agg(speed_kmh=("speed_kmh", combine), dist_km=("min_dist_km", combine),
                                   gap_h=("gap_h", "min"))
    out = df.merge(g, how="left", left_on="obs_id", right_index=True)
    out["plausibility"] = speed_to_plausibility(out.speed_kmh)
    out["reason"] = np.select(
        [out.status != "ok", out.speed_kmh.isna(), out.speed_kmh >= HARD_KMH, out.speed_kmh > SOFT_KMH],
        ["excluded: " + out.status, "no neighbour within 24 h", "very high implied speed", "high implied speed"],
        "no motion red flag")
    return out
