import urllib.request
import json
import traceback

def test_api(city):
    print(f"Testing API for {city}...")
    url = "http://localhost:8001/v4/itinerary"
    req = urllib.request.Request(url, method="POST")
    req.add_header("Content-Type", "application/json")
    
    # Matching the user's selected interests
    data = json.dumps({
        "destination": city,
        "days": 3,
        "traveler_type": "solo",
        "travel_mode": "walking",
        "interests": ["heritage", "adventure", "food", "nightlife"]
    }).encode("utf-8")
    
    try:
        with urllib.request.urlopen(req, data=data) as response:
            resp_data = response.read().decode("utf-8")
            print(f"Success! Fetched {len(resp_data)} bytes for {city}.")
    except urllib.error.HTTPError as e:
        print(f"HTTP Error for {city}: {e.code}")
        print(e.read().decode("utf-8"))
    except Exception as e:
        print(f"Connection Error for {city}: {e}")
        traceback.print_exc()
        
if __name__ == "__main__":
    for city in ["Paris", "Goa", "Mumbai", "UnknownCity99"]:
        test_api(city)
