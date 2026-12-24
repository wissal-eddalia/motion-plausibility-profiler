
import pandas as pd
from pathlib import Path

FILE = Path(
    "data/processed/audit/useful/consecutive_pairs.csv"
)

df = pd.read_csv(FILE)

print("========== PAIR DATASET ==========")
print("Total valid pairs:", len(df))
print("Unique users:", df["user_id"].nunique())

print("\n========== TIME INTERVALS ==========")
print(
    df["elapsed_hours"]
    .describe(percentiles=[0.25, 0.5, 0.75, 0.90, 0.95])
    .round(3)
)

print("\n========== DISTANCES (KM) ==========")
print(
    df["distance_km"]
    .describe(percentiles=[0.25, 0.5, 0.75, 0.90, 0.95])
    .round(3)
)

print("\n========== IMPLIED SPEEDS (KM/H) ==========")
print(
    df["implied_speed_kmh"]
    .describe(percentiles=[0.25, 0.5, 0.75, 0.90, 0.95])
    .round(3)
)

print("\n========== LARGEST IMPLIED SPEEDS ==========")

columns = [
    "user_id",
    "observation_id_1",
    "observation_id_2",
    "distance_km",
    "elapsed_hours",
    "implied_speed_kmh"
]

print(
    df.sort_values(
        "implied_speed_kmh",
        ascending=False
    )[columns].head(15).to_string(index=False)
)

print("\n========== USERS WITH MOST PAIRS ==========")
print(
    df.groupby("user_id")
    .size()
    .sort_values(ascending=False)
    .head(15)
)

print("\nAnalysis completed.")
