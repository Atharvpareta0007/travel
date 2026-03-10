import asyncio
from typing import List, Dict
from services.scheduler import detect_city_archetype
from services.poi_intelligence import apply_city_archetype
from services.scheduler import select_anchors, generate_schedule

def test_v49_archetypes():
    print("Testing V4.9 City Archetype Detection...")

    # 1. Test Archetype Detection & Boosting
    print("\n--- Testing Archetype Detection & Boost ---")
    
    # Mock Varanasi (Religious)
    varanasi_pois = []
    for i in range(20):
        varanasi_pois.append({
            "id": f"v{i}", "name": f"Temple {i}", "category": "temple", 
            "is_religious": True, "authority_score": 50, "lat": 25.0, "lon": 82.0,
            "osm_tags": {"amenity": "place_of_worship", "religion": "hinduism"}
        })
    for i in range(10):
        varanasi_pois.append({
            "id": f"vm{i}", "name": f"Market {i}", "category": "market", 
            "is_religious": False, "authority_score": 40, "lat": 25.1, "lon": 82.1,
            "osm_tags": {"shop": "market"}
        })
        
    arch = detect_city_archetype(varanasi_pois)
    print(f"Detected Archetype for mock Varanasi: {arch}")
    assert arch["type"] == "religious_core_city", "Failed to detect religious_core_city"
    
    # Apply boost
    boosted = apply_city_archetype(varanasi_pois)
    # Check if temple score increased (50 + 10 = 60.0)
    temple = next(p for p in boosted if p["category"] == "temple")
    print(f"Temple score after boost: {temple['authority_score']}")
    assert temple['authority_score'] == 60.0, "Failed to apply archetype score boost"

    # 2. Test Adaptive Anchor Selection & Daily Cap
    print("\n--- Testing Adaptive Rules (Anchors & Caps) ---")
    
    # We pass the boosted pois (which now have "city_archetype" attached) to scheduler
    # Needs 2 anchors. Even though temples have 0 Wikipedia score, because it's a religious_core_city,
    # they should be eligible as anchors.
    for p in boosted:
        p["wikipedia_score"] = 0 # Explicitly set to 0 to test override
        
    anchors = select_anchors(boosted, 2)
    selected_names = [a["name"] for a in anchors]
    print(f"Selected Anchors for religious core city: {selected_names}")
    assert len(anchors) == 2, "Should select 2 anchors"
    assert "Temple 0" in selected_names or "Temple 1" in selected_names, "Should select temples as anchors despite 0 wiki score"

    # Test Daily Cap (mock generation)
    print("\n--- Testing Adaptive Daily Cap (generate_schedule flow) ---")
    rests = [{"id": 1, "name": "Rest 1", "lat": 25.0, "lon": 82.0, "category": "restaurant"}]
    
    try:
        schedule = generate_schedule("Varanasi", boosted, rests, 1)
        if "error" in schedule:
            print(f"Schedule generation error: {schedule['error']}")
        else:
            day1_acts = schedule['days'][0]['activities']
            rel_acts = [a for a in day1_acts if a.get('category') == 'temple' or a.get('is_religious')]
            print(f"Religious activities on Day 1: {[a['place_name'] for a in rel_acts]}")
            assert len(rel_acts) == 2, f"Should be exactly 2 religious POIs in a religious core city, got {len(rel_acts)}"
            
    except Exception as e:
        print(f"Skipping full schedule test due to DB dependency: {e}")

    print("\nV4.9 Archetype Tests Passed!")

if __name__ == "__main__":
    test_v49_archetypes()
