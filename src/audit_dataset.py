
import json
import math
import re
from collections import Counter
from pathlib import Path

import pandas as pd


# ============================================================
# 1. CONFIGURATION
# ============================================================

INPUT_FILE = Path("data/raw/birds_france.csv")
OUTPUT_DIR = Path("data/processed/audit")

USEFUL_DIR = OUTPUT_DIR / "useful"
NOT_USEFUL_DIR = OUTPUT_DIR / "not_useful"
REVIEW_DIR = OUTPUT_DIR / "needs_review"

for folder in [USEFUL_DIR, NOT_USEFUL_DIR, REVIEW_DIR]:
    folder.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def parse_boolean(value):
    """Convert CSV boolean-like values into True, False or None."""

    if pd.isna(value):
        return None

    value = str(value).strip().lower()

    if value in ["true", "1", "yes"]:
        return True

    if value in ["false", "0", "no"]:
        return False

    return None


def parse_timestamp(value):
    """
    Parse only timestamps that explicitly contain timezone information.

    Naive timestamps are not accepted for reliable cross-observation
    time calculations because their timezone is unknown.
    """

    if pd.isna(value):
        return pd.NaT, "missing", None

    value = str(value).strip()

    if not value:
        return pd.NaT, "missing", None

    # Detect ISO timestamps ending in Z or an explicit UTC offset.
    has_timezone = bool(
        re.search(r"(Z|[+-]\d{2}:?\d{2})$", value, re.IGNORECASE)
    )

    try:
        timestamp = pd.Timestamp(value)

        if pd.isna(timestamp):
            return pd.NaT, "invalid", None

        if timestamp.tzinfo is None or not has_timezone:
            return pd.NaT, "timezone_missing", None

        original_local_date = timestamp.date().isoformat()

        timestamp_utc = timestamp.tz_convert("UTC")

        return timestamp_utc, "valid", original_local_date

    except (ValueError, TypeError, OverflowError):
        return pd.NaT, "invalid", None


def haversine_km(lat1, lon1, lat2, lon2):
    """Calculate great-circle distance between two coordinates."""

    earth_radius_km = 6371.0088

    lat1, lon1, lat2, lon2 = map(
        math.radians,
        [lat1, lon1, lat2, lon2]
    )

    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1)
        * math.cos(lat2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = min(1.0, max(0.0, a))

    return 2 * earth_radius_km * math.asin(math.sqrt(a))


# ============================================================
# 3. LOAD DATA
# ============================================================

print("\nLoading dataset...")

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Dataset not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE)

if df.empty:
    raise ValueError("The dataset is empty.")

required_columns = [
    "observation_id",
    "user_id",
    "location",
    "latitude",
    "longitude",
    "observed_on",
    "time_observed_at",
    "positional_accuracy",
    "obscured"
]

