import requests
import pandas as pd
import json
import time
from pathlib import Path

# ==========================================
# CONFIGURATION
# ==========================================

BASE_URL = "https://api.inaturalist.org/v1"

FRANCE_ID = 6753
BIRD_TAXON_ID = 3

TARGET = 1000
PER_PAGE = 200

RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)

# ==========================================
# API REQUEST SETTINGS
# ==========================================

headers = {
    "User-Agent": "MotionPlausibilityProfiler/1.0"
}

params = {
    "place_id": FRANCE_ID,
    "taxon_id": BIRD_TAXON_ID,
    "quality_grade": "research",
    "per_page": PER_PAGE,
    "order_by": "id",
    "order": "asc"
}

# ==========================================
# DOWNLOAD OBSERVATIONS
# ==========================================

observations = []
last_id = None
batch_number = 1

print("Starting iNaturalist data collection...")
print("France ID:", FRANCE_ID)
print("Target:", TARGET)

while len(observations) < TARGET:

    request_params = params.copy()

    if last_id is not None:
        request_params["id_above"] = last_id

    response = requests.get(
        f"{BASE_URL}/observations",
        params=request_params,
        headers=headers,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()
    results = data.get("results", [])

    if not results:
        print("No more observations available.")
        break

    # Save the original API response
    batch_file = RAW_DIR / f"batch_{batch_number}.json"

    with open(batch_file, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    observations.extend(results)

    # Prepare the next batch using the last observation ID
    last_id = max(obs["id"] for obs in results)

    print(
        f"Batch {batch_number}: {len(results)} records "
        f"| Total: {len(observations)}"
    )

    batch_number += 1

    # Respect iNaturalist's recommended request rate
    time.sleep(1.1)

# Keep exactly TARGET observations if more were returned
observations = observations[:TARGET]

# ==========================================
# EXTRACT USEFUL FIELDS
# ==========================================

rows = []

for obs in observations:

    user = obs.get("user") or {}

    # User ID can be available at the top level or nested in user
    user_id = obs.get("user_id") or user.get("id")

    # Extract coordinates from "latitude,longitude"
    location = obs.get("location")

    latitude = None
    longitude = None

    if location:
        try:
            latitude, longitude = map(float, location.split(","))
        except (ValueError, AttributeError):
            pass

    rows.append({
        "observation_id": obs.get("id"),
        "user_id": user_id,
        "user_login": user.get("login"),

        "location": location,
        "latitude": latitude,
        "longitude": longitude,

        "observed_on": obs.get("observed_on"),
        "time_observed_at": obs.get("time_observed_at"),
        "time_observed_at_utc": obs.get("time_observed_at_utc"),

        "positional_accuracy": obs.get("positional_accuracy"),
        "public_positional_accuracy": obs.get("public_positional_accuracy"),

        "obscured": obs.get("obscured"),
        "geoprivacy": obs.get("geoprivacy"),
        "taxon_geoprivacy": obs.get("taxon_geoprivacy"),

        "quality_grade": obs.get("quality_grade"),
        "taxon_name": (obs.get("taxon") or {}).get("name"),
        "license": obs.get("license")
    })

# ==========================================
# SAVE CSV
# ==========================================

df = pd.DataFrame(rows)

csv_file = RAW_DIR / "birds_france.csv"
df.to_csv(csv_file, index=False)

# ==========================================
# COLLECTION SUMMARY
# ==========================================

print("\n========== COLLECTION COMPLETED ==========")

print("Observations downloaded:", len(df))
print("Unique users:", df["user_id"].nunique())
print(
    "Valid coordinate pairs:",
    df[["latitude", "longitude"]].notna().all(axis=1).sum()
)
print(
    "Exact timestamps:",
    df["time_observed_at_utc"].notna().sum()
)
print(
    "Obscured observations:",
    df["obscured"].eq(True).sum()
)

print("\nCSV saved to:", csv_file)
print("JSON batches saved in:", RAW_DIR)