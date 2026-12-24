import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from mpp.bias import gini
from mpp.motion import haversine_km, make_pairs, observation_plausibility


def table(lons, minutes, accuracy=0):
    n = len(lons)
    return pd.DataFrame({
        "obs_id": range(1, n + 1), "user": "u", "lat": 0.0, "lon": lons, "accuracy_m": float(accuracy),
        "time": pd.Timestamp("2024-01-01", tz="UTC") + pd.to_timedelta(minutes, unit="min"), "status": "ok"})


def test_one_degree_at_equator():
    assert abs(haversine_km(0, 0, 0, 1) - 111.2) < 0.1


def test_fast_jump_is_implausible():
    df = table([0, 3], [0, 60])
    assert (observation_plausibility(df, make_pairs(df)).plausibility == 0).all()


def test_gps_uncertainty_is_not_blamed():
    assert make_pairs(table([0, 0.001], [0, 0], accuracy=100)).speed_kmh[0] == 0


def test_long_gap_is_unknown_not_plausible():
    df = table([0, 3], [0, 3000])
    assert np.isnan(observation_plausibility(df, make_pairs(df)).plausibility).all()


def test_gini():
    assert gini([5, 5, 5]) == 0
