import requests
import json

url = "http://localhost:8001/v4/itinerary"
payload = {
    "destination": "Indore",
    "days": 3,
    "interests": ["history", "culture & art"],
    "traveler_type": "solo"
}

print(f"Calling {url} for Indore...")
try:
    response = requests.post(url, json=payload, timeout=60)
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Successfully generated itinerary ID: {data.get('itinerary_id')}")
        print(f"POI counts in days:")
        for day in data.get("days", []):
            print(f"  Day {day['day']}: {len(day['activities'])} activities")
    else:
        print(f"Error: {response.text}")
except Exception as e:
    print(f"Failed to connect: {e}")
