"""Append newer observations as extra batches (duplicates are dropped on load).
python scripts/add_data.py --from 2025-05-01 --to 2025-05-07 --max 5000"""
import argparse, json, time
from pathlib import Path
import requests

ap = argparse.ArgumentParser()
ap.add_argument("--from", dest="d1", required=True); ap.add_argument("--to", dest="d2", required=True)
ap.add_argument("--max", type=int, default=5000)
a = ap.parse_args()
raw = Path(__file__).resolve().parents[1]/"Data"/"raw"
batch = max([int(p.stem.split("_")[1]) for p in raw.glob("batch_*.json")], default=0) + 1
last, total = 0, 0
while total < a.max:
    r = requests.get("https://api.inaturalist.org/v1/observations", timeout=60,
        headers={"User-Agent": "MotionPlausibilityProfiler/1.0"},
        params=dict(place_id=6753, taxon_id=3, quality_grade="research", per_page=200,
                    order_by="id", order="asc", d1=a.d1, d2=a.d2, id_above=last))
    r.raise_for_status()
    res = r.json()["results"]
    if not res: break
    (raw/f"batch_{batch}.json").write_text(json.dumps({"results": res}), encoding="utf-8")
    total += len(res); batch += 1; last = res[-1]["id"]; print("added", total); time.sleep(1.1)
print("Now run: python scripts/run_pipeline.py")
