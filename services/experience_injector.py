"""
Feature 4 — Experience Injection

Injects virtual experiences into itineraries based on city archetype
to improve experiential diversity and realism.
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)

ARCHETYPE_EXPERIENCES = {
    "balanced_city": [
        {"name": "Street Food Walk", "category": "experience", "visit_duration": 90},
        {"name": "Local Neighborhood Exploration", "category": "experience", "visit_duration": 60},
        {"name": "Sunset Viewpoint Walk", "category": "experience", "visit_duration": 45}
    ],
    "metropolitan_modern": [
        {"name": "Night Market Visit", "category": "experience", "visit_duration": 90},
        {"name": "Modern Art District Walk", "category": "experience", "visit_duration": 60},
        {"name": "Skyline View Experience", "category": "experience", "visit_duration": 45}
    ],
    "coastal_city": [
        {"name": "Beach Sunset Walk", "category": "experience", "visit_duration": 60},
        {"name": "Boat Ride Experience", "category": "experience", "visit_duration": 90},
        {"name": "Waterfront Promenade Stroll", "category": "experience", "visit_duration": 45}
    ],
    "religious_core_city": [
        {"name": "Evening Aarti Ceremony", "category": "experience", "visit_duration": 60},
        {"name": "Spiritual Ghat Walk", "category": "experience", "visit_duration": 90},
        {"name": "Temple Ritual Experience", "category": "experience", "visit_duration": 60},
        {"name": "Historic Alleyway Walk", "category": "experience", "visit_duration": 45}
    ],
    "museum_city": [
        {"name": "Historic District Walking Tour", "category": "experience", "visit_duration": 120},
        {"name": "Local Artisan Workshop Visit", "category": "experience", "visit_duration": 60},
        {"name": "Cultural Heritage Walk", "category": "experience", "visit_duration": 90}
    ]
}

def inject_experiences(pois: List[Dict], archetype: str = "balanced_city") -> List[Dict]:
    """
    Inject 1-2 virtual experiences if the itinerary lacks experiential diversity.
    Experiences are added as low-priority POIs that don't need geographic coordinates
    (they are often walks/rituals in the same area).
    """
    # Count existing experiences
    existing_experiences = [p for p in pois if p.get("category") == "experience" or p.get("travel_group") == "experience"]
    
    if len(existing_experiences) >= 2:
        return pois # Already enough experiences
        
    # Get candidates for this archetype
    candidates = ARCHETYPE_EXPERIENCES.get(archetype, ARCHETYPE_EXPERIENCES["balanced_city"])
    
    # Select experience not already present (simplified)
    injected_count = 0
    max_to_inject = 2 - len(existing_experiences)
    
    for cand in candidates:
        if injected_count >= max_to_inject:
            break
            
        # Avoid exact name duplicates
        if any(p.get("name") == cand["name"] for p in pois):
            continue
            
        # Add virtual experience
        experience_poi = cand.copy()
        experience_poi["id"] = f"exp_{hash(cand['name'])}"
        experience_poi["v8_final_score"] = 50 # Priority to fill slots but not replace landmarks
        experience_poi["travel_group"] = "experience"
        experience_poi["is_virtual"] = True
        
        # Inherit coordinates from a nearby POI if possible (e.g. for routing)
        if pois:
            experience_poi["lat"] = pois[-1].get("lat")
            experience_poi["lon"] = pois[-1].get("lon")
            
        pois.append(experience_poi)
        injected_count += 1
        logger.debug(f"✨ Injected Experience: {cand['name']} for archetype {archetype}")
        
    print(f"=== EXPERIENCE INJECTOR ===")
    print(f"Injected {injected_count} experiences for {archetype}")
    print(f"===========================")
    
    return pois
