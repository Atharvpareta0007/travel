import requests
import json

def test_city(city):
    print(f"\n--- Testing {city} ---")
    url = "http://localhost:8000/v4/itinerary"
    payload = {
        "destination": city,
        "days": 2,
        "interests": ["Culture", "History"]
    }
    
    try:
        r = requests.post(url, json=payload)
        if r.status_code != 200:
            print(f"FAILED: {r.status_code}")
            print(r.text[:500])
            return
            
        data = r.json()
        print(f"Version: {data.get('version')}")
        
        pois = []
        for d in data.get("days", []):
            for a in d.get("activities", []):
                pois.append((a.get("name") or a.get("place_name") or a.get("poi_name"), a.get("is_meal"), a.get("category")))
                    
        print(f"Total Activities: {len(pois)}")
        print("Activities:")
        for p, is_meal, cat in pois:
            print(f" - [{'[MEAL]' if is_meal else 'POI'}] {p} ({cat})")
    except Exception as e:
        print(f"ERROR: {e}")
test_city("Paris")
test_city("Varanasi")
test_city("Indore")
