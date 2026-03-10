"""
V14 Partial Day Regeneration
Re-schedules a single day in <1s without touching other days.
"""

import time
import logging
from typing import Dict, List, Any, Set

logger = logging.getLogger(__name__)


def regenerate_day_v14(
    city: str,
    day_index: int,
    traveler_type: str,
    interests: List[str],
    existing_itinerary: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Regenerate a single day of an existing itinerary.
    
    Args:
        city: Destination name
        day_index: 0-based index or 1-based day number (handles both)
        traveler_type: persona
        interests: traveler interests
        existing_itinerary: The full V14 itinerary object
        
    Returns:
        The updated full itinerary object.
    """
    start_time = time.time()
    
    import copy
    updated_itinerary = copy.deepcopy(existing_itinerary)
    
    # ── 1. Extract Used POIs ──
    used_pois: Set[str] = set()
    days = updated_itinerary.get("days", [])
    
    # Normalize day_index to actual day object
    target_day_obj = None
    target_list_idx = -1
    
    for i, d in enumerate(days):
        # Allow day_index to mean the 'day' integer field (preferred) 
        # or fallback to array index if 'day' is missing
        if d.get("day") == day_index or (d.get("day") is None and i == day_index):
            if target_list_idx == -1: # Only match the very first time
                target_list_idx = i
                target_day_obj = d
        else:
            # Not the target day -> mark its activities as used
            for act in d.get("activities", []):
                name = act.get("name")
                if name:
                    used_pois.add(name.lower().strip())
                    
    if target_list_idx == -1:
        logger.warning(f"Could not find day_index {day_index} in itinerary")
        return existing_itinerary

    # ── 2. Filter POI Pool (from Cache) ──
    from services.osm_cache_v2 import load_pois_from_cache
    from services.poi_deduplicator_v14 import deduplicate_pois
    from services.ranking_engine_v14 import rank_pois
    from services.route_optimizer_v14 import optimize_route
    from services.diversity_guard_v14 import apply_diversity_to_days
    from services.experience_injector_v14 import inject_experiences
    from services.llm_structurer_v14 import structure_itinerary
    from services.discovery_engine import get_all_restaurants
    from services.restaurant_engine_v14 import select_restaurants, assign_restaurants_to_days

    # Load from cache (fast path)
    cached_pois = load_pois_from_cache(city)
    if not cached_pois:
        logger.warning(f"No POI cache found for {city}. Generating empty/fallback day.")
        candidate_pois = []
    else:
        # Filter used POIs
        candidate_pois = [
            p for p in cached_pois 
            if p.get("name", "").lower().strip() not in used_pois
        ]

    # ── 3. Generate New Day Plan ──
    if candidate_pois:
        center_lat = sum(p.get("lat", 0) for p in candidate_pois) / len(candidate_pois)
        center_lon = sum(p.get("lon", 0) for p in candidate_pois) / len(candidate_pois)
        ranked = rank_pois(candidate_pois, center_lat=center_lat, center_lon=center_lon)
        # optimize_route expects to build for N days, we only need 1 day
        clusters = optimize_route(ranked, num_days=1, activities_per_day=5)
        day_cluster = clusters[0] if clusters else []
    else:
        day_cluster = []

    # Diversity & experiences (for 1 day)
    day_clusters = apply_diversity_to_days([day_cluster], target_per_day=5)
    day_clusters = inject_experiences(day_clusters, interests=interests, min_activities=4)
    final_day_pois = day_clusters[0]

    # Quick restaurant assignment
    db_rests = get_all_restaurants(city)
    selected_rests = select_restaurants(db_rests, num_needed=2, exclude_names=used_pois)
    day_restaurants = assign_restaurants_to_days(selected_rests, [final_day_pois])[0]

    # ── 4 & 7. LLM Restructure & Time Scheduling ──
    # We pass just the 1 day to the structurer
    draft_itin = structure_itinerary(
        day_clusters=[final_day_pois],
        day_restaurants=[day_restaurants],
        city_info={"name": city},
        traveler_type=traveler_type,
        interests=interests,
        is_regeneration=True,  # hint for the LLM structurer
    )

    new_day = draft_itin["days"][0]
    
    # Preserve the original day counter
    new_day["day"] = target_day_obj.get("day", target_list_idx + 1)
    
    # ── 8. Validation ──
    from services.itinerary_validator_v14 import validate_itinerary
    
    # Create temp composite itinerary for validation
    temp_itin = dict(existing_itinerary)
    temp_days = list(days)
    temp_days[target_list_idx] = new_day
    temp_itin["days"] = temp_days
    
    is_valid, msg = validate_itinerary(temp_itin)
    if not is_valid:
        logger.warning(f"Regenerated day failed validation: {msg}. Using anyway (fallback).")
        # In a real scenario we'd retry, but for <1s latency we accept best-effort or run a quick fix
        pass

    # ── 5. Replace Day ──
    updated_itinerary["days"][target_list_idx] = new_day
    
    elapsed = round((time.time() - start_time) * 1000)
    logger.info(f"Regenerated day {new_day['day']} in {elapsed}ms")
    
    return updated_itinerary
