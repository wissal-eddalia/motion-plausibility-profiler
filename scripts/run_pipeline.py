"""Run everything: load -> pairs -> plausibility -> biases -> evaluation -> demo data."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from mpp.bias import bias_report, grid_layer
from mpp.data import add_status, load_raw
from mpp.model import anomaly_scores, evaluate
from mpp.motion import make_pairs, observation_plausibility

out = ROOT / "outputs"
out.mkdir(exist_ok=True)

df = add_status(load_raw(ROOT / "Data" / "raw"))
pairs = make_pairs(df)
obs = observation_plausibility(df, pairs)
obs["anomaly_score"] = anomaly_scores(obs)

pairs.to_csv(out / "pairs.csv", index=False)
obs.to_csv(out / "observations_scored.csv", index=False)
(out / "plausibility_grid.geojson").write_text(json.dumps(grid_layer(obs)))
report = bias_report(df)
(out / "bias_report.json").write_text(json.dumps(report, indent=2))
results = evaluate(df)
results.to_csv(out / "evaluation.csv", index=False)

# Demo: only openly licensed, non-obscured records of users with 2+ such records.
d = obs[(obs.status == "ok") & obs.license.notna()].copy()
d = d[d.groupby("user").obs_id.transform("size") >= 2].sort_values(["user", "time"])
d["t"] = d.time.dt.strftime("%Y-%m-%d %H:%M")
cols = ["obs_id", "user", "lat", "lon", "t", "speed_kmh", "plausibility", "anomaly_score", "reason", "license"]
(ROOT / "Docs" / "demo" / "data.js").write_text("const DATA = " + d[cols].to_json(orient="records") + ";")

print(json.dumps(report, indent=2))
print(f"\nPairs: {len(pairs)}  Assessed observations: {int(obs.plausibility.notna().sum())}  Demo points: {len(d)}")
print(pairs["class"].value_counts().to_string())
print("\n" + results.to_string(index=False))

import runpy
runpy.run_path(str(ROOT / "scripts" / "eda.py"))
