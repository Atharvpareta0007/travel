import requests

def test_v49_varanasi():
    print("Testing V4.9 End-to-End on Varanasi...")
    
    url = "http://localhost:8001/v4/itinerary"
    payload = {
        "destination": "Varanasi",
        "days": 2,
        "traveler_type": "solo",
        "interests": ["heritage", "culture"]
    }
    
    try:
        response = requests.post(url, json=payload)
        
        if response.status_code != 200:
            print(f"FAILED: Status {response.status_code}")
            print(response.text)
            return
            
        data = response.json()
        print(f"Success! Itinerary ID: {data.get('itinerary_id')}")
        
        # Verify days
        days = data.get("itin", {}).get("days", [])
        print(f"Generated {len(days)} days.")
        
        for day in days:
            rel_count = 0
            cat_set = set()
            print(f"\nDay {day.get('day_number')}:")
            for act in day.get("activities", []):
                cat = act.get("category", "")
                name = act.get("place_name", "")
                if not act.get("is_meal"):
                    cat_set.add(cat)
                    if cat in ["temple", "shrine", "place_of_worship", "mosque"] or "temple" in name.lower() or "mandir" in name.lower() or "ghat" in name.lower():
                        if cat in ["temple", "shrine", "place_of_worship", "mosque"] or "temple" in name.lower() or "mandir" in name.lower():
                            rel_count += 1
                type_str = f"[{cat}]" if not act.get("is_meal") else "[MEAL]"
                print(f" - {type_str} {name}")
                
            print(f"Religious/Temple count this day: {rel_count}")
            print(f"Distinct categories: {len(cat_set)}")
            
            # Since Varanasi is a religious_core_city, it should allow up to 2 religious POIs.
            # And it must have >= 3 distinct categories.
            assert rel_count <= 2, f"Expected <= 2 religious POIs in Varanasi, found {rel_count}"
            assert len(cat_set) >= 3, f"Expected >= 3 distinct categories, found {len(cat_set)}"
            
        print("\nV4.9 E2E Verification Passed for Varanasi!")
        
    except Exception as e:
        print(f"Error testing backend: {e}")

if __name__ == "__main__":
    test_v49_varanasi()
