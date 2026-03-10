"""
Feature 1 — Landmark Dominance Layer

Ensures major landmarks always appear in itineraries by boosting their priority
and flagging them to survive filtering stages.
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

def apply_landmark_dominance(pois: List[Dict]) -> List[Dict]:
    """
    Boost travel_priority for major landmarks.
    
    Rules:
    - If wiki_score_v8 > 45 OR is_global_landmark is True
    - Apply boost: travel_priority += 40, landmark_boost = True
    """
    boost_count = 0
    
    # Step 1: Detect global landmarks via fuzzy matching
    try:
        from rapidfuzz import fuzz
    except ImportError:
        from thefuzz import fuzz
    
    # Pre-defined major landmark names (example list, could be expanded)
    GLOBAL_LANDMARKS = ["Eiffel Tower", "Louvre Museum", "Statue of Liberty", "Taj Mahal", "Colosseum"]
    
    for poi in pois:
        poi_name = poi.get("name", "")
        wiki_score = poi.get("wiki_score_v8", 0)
        
        # Check if matches global landmark list
        is_global = False
        for landmark in GLOBAL_LANDMARKS:
            if fuzz.partial_ratio(poi_name, landmark) > 85:
                is_global = True
                break
        
        if wiki_score > 45 or is_global or poi.get("is_global_landmark"):
            new_score = poi.get("v8_final_score", 0) + 40
            poi["v8_final_score"] = new_score
            poi["authority_score"] = new_score
            poi["landmark_boost"] = True
            boost_count += 1
            logger.debug(f"🚩 Landmark Boost: {poi_name} (Score: {wiki_score}, Global: {is_global})")
            
    print(f"=== LANDMARK DOMINANCE LAYER ===")
    print(f"Boosted {boost_count} landmarks out of {len(pois)} POIs")
    print(f"================================")
    
    return pois
