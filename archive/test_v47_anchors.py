import asyncio
from services.scheduler import select_anchors

def test_v47_anchors():
    print("Testing V4.7 Anchor Intelligence...")
    
    # Mock some Attractions
    attractions = [
        # Eligible + Significant
        {"id": "a1", "name": "Eiffel Tower", "category": "monument", "lat": 48.8584, "lon": 2.2945, "wikipedia_score": 1000000, "authority_score": 95},
        {"id": "a2", "name": "Louvre Museum", "category": "museum", "lat": 48.8606, "lon": 2.3376, "wikipedia_score": 500000, "authority_score": 90}, # ~3.1km from Eiffel
        {"id": "a3", "name": "Notre Dame", "category": "cathedral", "lat": 48.8530, "lon": 2.3499, "wikipedia_score": 400000, "authority_score": 88}, # ~1.2km from Louvre
        
        # Eligible but NOT Significant (Wiki < 10k AND Prio < 85)
        {"id": "a4", "name": "Small Local Temple", "category": "temple", "lat": 48.8, "lon": 2.3, "wikipedia_score": 100, "authority_score": 40},
        
        # Excluded
        {"id": "a5", "name": "Jardin du Luxembourg", "category": "park", "lat": 48.8462, "lon": 2.3371, "wikipedia_score": 50000, "authority_score": 85},
        
        # Fallback candidate (Non-excluded, high score)
        {"id": "a6", "name": "Famous Square", "category": "attraction", "lat": 48.9, "lon": 2.4, "wikipedia_score": 20000, "authority_score": 80},
    ]

    # Test Case 1: 3 Days (2 anchors)
    print("\nCase: 3 Days (Req: 2 anchors)")
    anchors = select_anchors(attractions, 3)
    # Louvre (a2) is ~3km from Eiffel (a1), so both should be picked.
    # Notre Dame (a3) is close to Louvre, so even if it's significant, it might be skipped if we pick a2 first.
    # Sorted by authority: Eiffel(95), Louvre(90), Notre Dame(88).
    # 1. Eiffel (Selected)
    # 2. Louvre (Selected, >2km from Eiffel)
    
    selected_names = [a["name"] for a in anchors]
    print(f"Selected: {selected_names}")
    assert "Eiffel Tower" in selected_names
    assert "Louvre Museum" in selected_names
    assert len(anchors) == 2

    # Test Case 2: 5 Days (3 anchors)
    print("\nCase: 5 Days (Req: 3 anchors)")
    anchors = select_anchors(attractions, 5)
    
    selected_names = [a["name"] for a in anchors]
    print(f"Final Selected: {selected_names}")
    
    # a1, a2 are selected from eligible. 
    # a3 is too close to a2 (1.2km) -> Skipped.
    # a4 is eligible (Temple prio 90) and spaced -> Selected.
    # Result should be [a1, a2, a4]. a6 is only reached if we still need more.
            
    assert "Eiffel Tower" in selected_names
    assert "Louvre Museum" in selected_names
    assert "Small Local Temple" in selected_names
    assert "Notre Dame" not in selected_names
    assert len(anchors) == 3

    # Test Case 3: Fallback check
    # Remove a4 to force fallback to a6
    print("\nCase: Fallback to Non-landmark")
    fallback_test_pois = [p for p in attractions if p["id"] != "a4"]
    anchors = select_anchors(fallback_test_pois, 5)
    selected_names = [a["name"] for a in anchors]
    print(f"Fallback Selected: {selected_names}")
    assert "Famous Square" in selected_names
    assert len(anchors) == 3

    print("\nV4.7 Anchor Intelligence Tests Passed!")

if __name__ == "__main__":
    test_v47_anchors()
