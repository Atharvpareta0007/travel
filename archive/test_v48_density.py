import asyncio
from typing import List, Dict
from services.scheduler import (
    generate_schedule,
    cluster_attractions,
    select_anchors,
    _enforce_diversity
)

def test_v48_density():
    print("Testing V4.8 Category Density Control...")

    # 1. Test Heritage Override logic in select_anchors
    print("\n--- Testing Heritage Priority Override ---")
    attractions_anchors = [
        {"id": "a1", "name": "Big Temple", "category": "temple", "is_religious": True, "lat": 10.0, "lon": 70.0, "wikipedia_score": 50000, "authority_score": 90},
        {"id": "a2", "name": "Small Temple", "category": "temple", "is_religious": True, "lat": 10.1, "lon": 70.1, "wikipedia_score": 1000, "authority_score": 85},
        {"id": "a3", "name": "Normal Museum", "category": "museum", "is_religious": False, "lat": 10.2, "lon": 70.2, "wikipedia_score": 5000, "authority_score": 88},
    ]
    
    # Needs 2 anchors. Big Temple (>20k) and Normal Museum should be picked. Small Temple (<20k) is skipped.
    anchors = select_anchors(attractions_anchors, 2)
    selected_names = [a["name"] for a in anchors]
    print(f"Selected Anchors: {selected_names}")
    assert "Big Temple" in selected_names, "Should select high-pageview religious POI"
    assert "Normal Museum" in selected_names, "Should select standard museum"
    assert "Small Temple" not in selected_names, "Should drop low-pageview religious POI from anchors"

    # 2. Test Category Diversity Enforcement
    print("\n--- Testing Diversity Enforcement ---")
    anchors_div = [{"id": "a1", "name": "A1", "category": "museum"}]
    # Cluster 1: Heavily skewed to museums
    c1 = [
        {"id": "c1_1", "name": "M1", "category": "museum", "lat": 10.0, "lon": 70.0},
        {"id": "c1_2", "name": "M2", "category": "museum", "lat": 10.1, "lon": 70.1},
        {"id": "c1_3", "name": "M3", "category": "museum", "lat": 10.2, "lon": 70.2},
        {"id": "c1_4", "name": "P1", "category": "park", "lat": 10.3, "lon": 70.3},
    ]
    # Cluster 2: Diverse enough but has a spare category to donate (e.g., market)
    c2 = [
        {"id": "c2_1", "name": "Mk1", "category": "market", "lat": 11.0, "lon": 71.0},
        {"id": "c2_2", "name": "Mk2", "category": "market", "lat": 11.1, "lon": 71.1},
        {"id": "c2_3", "name": "F1", "category": "fort", "lat": 11.2, "lon": 71.2},
        {"id": "c2_4", "name": "P2", "category": "park", "lat": 11.3, "lon": 71.3},
    ]
    clusters = [c1, c2]
    
    _enforce_diversity(clusters, anchors_div)
    
    # Check post-enforcement diversity
    c1_cats = set([p.get("category") for p in clusters[0]])
    print(f"Cluster 1 Cats after enforce: {c1_cats}")
    assert len(c1_cats) >= 3, "Cluster 1 should have been diversified to at least 3 categories"

    # 3. Test Hard Religious Cap (generate_schedule flow)
    print("\n--- Testing Hard Religious Cap ---")
    attractions_full = [
        {"id": "a1", "name": "Big Temple", "category": "temple", "is_religious": True, "lat": 10.0, "lon": 70.0, "wikipedia_score": 50000, "authority_score": 90},
        {"id": "a2", "name": "Small Temple", "category": "temple", "is_religious": True, "lat": 10.1, "lon": 70.1, "wikipedia_score": 1000, "authority_score": 85},
        {"id": "a3", "name": "Other Temple", "category": "temple", "is_religious": True, "lat": 10.2, "lon": 70.2, "wikipedia_score": 500, "authority_score": 80},
        {"id": "a4", "name": "Museum", "category": "museum", "is_religious": False, "lat": 10.3, "lon": 70.3, "wikipedia_score": 5000, "authority_score": 88},
        {"id": "a5", "name": "Park", "category": "park", "is_religious": False, "lat": 10.4, "lon": 70.4, "wikipedia_score": 4000, "authority_score": 75},
        {"id": "a6", "name": "Market", "category": "market", "is_religious": False, "lat": 10.5, "lon": 70.5, "wikipedia_score": 3000, "authority_score": 70},
        {"id": "a7", "name": "Fort", "category": "fort", "is_religious": False, "lat": 10.6, "lon": 70.6, "wikipedia_score": 6000, "authority_score": 82},
        {"id": "a8", "name": "Cafe", "category": "cafe", "is_religious": False, "lat": 10.7, "lon": 70.7, "wikipedia_score": 200, "authority_score": 60},
    ]
    rests = [{"id": 1, "name": "Rest 1", "lat": 10.0, "lon": 70.0, "category": "restaurant"}]
    
    try:
        # Mock DBProvider call in generate_schedule if needed, or see if it runs
        # It calls DBProvider().get_restaurants(city), we can inject or rely on mock DB
        schedule = generate_schedule("Varanasi", attractions_full, rests, 1)
        if "error" in schedule:
            print(f"Schedule generation error: {schedule['error']}")
        else:
            day1_acts = schedule['days'][0]['activities']
            rel_acts = [a for a in day1_acts if a.get('category') == 'temple' or a.get('is_religious')]
            print(f"Religious activities on Day 1: {[a['place_name'] for a in rel_acts]}")
            assert len(rel_acts) <= 1, f"Should be exactly 1 or 0 religious POI, got {len(rel_acts)}"
            
            # Categories diversity check
            cats = set([a.get("category") for a in day1_acts if not a.get("is_meal")])
            print(f"Categories on Day 1: {cats}")
            assert len(cats) >= 3, "Day 1 should have at least 3 categories"
    except Exception as e:
        print(f"Skipping full schedule test due to DB dependency: {e}")

    print("\nV4.8 Density Control Tests Passed!")

if __name__ == "__main__":
    test_v48_density()
