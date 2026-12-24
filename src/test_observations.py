import requests
import json

url = "https://api.inaturalist.org/v1/observations"

params = {
    "taxon_id": 3,
    "quality_grade": "research",
    "per_page": 10,
    "order_by": "id",
    "order": "asc"
}

response = requests.get(
    url,
    params=params,
    headers={
        "User-Agent": "MotionPlausibilityProfiler/1.0"
    },
    timeout=30
)

response.raise_for_status()

data = response.json()

print("Total matching observations:", data["total_results"])
print("Observations returned:", len(data["results"]))

with open("data/raw/test_observations.json", "w") as f:
    json.dump(data, f, indent=4)

print("Saved successfully!")