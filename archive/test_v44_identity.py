import requests
import json

def test_v44_identity():
    url = "http://localhost:8001/v4/itinerary"
    # Select many interests to try and drown out the core
    payload = {
        "destination": "Delhi",
        "days": 2,
        "interests": ["🍜 Food & Dining", "🛍️ Shopping", "🌙 Nightlife"],
        "traveler_type": "Couple"
    }
    
    print(f"Sending request to {url}...")
    try:
        response = requests.post(url, json=payload, timeout=60)
        print(f"Status Code: {response.status_code}")
        if response.status_code == 200:
            data = response.json()
            with open("test_v44_results.json", "w") as f:
                json.dump(data, f, indent=2)
            print("Successfully saved to test_v44_results.json")
        else:
            print(f"Error: {response.text}")
    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    test_v44_identity()