missing_columns = [
    column for column in required_columns
    if column not in df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

print("Loaded observations:", len(df))


# ============================================================
# 4. NORMALIZE AND VALIDATE FIELDS
# ============================================================

df["observation_id"] = pd.to_numeric(
    df["observation_id"], errors="coerce"
)

df["latitude"] = pd.to_numeric(
    df["latitude"], errors="coerce"
)

df["longitude"] = pd.to_numeric(
    df["longitude"], errors="coerce"
)

df["positional_accuracy"] = pd.to_numeric(
    df["positional_accuracy"], errors="coerce"
)

df["user_id"] = df["user_id"].astype("string").str.strip()

df["obscured_normalized"] = df["obscured"].apply(
    parse_boolean
)

df["latitude_valid"] = (
    df["latitude"].between(-90, 90)
)

df["longitude_valid"] = (
    df["longitude"].between(-180, 180)
)

df["coordinates_valid"] = (
    df["latitude_valid"]
    & df["longitude_valid"]
)

df["observation_id_duplicate"] = (
    df["observation_id"].duplicated(keep=False)
)


# ============================================================
# 5. TIMESTAMP AUDIT
# ============================================================

print("Checking timestamps...")

timestamp_results = df["time_observed_at"].apply(
    parse_timestamp
)

df["timestamp_utc"] = timestamp_results.apply(
    lambda result: result[0]
)

df["timestamp_status"] = timestamp_results.apply(
    lambda result: result[1]
)

df["timestamp_local_date"] = timestamp_results.apply(
    lambda result: result[2]
)

df["timestamp_format"] = (
    df["time_observed_at"]
    .astype("string")
    .str.strip()
    .str.match(
        r"^\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}",
        na=False
    )
    .map({
        True: "ISO-like datetime",
        False: "Other or missing"
    })
)

df["date_mismatch"] = (
    df["observed_on"].notna()
    & df["timestamp_local_date"].notna()
    & (
        df["observed_on"].astype(str).str[:10]
        != df["timestamp_local_date"]
    )
)


# ============================================================
# 6. OBSERVATION-LEVEL CLASSIFICATION
# ============================================================

print("Classifying observations...")

reasons = []

for _, row in df.iterrows():

    row_reasons = []

    if pd.isna(row["observation_id"]):
        row_reasons.append("missing_observation_id")

    if pd.isna(row["user_id"]) or row["user_id"] == "":
        row_reasons.append("missing_user_id")

    if row["timestamp_status"] == "missing":
        row_reasons.append("missing_timestamp")

    elif row["timestamp_status"] == "timezone_missing":
        row_reasons.append("timestamp_timezone_unknown")

    elif row["timestamp_status"] == "invalid":
        row_reasons.append("invalid_timestamp")

    if not row["coordinates_valid"]:
        row_reasons.append("missing_or_invalid_coordinates")

    if row["obscured_normalized"] is True:
        row_reasons.append("obscured_coordinates")

    elif row["obscured_normalized"] is None:
        row_reasons.append("unknown_obscured_status")

    if row["observation_id_duplicate"]:
        row_reasons.append("duplicate_observation_id")

    reasons.append(row_reasons)

df["exclusion_reasons"] = reasons

df["base_eligible"] = df["exclusion_reasons"].apply(
    lambda value: len(value) == 0
)


# ============================================================
# 7. CHECK USERS WITH MULTIPLE ELIGIBLE OBSERVATIONS
# ============================================================

eligible = df[df["base_eligible"]].copy()

user_counts = eligible.groupby("user_id").size()

users_with_multiple = user_counts[user_counts >= 2].index

df["user_observation_count"] = (
    df["user_id"].map(user_counts).fillna(0).astype(int)
)

df["has_multiple_observations"] = (
    df["user_id"].isin(users_with_multiple)
)

df["useful"] = (
    df["base_eligible"]
    & df["has_multiple_observations"]
)

# A valid observation belonging to a user with only one
# eligible observation cannot yet form a trajectory.
for index in df.index:

    if df.loc[index, "base_eligible"] and not df.loc[
        index, "has_multiple_observations"
    ]:
        df.at[index, "exclusion_reasons"] = [
            "user_has_fewer_than_2_eligible_observations"
        ]


# ============================================================
# 8. QUALITY REVIEW FLAGS
# ============================================================

review_reasons = []

for _, row in df.iterrows():

    flags = []

    if row["useful"] and pd.isna(row["positional_accuracy"]):
        flags.append("GPS_accuracy_missing")

    if row["useful"] and pd.notna(row["positional_accuracy"]):
        if row["positional_accuracy"] < 0:
            flags.append("GPS_accuracy_invalid")

    if row["useful"] and row["date_mismatch"]:
        flags.append("observed_on_timestamp_date_mismatch")

    if row["useful"] and pd.isna(row.get("public_positional_accuracy")):
        flags.append("public_GPS_accuracy_missing")

    review_reasons.append(flags)

df["review_flags"] = review_reasons
df["needs_review"] = df["review_flags"].apply(
    lambda value: len(value) > 0
)


# ============================================================
# 9. BUILD CONSECUTIVE OBSERVATION PAIRS
# ============================================================

print("Building chronological trajectories...")

useful = df[df["useful"]].copy()

useful = useful.sort_values(
    ["user_id", "timestamp_utc", "observation_id"]
)

valid_pairs = []
invalid_pairs = []

for user_id, group in useful.groupby("user_id"):

    group = group.reset_index(drop=True)

    for i in range(len(group) - 1):

        first = group.iloc[i]
        second = group.iloc[i + 1]

        elapsed_seconds = (
            second["timestamp_utc"] - first["timestamp_utc"]
        ).total_seconds()

        distance_km = haversine_km(
            first["latitude"],
            first["longitude"],
            second["latitude"],
            second["longitude"]
        )

        pair = {
            "user_id": user_id,
            "observation_id_1": int(first["observation_id"]),
            "observation_id_2": int(second["observation_id"]),
            "timestamp_1_utc": first["timestamp_utc"].isoformat(),
            "timestamp_2_utc": second["timestamp_utc"].isoformat(),
            "distance_km": distance_km,
            "elapsed_seconds": elapsed_seconds,
            "elapsed_minutes": elapsed_seconds / 60,
            "elapsed_hours": elapsed_seconds / 3600,
            "implied_speed_kmh": None
        }

        if elapsed_seconds <= 0:
            pair["exclusion_reason"] = "non_positive_time_interval"
            invalid_pairs.append(pair)
            continue

        pair["implied_speed_kmh"] = (
            distance_km / (elapsed_seconds / 3600)
        )

        pair["exclusion_reason"] = None
        valid_pairs.append(pair)


pairs_df = pd.DataFrame(valid_pairs)
invalid_pairs_df = pd.DataFrame(invalid_pairs)


# ============================================================
# 10. SAVE CLASSIFIED DATA
# ============================================================

print("Saving audit results...")

useful_observations = df[df["useful"]].copy()

not_useful_observations = df[~df["useful"]].copy()

review_observations = df[df["needs_review"]].copy()

# Remove internal helper columns from exported observation files.
internal_columns = [
    "obscured_normalized",
    "latitude_valid",
    "longitude_valid",
    "coordinates_valid",
    "observation_id_duplicate",
    "timestamp_local_date",
    "base_eligible",
    "has_multiple_observations",
    "useful",
    "needs_review"
]

useful_observations.drop(
    columns=internal_columns, errors="ignore"
).to_csv(
    USEFUL_DIR / "observations.csv", index=False
)

not_useful_observations.drop(
    columns=internal_columns, errors="ignore"
).to_csv(
    NOT_USEFUL_DIR / "observations.csv", index=False
)

review_observations.drop(
    columns=internal_columns, errors="ignore"
).to_csv(
    REVIEW_DIR / "observations.csv", index=False
)

pairs_df.to_csv(
    USEFUL_DIR / "consecutive_pairs.csv", index=False
)

invalid_pairs_df.to_csv(
    NOT_USEFUL_DIR / "consecutive_pairs.csv", index=False
)


# ============================================================
# 11. COLLECTION CHECKPOINT
# ============================================================

valid_ids = df["observation_id"].dropna()

max_observation_id = (
    int(valid_ids.max()) if not valid_ids.empty else None
)

checkpoint = {
    "source_file": str(INPUT_FILE),
    "observations_in_dataset": int(len(df)),
    "maximum_observation_id": max_observation_id,
    "next_id_above": max_observation_id,
    "note": (
        "Use next_id_above as the id_above parameter "
        "for the next API request. Keep the existing CSV "
        "and append only new observation IDs."
    )
}

with open(
    OUTPUT_DIR / "download_checkpoint.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(checkpoint, file, indent=4)


# ============================================================
# 12. DATASET SUMMARY
# ============================================================

timestamp_counts = Counter(df["timestamp_status"])

timestamp_formats = Counter(
    df["timestamp_format"]
)

summary = {
    "total_observations": int(len(df)),
    "unique_users": int(df["user_id"].nunique()),
    "unique_observation_ids": int(
        df["observation_id"].nunique()
    ),
    "duplicate_observation_rows": int(
        df["observation_id_duplicate"].sum()
    ),
    "valid_coordinates": int(
        df["coordinates_valid"].sum()
    ),
    "non_obscured_observations": int(
        (df["obscured_normalized"] == False).sum()
    ),
    "obscured_observations": int(
        (df["obscured_normalized"] == True).sum()
    ),
    "unknown_obscured_status": int(
        df["obscured_normalized"].isna().sum()
    ),
    "timestamp_status_counts": dict(timestamp_counts),
    "timestamp_format_counts": dict(timestamp_formats),
    "users_with_multiple_eligible_observations": int(
        len(users_with_multiple)
    ),
    "useful_observations": int(
        len(useful_observations)
    ),
    "not_useful_observations": int(
        len(not_useful_observations)
    ),
    "observations_needing_review": int(
        len(review_observations)
    ),
    "valid_consecutive_pairs": int(len(pairs_df)),
    "invalid_consecutive_pairs": int(len(invalid_pairs_df)),
    "maximum_observation_id": max_observation_id,
    "missing_gps_accuracy_among_useful": int(
        useful_observations["positional_accuracy"].isna().sum()
    ),
    "date_mismatches_among_useful": int(
        useful_observations["date_mismatch"].sum()
    )
}

with open(
    OUTPUT_DIR / "audit_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)


# ============================================================
# 13. HUMAN-READABLE REPORT
# ============================================================

report_lines = [
    "========== DATASET AUDIT REPORT ==========",
    "",
    f"Total observations: {summary['total_observations']}",
    f"Unique users: {summary['unique_users']}",
    f"Unique observation IDs: {summary['unique_observation_ids']}",
    f"Duplicate observation rows: {summary['duplicate_observation_rows']}",
    "",
    "---------- COORDINATES AND PRIVACY ----------",
    f"Valid coordinates: {summary['valid_coordinates']}",
    f"Non-obscured observations: {summary['non_obscured_observations']}",
    f"Obscured observations: {summary['obscured_observations']}",
    f"Unknown obscured status: {summary['unknown_obscured_status']}",
    "",
    "---------- TIMESTAMP AUDIT ----------",
    f"Timestamp statuses: {dict(timestamp_counts)}",
    f"Timestamp formats: {dict(timestamp_formats)}",
    "",
    "---------- TRAJECTORY ELIGIBILITY ----------",
    f"Users with 2+ eligible observations: {len(users_with_multiple)}",
    f"Useful observations: {len(useful_observations)}",
    f"Not useful observations: {len(not_useful_observations)}",
    f"Observations needing review: {len(review_observations)}",
    f"Valid consecutive pairs: {len(pairs_df)}",
    f"Invalid consecutive pairs: {len(invalid_pairs_df)}",
    "",
    "---------- DATA QUALITY ----------",
    f"Useful observations missing GPS accuracy: {summary['missing_gps_accuracy_among_useful']}",
    f"Useful observations with date mismatch: {summary['date_mismatches_among_useful']}",
    "",
    "---------- NEXT DOWNLOAD ----------",
    f"Maximum observation ID: {max_observation_id}",
    f"Next API id_above value: {max_observation_id}",
    "",
    "See download_checkpoint.json for the saved checkpoint."
]

report = "\n".join(report_lines)

with open(
    OUTPUT_DIR / "audit_report.txt",
    "w",
    encoding="utf-8"
) as file:
    file.write(report)


# ============================================================
# 14. DISPLAY RESULTS
# ============================================================

print("\n" + report)

print("\n========== TOP USERS IN USEFUL DATA ==========")

if not useful.empty:
    print(
        useful.groupby("user_id")
        .size()
        .sort_values(ascending=False)
        .head(10)
    )

print("\n========== TIME INTERVAL SUMMARY ==========")

if not pairs_df.empty:
    print(
        pairs_df["elapsed_hours"].describe().round(3)
    )

    print("\n========== DISTANCE SUMMARY ==========")

    print(
        pairs_df["distance_km"].describe().round(3)
    )

    print("\n========== IMPLIED SPEED SUMMARY ==========")

    print(
        pairs_df["implied_speed_kmh"].describe().round(3)
    )
else:
    print("No valid consecutive pairs found.")

print("\nAudit completed.")
print("Results saved in:", OUTPUT_DIR.resolve())
