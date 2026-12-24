import requests

url = "https://api.inaturalist.org/v1/places/autocomplete"

response = requests.get(
    url,
    params={"q": "France"},
    timeout=30
)

response.raise_for_status()

data = response.json()

for place in data["results"]:
    print(
        "Name:", place["name"],
        "| ID:", place["id"],
        "| Display:", place["display_name"]
    )