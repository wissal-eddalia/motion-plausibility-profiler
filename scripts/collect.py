"""Download research-grade bird observations in France from the iNaturalist API.

Example: python scripts/collect.py --from 2024-05-01 --to 2024-05-07 --max 5000
A short date window gives much denser user trajectories than "the oldest records".
"""
import argparse
import json
import time
from pathlib import Path

import requests

ap = argparse.ArgumentParser()
ap.add_argument("--from", dest="d1", required=True)
ap.add_argument("--to", dest="d2", required=True)
ap.add_argument("--max", type=int, default=5000)
ap.add_argument("--out", default="data/raw")
args = ap.parse_args()

out = Path(args.out)
out.mkdir(parents=True, exist_ok=True)
if any(out.glob("batch_*.json")):
    raise SystemExit(f"{out} already has batches; move them away first.")

params = {"place_id": 6753, "taxon_id": 3, "quality_grade": "research", "per_page": 200,
          "order_by": "id", "order": "asc", "d1": args.d1, "d2": args.d2}
total, batch, last_id = 0, 1, 0
while total < args.max:
    r = requests.get("https://api.inaturalist.org/v1/observations", params={**params, "id_above": last_id},
                     headers={"User-Agent": "MotionPlausibilityProfiler/1.0"}, timeout=60)
    r.raise_for_status()
    results = r.json()["results"]
    if not results:
        break
    (out / f"batch_{batch}.json").write_text(json.dumps({"results": results}), encoding="utf-8")
    total, batch, last_id = total + len(results), batch + 1, results[-1]["id"]
    print("downloaded", total)
    time.sleep(1.1)   # respect the API's rate guidance
