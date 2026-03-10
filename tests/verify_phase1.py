import requests
import json
import time

URL = "http://127.0.0.1:8000/v4/itinerary"

def test_city(city, days=2):
    print(f"\n🚀 Testing Phase-1 Curation for: {city} ({days} days)")
    payload = {
        "destination": city,
        "days": days,
        "interests": ["🏛️ Culture & Art", "🌿 Nature & Outdoors"],
        "traveler_type": "solo"
    }
    
    start = time.time()
    try:
        response = requests.post(URL, json=payload, timeout=180)
        elapsed = time.time() - start
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Success in {elapsed:.2f}s")
            
            # Check for Realism Metrics
            days_data = data.get("days", [])
            print(f"📅 Generated {len(days_data)} days")
            
            for i, day in enumerate(days_data):
                acts = day.get("activities", [])
                pois = [a for a in acts if not a.get("is_meal")]
                meals = [a for a in acts if a.get("is_meal")]
                
                # Check for experience injection
                exp_count = sum(1 for p in pois if p.get("category") == "experience" or "experience" in p.get("place_name", "").lower())
                exp_count = sum(1 for p in pois if p.get("category") == "experience" or "experience" in p.get("name", "").lower())
                
                # Categories for diversity
                cats = set(str(p.get("category")).lower() for p in pois)
                
                print(f"  Day {i+1}: {len(pois)} POIs, {len(meals)} Meals, {exp_count} Experiences, {len(cats)} Unique Categories")
                
                # Check for distance guard results (if logged or in data)
                # Note: We need to see if distance guard meta is returned
                
                if pois:
                    print(f"  📍 Sample POIs:")
                    for p in pois[:3]:
                         print(f"    - {p.get('name')} ({p.get('category')})")

            # General metrics
            if "is_realistic" in data:
                print(f"📊 Overall Realism: {data.get('is_realistic')}")
            if "realism_metrics" in data:
                print(f"📊 Realism Metrics: {data.get('realism_metrics')}")

        else:
            print(f"❌ Failed: {response.status_code} - {response.text}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    # 1. City Tests
    for city in ["Paris", "Tokyo", "New York", "Accra", "Indore"]:
        test_city(city, days=1)
        time.sleep(0.5)
        
    # 2. Region Tests
    for region in ["Goa", "Bali", "Swiss Alps"]:
        test_city(region, days=3)
        time.sleep(1)
        
    # 3. Country Tests
    for country in ["France", "Italy", "Japan"]:
        test_city(country, days=3)
        time.sleep(1)
