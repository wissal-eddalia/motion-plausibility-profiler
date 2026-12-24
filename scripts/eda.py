"""EDA, quality checks and statistics -> Docs/demo/eda_data.js"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
d = pd.read_csv(ROOT/"outputs"/"observations_scored.csv")
t = pd.to_datetime(d.time, utc=True, errors="coerce", format="ISO8601")
up = pd.to_datetime(d.uploaded, utc=True, errors="coerce", format="ISO8601")
lag = (up - t).dt.total_seconds()/86400
n = len(d)

def hist(s, edges, labels):
    return [labels, pd.cut(s.dropna(), edges, labels=labels, right=False).value_counts(sort=False).tolist()]
def count(s): return [[str(i) for i in s.index], s.tolist()]

charts = {
 "Records per year": count(t.dt.year.dropna().astype(int).value_counts().sort_index()),
 "Records per month": count(t.dt.month.dropna().astype(int).value_counts().reindex(range(1,13), fill_value=0)),
 "Hour of day (UTC)": count(t.dt.hour.dropna().astype(int).value_counts().reindex(range(24), fill_value=0)),
 "Ten most recorded species": count(d.taxon.value_counts().head(10)),
 "Records per user": hist(d.user.value_counts(), [1,2,3,6,11,51,np.inf], ["1","2","3-5","6-10","11-50","51+"]),
 "Location accuracy (m)": hist(d.accuracy_m, [0,10,50,100,1000,np.inf], ["<10","10-50","50-100","100-1k","1k+"]),
 "Upload delay (days)": hist(lag, [-np.inf,1,7,30,365,np.inf], ["<1","1-7","7-30","30-365","1y+"]),
 "Implied speed (km/h)": hist(d.speed_kmh, [0,5,25,80,200,np.inf], ["<5","5-25","25-80","80-200","200+"]),
}
pct = lambda x: f"{100*x:.1f}%"
def check(name, share, limit, note): return [name, pct(share), "Pass" if share <= limit else "Warning", note]
checks = [
 check("Duplicate IDs", d.obs_id.duplicated().mean(), 0, "Should be zero"),
 check("Missing location", (d.lat.isna()|d.lon.isna()).mean(), .05, "Limit 5%"),
 check("Missing time", t.isna().mean(), .10, "Limit 10%"),
 check("Missing accuracy", d.accuracy_m.isna().mean(), .20, "Limit 20%"),
 check("Obscured location", d.obscured.mean(), .10, "Limit 10%"),
 check("Cannot assess motion", d.speed_kmh.isna().mean(), .30, "Limit 30%"),
]
desc = []
for name, s in [("Accuracy (m)", d.accuracy_m), ("Upload delay (days)", lag), ("Speed (km/h)", d.speed_kmh), ("Records per user", d.user.value_counts())]:
    s = s.dropna(); q = s.quantile([.25,.5,.75])
    desc.append([name, len(s)] + [round(float(v),1) for v in (s.mean(), s.std(), s.min(), *q, s.max(), s.skew())])
tests = []

wk = t.dropna().dt.dayofweek >= 5
b = stats.binomtest(int(wk.sum()), len(wk), 2/7)
tests.append(["Weekend share differs from 2/7 (binomial)", f"{pct(wk.mean())}", float(b.pvalue)])
m = t.dropna().dt.month.value_counts().reindex(range(1,13), fill_value=0)
c = stats.chisquare(m); tests.append(["Records uneven across months (chi-square)", f"χ² = {c.statistic:.0f}", float(c.pvalue)])
x = pd.DataFrame({"a": d.accuracy_m, "l": lag}).dropna()
r = stats.spearmanr(x.a, x.l); tests.append(["Accuracy related to upload delay (Spearman)", f"ρ = {r.statistic:.2f}", float(r.pvalue)])
out = dict(n=n, users=int(d.user.nunique()), species=int(d.taxon.nunique()), timed=pct(t.notna().mean()),
           charts=charts, checks=checks, desc=desc, tests=[[a,b_,f"{p:.2g}"] for a,b_,p in tests])
# Comparison on injected errors
ev = pd.read_csv(ROOT/"outputs"/"evaluation.csv")
out["evaluation"] = ev[["error","method","roc_auc","avg_precision"]].values.tolist()

# Agreement on the real records
a = d.dropna(subset=["speed_kmh","anomaly_score"])
rule = a.speed_kmh > 25
k = int(rule.sum())
forest = a.index.isin(a.anomaly_score.nlargest(k).index)  # same number of flags
out["agreement"] = [[int((rule & forest).sum()), int((rule & ~forest).sum()),
                     int((~rule & forest).sum()), int((~rule & ~forest).sum())]]

out["cut"] = float(a.anomaly_score[forest].min())

(ROOT/"Docs"/"demo"/"eda_data.js").write_text("const EDA = "+json.dumps(out, ensure_ascii=False)+";", encoding="utf-8")
print(json.dumps({k: out[k] for k in ("n","users","species","timed","checks","tests")}, ensure_ascii=False))
