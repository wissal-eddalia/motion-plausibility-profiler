"""Benchmark rules vs AI on injected errors and write Docs/demo/report.html."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.covariance import MinCovDet
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import average_precision_score as AP, roc_auc_score as AUC
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.neighbors import LocalOutlierFactor
from sklearn.preprocessing import RobustScaler
from sklearn.svm import OneClassSVM
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT/"src"))
from mpp.model import features, inject
from mpp.motion import make_pairs, observation_plausibility

df = pd.read_csv(ROOT/"outputs/observations_scored.csv")
for c in ("time", "uploaded"): df[c] = pd.to_datetime(df[c], utc=True, format="ISO8601")
df = df.drop(columns=["speed_kmh","dist_km","gap_h","plausibility","reason","anomaly_score"])

def detectors(bad, seed):
    hi = observation_plausibility(bad, make_pairs(bad), "max")
    lo = observation_plausibility(bad, make_pairs(bad), "min")
    m = hi.speed_kmh.notna()
    x = RobustScaler().fit_transform(features(hi[m]))
    s = {"Rule: max speed": hi.speed_kmh[m].values, "Rule: min speed": lo.speed_kmh[m].values,
         "Isolation Forest": -IsolationForest(n_estimators=200, random_state=seed).fit(x).score_samples(x),
         "Local Outlier Factor": -LocalOutlierFactor(35).fit(x).negative_outlier_factor_,
         "One-Class SVM": -OneClassSVM(nu=.05).fit(x).decision_function(x),
         "Robust Mahalanobis": MinCovDet(random_state=seed).fit(x).mahalanobis(x)}
    rank = lambda v: pd.Series(v).rank(pct=True).values
    s["Hybrid: rule + forest"] = (rank(s["Rule: min speed"]) + rank(s["Isolation Forest"])) / 2
    return hi[m], x, s

rows = []
for kind in ("location", "clock"):
    for seed in range(10):
        bad, truth = inject(df, kind, .05, np.random.default_rng(seed))
        obs, x, s = detectors(bad, seed)
        y = obs.obs_id.isin(truth).values.astype(int)
        rf = RandomForestClassifier(200, min_samples_leaf=3, random_state=seed, n_jobs=-1)
        s["Random Forest (supervised)"] = cross_val_predict(rf, x, y, groups=obs.user, cv=GroupKFold(5), method="predict_proba")[:,1]
        for name, v in s.items():
            top = np.argsort(-v, kind="stable")[:y.sum()]
            rows.append((kind, name, AP(y,v), AUC(y,v), y[top].mean(), y.mean()))
    print("done", kind, flush=True)
r = pd.DataFrame(rows, columns=["error","method","ap","auc","prec","base"])
g = r.groupby(["error","method"]).agg(ap=("ap","mean"), sd=("ap","std"), auc=("auc","mean"), prec=("prec","mean"), base=("base","mean")).reset_index()
g.to_csv(ROOT/"outputs/benchmark.csv", index=False)

def bars(items, unit="", err=None):
    top = max(v for _,v in items) or 1
    out = ""
    for i,(k,v) in enumerate(items):
        sd = f" ± {err[i]:.2f}" if err else ""
        val = f"{v:.2f}" if err else f"{v:,}{unit}"
        out += f'<div class="bar"><span>{k}</span><i><b style="width:{100*v/top:.1f}%"></b></i><em>{val}{sd}</em></div>'
    return out
def table(head, body):
    return '<div class="scroll"><table><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>"+"".join(f"<td>{c}</td>" for c in row)+"</tr>" for row in body) + "</table></div>"
def step(title, simple, tech, content=""):
    return f'<section><h2>{title}</h2><p class="simple">{simple}</p><details><summary>Technical explanation</summary><p>{tech}</p></details>{content}</section>'

o = pd.read_csv(ROOT/"outputs/observations_scored.csv")
t = pd.to_datetime(o.time, utc=True, format="ISO8601")
months = t.dt.month.value_counts().reindex(range(1,13), fill_value=0)
per = o.user.value_counts()
quality = [("Records", len(o)), ("With a time", int(t.notna().sum())), ("Usable status", int((o.status=="ok").sum())), ("With a neighbour within 24 h", int(o.speed_kmh.notna().sum()))]
eda = ("<h3>How many records survive each step</h3>" + bars(quality)
       + "<h3>Records per month</h3>" + bars([(m, int(v)) for m,v in zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), months)])
       + "<h3>Records per user (number of users)</h3>" + bars([(l, int(((per>=a)&(per<=b)).sum())) for l,a,b in [("1",1,1),("2 to 5",2,5),("6 to 20",6,20),("over 20",21,10**9)]]))
speed = o.speed_kmh.dropna()
sens = table(["Speed threshold (km/h)","Records flagged","Share of assessable"], [[k, int((speed>k).sum()), f"{(speed>k).mean():.1%}"] for k in (25,50,80,130,200)])
res = ""
for kind, label in [("location","Moved location (0.5 to 3 degrees)"),("clock","Wrong clock (1 to 12 h)")]:
    k = g[g.error==kind].sort_values("ap", ascending=False)
    res += f"<h3>{label}: average precision, random = {k.base.iloc[0]:.3f}</h3>" + bars(list(zip(k.method,k.ap)), err=list(k.sd))
    res += table(["Method","ROC AUC","Precision at k"], [[m, f"{a:.2f}", f"{p:.2f}"] for m,a,p in zip(k.method,k.auc,k.prec)])
best = g.loc[g.groupby("error").ap.idxmax()]
finding = " ".join(f"For {e} errors the best method is {m} (AP {a:.2f})." for e,m,a in zip(best.error,best.method,best.ap))

methods = table(["Method","Idea in plain words","Why it is here","Source"], [
 ["Speed rule","Nobody moves that fast","Transparent baseline, motion profile idea","[1], [2]"],
 ["Isolation Forest","Odd points are easy to separate","General tabular anomaly detector","[3]"],
 ["Local Outlier Factor","Sparser than its neighbours","Finds local anomalies","[4]"],
 ["One-Class SVM","Outside the learned boundary","Boundary-based view","[5]"],
 ["Robust Mahalanobis","Far from the robust centre","Statistical baseline","[6]"],
 ["Random Forest","Learns from labelled examples","Upper reference; labels are synthetic","[7]"],
 ["Hybrid","Average of both ranks","Tests whether rule and AI complement","this project"]])
refs = ["Isenberg et al. (2022). Do you believe your (social media) data? IEEE TVCG. doi:10.1109/TVCG.2022.3141605",
 "Zheng (2015). Trajectory data mining: an overview. ACM TIST. doi:10.1145/2743025",
 "Liu, Ting, Zhou (2008). Isolation Forest. IEEE ICDM.","Breunig et al. (2000). LOF: identifying density-based local outliers. SIGMOD.",
 "Schölkopf et al. (2001). Estimating the support of a high-dimensional distribution. Neural Computation.",
 "Rousseeuw, Van Driessen (1999). A fast algorithm for the minimum covariance determinant estimator. Technometrics.",
 "Breiman (2001). Random forests. Machine Learning.",
 "Saito, Rehmsmeier (2015). The precision-recall plot is more informative than the ROC plot on imbalanced datasets. PLOS ONE.",
 "Lin et al. (2023). Data hunches. IEEE TVCG. doi:10.1109/TVCG.2022.3209451",
 "Shneiderman (1996). The eyes have it: a task by data type taxonomy. IEEE Visual Languages.",
 "Brooke (1996). SUS: a quick and dirty usability scale."]

body = "".join([
 step("1. The question","Can we tell which volunteered bird records deserve a second look, and show that honestly on a map?","Records come from iNaturalist in France. There is no ground truth, so detectors are tested on errors we inject. This is inspired by [1], not a reproduction of it."),
 step("2. Preparing the data","Every record is kept and labelled, so we can see what is missing.","JSON is loaded, IDs deduplicated, users pseudonymised (not anonymised), times parsed as UTC, and records marked no_time, no_location or obscured. GPS accuracy radii are subtracted from distances and time gaps have a one-minute floor."),
 step("3. Exploring the data","The data is very uneven: one month and a few people dominate. Conclusions apply to this sample, not to France or all seasons.","Counts below are computed from the scored table. This sampling bias limits every later result.",eda),
 step("4. The rule","If two sightings by one person imply an impossible speed, something may be wrong.","Haversine distance over time between consecutive records, within 24 h [2]. The 25 and 200 km/h plausibility limits are design choices, not taken from the literature, so their effect is shown below. Travel by car, train or plane can be legitimate.",sens),
 step("5. The AI methods","Several detectors look for unusual records in different ways.","Features: log speed, distance, time gap, GPS accuracy and upload delay, robust-scaled. The supervised model is cross-validated by user, so no user is in both training and test.",methods),
 step("6. Comparison","We plant known errors, then count how well each method ranks them first. "+finding,"10 random injections, 5% of assessable records. Average precision is the main metric because errors are rare [8]; ± is the standard deviation. The supervised model knows the injected error type, so it is not a fair rival for unseen errors. Real errors may differ from injected ones.",res),
 step("7. Reading the map","Blue: no motion warning. Orange: doubtful. Red: implausible. Grey: cannot be judged, which is not the same as correct. A line joins one person’s records in time order; it is not the route travelled.","The interface follows overview, filter, details on demand [10] and lets an expert add knowledge the data lacks [9]. <a href='map.html'>Open the map</a>."),
 step("8. User study (planned, not yet run)","Do people judge records better with the motion profile than with the map alone?","A pilot version is built in study.html (5 to 8 people, one ease rating instead of SUS). Full design: within-subjects, two conditions (map only; map and profile), counterbalanced, two matched sets of records with injected errors. Measures: detection accuracy, time, confidence, SUS [11] and a short interview. Start with a pilot of 3 people, then about 12 to 16; report effect sizes with confidence intervals. Hypothesis: the profile improves accuracy for clock errors."),
 step("9. Limits and next steps","A flag is a reason to look, never proof.","Next: collect all seasons; compare with a professionally curated source; add neighbourhood and species-range features; test temporal change; tile the layer for a digital twin."),
 "<section><h2>References</h2><ol>"+"".join(f"<li>{x}</li>" for x in refs)+"</ol></section>"])
css = """:root{color-scheme:light dark;--bg:#f7f9fa;--fg:#17252d;--mute:#566a75;--line:#cfdae0;--a:#1f6f8b}
@media(prefers-color-scheme:dark){:root{--bg:#111b21;--fg:#e4edf1;--mute:#9db0ba;--line:#30424c;--a:#62b6d4}}
body{background:var(--bg);color:var(--fg);font:16px/1.6 'Source Sans 3',system-ui,sans-serif;max-width:52rem;margin:auto;padding:1.5rem}
section{border-top:1px solid var(--line);margin-top:2rem}a,summary{color:var(--a)}.simple{font-size:1.2rem}
.bar{display:grid;grid-template-columns:13rem 1fr 6rem;gap:.6rem;font-size:.9rem}.bar i{background:var(--line);margin:.4rem 0}.bar b{display:block;height:100%;background:var(--a)}.bar em{font-style:normal}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:.9rem;margin:.7rem 0}td,th{text-align:left;padding:.35rem;border-bottom:1px solid var(--line)}
@media(max-width:34rem){.bar{grid-template-columns:8rem 1fr 5rem}}"""
(ROOT/"Docs/demo/report.html").write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Plausibility of volunteered bird records</title><style>{css}</style><h1>How plausible is a bird record?</h1>{body}', encoding="utf-8")
print(g.round(3).to_string(index=False))

# Results on the unchanged records: each method flags as many records as the speed rule does.
import json
obs, x, s = detectors(df, 0)
X, Y = [], []
for n, kind in enumerate(("location", "clock")):
    bad, truth = inject(df, kind, .05, np.random.default_rng(100 + n))
    o2, x2, _ = detectors(bad, n); X.append(x2); Y.append(o2.obs_id.isin(truth))
rf = RandomForestClassifier(200, min_samples_leaf=3, random_state=0).fit(np.vstack(X), np.concatenate(Y))
s["Random Forest (supervised)"] = rf.predict_proba(x)[:, 1]
rule = s["Rule: max speed"] > 25; k = int(rule.sum())
rec, summary = {int(i): {} for i in obs.obs_id}, []
for name, v in s.items():
    flag = np.zeros(len(v), bool); flag[np.argsort(-v, kind="stable")[:k]] = True
    if name == "Rule: max speed": flag = rule
    top = pd.Series(-v).rank(pct=True).values * 100
    for i, t, f in zip(obs.obs_id, top, flag): rec[int(i)][name] = [round(float(t), 1), int(f)]
    summary.append([name, int(flag.sum()), int((flag & rule).sum()), int((flag & ~rule).sum())])
(ROOT/"Docs/demo/models.js").write_text(f"const MODELS={json.dumps(rec)};const SUMMARY={json.dumps(summary)};")
page = ROOT/"Docs/demo/report.html"
extra = step("Results on real records", f"Each method flags the same number of records as the rule ({k}), out of {len(obs)} that can be judged.", "No ground truth exists, so agreement does not show who is right. The Random Forest learned only from injected errors.", table(["Method","Flagged","Also flagged by rule","Only this method"], summary))
page.write_text(page.read_text(encoding="utf-8").replace("<section><h2>References", extra + "<section><h2>References").replace("<h1>", "<p><a href='map.html'>Map</a> · <a href='study.html'>Pilot study</a></p><h1>") + '<script src="sky.js"></script>', encoding="utf-8")
