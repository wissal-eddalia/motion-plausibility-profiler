"""Load raw iNaturalist JSON and decide which records can be used (and why not)."""
import hashlib
import json
from pathlib import Path

import pandas as pd


def pseudonym(user_id) -> str:
    """Short stable hash. Pseudonymisation, NOT anonymity: observation links still reveal authors."""
    return "u_" + hashlib.sha256(str(user_id).encode()).hexdigest()[:8]


def load_raw(raw_dir) -> pd.DataFrame:
    """Read every batch_*.json file into one table."""
    rows = []
    for path in sorted(Path(raw_dir).glob("batch_*.json")):
        for o in json.loads(path.read_text(encoding="utf-8"))["results"]:
            lat, lon = (o.get("location") or ",").split(",")
            rows.append({
                "obs_id": o["id"],
                "user": pseudonym(o["user"]["id"]),
                "lat": lat or None,
                "lon": lon or None,
                "time": o.get("time_observed_at"),
                "uploaded": o.get("created_at"),
                "accuracy_m": o.get("public_positional_accuracy") or o.get("positional_accuracy"),
                "obscured": bool(o.get("obscured")),
                "license": o.get("license_code"),
                "taxon": (o.get("taxon") or {}).get("name"),
            })
    if not rows:
        raise FileNotFoundError(f"No batch_*.json files in {raw_dir}")
    df = pd.DataFrame(rows)
    for col in ("lat", "lon", "accuracy_m"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    for col in ("time", "uploaded"):
        df[col] = pd.to_datetime(df[col], errors="coerce", utc=True, format="ISO8601")
    return df.drop_duplicates("obs_id")


def add_status(df: pd.DataFrame) -> pd.DataFrame:
    """Label each record. Excluded records are kept: missingness is itself a bias."""
    df = df.copy()
    df["status"] = "ok"
    df.loc[df.time.isna(), "status"] = "no_time"
    df.loc[~(df.lat.between(-90, 90) & df.lon.between(-180, 180)), "status"] = "no_location"
    df.loc[df.obscured, "status"] = "obscured"
    return df
