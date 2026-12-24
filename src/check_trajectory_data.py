
import pandas as pd

df = pd.read_csv("data/raw/birds_france.csv")

# Convert timestamps to datetime
df["time_observed_at"] = pd.to_datetime(
    df["time_observed_at"],
    errors="coerce",
    utc=True
)

# Exclude observations with missing timestamps
# and obscured coordinates from precise trajectory analysis
usable = df[
    df["time_observed_at"].notna()
    & (df["obscured"] == False)
    & df["latitude"].notna()
    & df["longitude"].notna()
].copy()

# Count usable observations per user
user_counts = usable.groupby("user_id").size()

# Users with at least 2 usable observations
users_with_multiple = user_counts[user_counts >= 2]

# Potential consecutive pairs
potential_pairs = sum(
    count - 1 for count in user_counts if count >= 2
)

print("========== TRAJECTORY DATA ANALYSIS ==========")

print("Total observations:", len(df))

print("Observations with exact timestamps:",
      df["time_observed_at"].notna().sum())

print("Observations with non-obscured coordinates:",
      (df["obscured"] == False).sum())

print("Usable observations:", len(usable))

print("Users with usable observations:", len(user_counts))

print("Users with at least 2 usable observations:",
      len(users_with_multiple))

print("Potential consecutive pairs:", potential_pairs)

print("\n========== TOP 10 USERS ==========")
print(user_counts.sort_values(ascending=False).head(10))
