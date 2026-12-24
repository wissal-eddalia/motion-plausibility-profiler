import pandas as pd

df = pd.read_csv("data/raw/birds_france.csv")

print("========== DATASET OVERVIEW ==========")

print("Observations:", len(df))
print("Unique users:", df["user_id"].nunique())

print("\n========== FIRST 5 OBSERVATIONS ==========")
print(df.head())

print("\n========== MISSING VALUES ==========")
print(df.isnull().sum())

print("\n========== OBSERVATIONS PER USER ==========")
print(df.groupby("user_id").size().describe())

print("\n========== PRIVACY ==========")
print(df["obscured"].value_counts(dropna=False))

print("\n========== TIMESTAMPS ==========")
print(df["time_observed_at_utc"].head(10))