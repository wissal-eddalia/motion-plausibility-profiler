"""Usage: python scripts/analyze_study.py folder_with_answers_csv"""
import sys, glob
import pandas as pd
from scipy.stats import wilcoxon
d = pd.concat(map(pd.read_csv, glob.glob(sys.argv[1] + "/answers_*.csv")))
d["correct"] = d.answer == d.truth
per = d.groupby(["pid", "condition"]).agg(accuracy=("correct", "mean"), seconds=("seconds", "median"), confidence=("confidence", "mean"))
print(per.groupby("condition").agg(["mean", "std"]).round(2).T)
print(d.groupby(["kind", "condition"]).correct.mean().round(2))
for m in per:
    w = per[m].unstack().dropna()
    diff = w["profile"] - w["map"]
    p = wilcoxon(diff).pvalue if diff.any() else 1
    print(f"{m}: n={len(w)}, median profile-map difference {diff.median():.2f}, Wilcoxon p={p:.3f} (pilot, exploratory)")
