
# import json
# from pathlib import Path

# # JSON file
# file_path = Path("data/raw/test_observations.json")

# # Fields we want to check
# required_fields = [
#     "user_id",
#     "latitude",
#     "longitude",
#     "time_observed_at",
#     "time_observed_at_utc",
#     "positional_accuracy",
#     "coordinates_obscured"
# ]

# # Load JSON
# with open(file_path, "r", encoding="utf-8") as file:
#     data = json.load(file)


# # Print JSON structure as a tree
# def print_tree(obj, indent=0):
#     prefix = "    " * indent

#     if isinstance(obj, dict):
#         for key, value in obj.items():
#             print(f"{prefix}├── {key}")

#             if isinstance(value, dict):
#                 print_tree(value, indent + 1)

#             elif isinstance(value, list) and value:
#                 print_tree(value[0], indent + 1)

#     elif isinstance(obj, list) and obj:
#         print_tree(obj[0], indent)


# print("\n========== JSON STRUCTURE ==========\n")
# print_tree(data)


# # Collect all keys, including nested keys
# def collect_keys(obj):
#     keys = set()

#     if isinstance(obj, dict):
#         for key, value in obj.items():
#             keys.add(key)
#             keys.update(collect_keys(value))

#     elif isinstance(obj, list):
#         for item in obj:
#             keys.update(collect_keys(item))

#     return keys


# all_keys = collect_keys(data)

# # Check required fields
# print("\n========== REQUIRED FIELDS CHECK ==========\n")

# for field in required_fields:
#     if field in all_keys:
#         print(f"[FOUND]     {field}")
#     else:
#         print(f"[NOT FOUND] {field}")


import json
from pathlib import Path

file_path = Path("data/raw/test_observations.json")

with open(file_path, "r", encoding="utf-8") as file:
    data = json.load(file)

observations = data["results"]
total = len(observations)

fields = [
    "user_id",
    "location",
    "time_observed_at",
    "observed_on",
    "positional_accuracy",
    "public_positional_accuracy",
    "obscured",
    "geoprivacy",
    "taxon_geoprivacy"
]

print(f"Total observations: {total}\n")
print("========== FIELD AVAILABILITY ==========\n")

for field in fields:
    available = sum(
        obs.get(field) is not None
        for obs in observations
    )

    missing = total - available
    percentage = available / total * 100 if total else 0

    print(
        f"{field:30} "
        f"Available: {available:4} | "
        f"Missing: {missing:4} | "
        f"{percentage:.1f}%"
    )

# Check nested user IDs
nested_user_ids = sum(
    (obs.get("user") or {}).get("id") is not None
    for obs in observations
)

print("\nNested user IDs available:", nested_user_ids)

# Check how many observations have both coordinates
valid_locations = 0

for obs in observations:
    location = obs.get("location")

    if location:
        try:
            latitude, longitude = map(float, location.split(","))
            valid_locations += 1
        except (ValueError, AttributeError):
            pass

print("Valid coordinate pairs:", valid_locations)

# Check obscured observations
obscured_count = sum(
    obs.get("obscured") is True
    for obs in observations
)

print("Obscured observations:", obscured_count)
