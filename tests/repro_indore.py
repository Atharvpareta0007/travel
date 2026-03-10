import requests
import json

def test_indore():
    url = "http://localhost:8001/v4/itinerary"
    payload = {
        "destination": "Indore",
        "days": 3,
        "interests": ["Culture", "History"],
        "traveler_type": "Solo"
    }
    
    print(f"Sending request for Indore (3 days)...")
    r = requests.post(url, json=payload)
    print(f"Status Code: {r.status_code}")
    print(json.dumps(r.json(), indent=2))

if __name__ == "__main__":
    test_indore()
