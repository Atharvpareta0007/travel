"""
V14 Restaurant Intelligence Engine — Sophisticated selection with cuisine inference and popularity scoring.
"""

import logging
import math
from typing import List, Dict, Any, Optional, Set

logger = logging.getLogger(__name__)

# Country → preferred cuisine mapping
_LOCAL_CUISINE = {
    "India": ["indian", "north indian", "south indian", "mughlai", "street food", "thali"],
    "Japan": ["sushi", "ramen", "japanese", "izakaya", "tempura", "unagi", "fugu"],
    "Italy": ["italian", "pizza", "pasta", "trattoria", "gelato"],
    "France": ["french", "bistro", "brasserie", "patisserie", "michelin"],
    "Thailand": ["thai", "street food", "curry", "pad thai"],
    "Mexico": ["mexican", "tacos", "street food", "tequila"],
    "Turkey": ["turkish", "kebab", "meze", "turkish delight"],
    "Spain": ["spanish", "tapas", "paella", "churros"],
    "China": ["chinese", "dim sum", "noodles", "szechuan", "cantonese"],
    "Indonesia": ["indonesian", "nasi", "satay", "gado-gado"],
    "United States": ["american", "bbq", "diner", "burger", "steakhouse"],
    "United Kingdom": ["british", "pub food", "fish and chips", "afternoon tea"],
    "Ghana": ["ghanaian", "west african", "fufu", "jollof"],
    "United Arab Emirates": ["arabic", "lebanese", "middle eastern", "shawarma"],
}

_CUISINE_KEYWORDS = {
    "sushi": ["sushi", "sashimi", "nigiri"],
    "ramen": ["ramen", "noodle", "udon", "soba"],
    "pizza": ["pizza", "pizzeria"],
    "burger": ["burger", "hamburger", "grill"],
    "indian": ["indian", "curry", "masala", "dhaba"],
    "chinese": ["chinese", "wok", "dim sum"],
    "kebab": ["kebab", "grill", "turkish"],
    "bbq": ["bbq", "barbeque", "smokehouse"],
}


def infer_cuisine(name: str) -> str:
    """Infer cuisine from restaurant name if tags are missing."""
    name_lower = name.lower()
    for cuisine, keywords in _CUISINE_KEYWORDS.items():
        if any(k in name_lower for k in keywords):
            return cuisine
    return "unknown"


def calculate_popularity(restaurant: Dict) -> float:
    """
    Compute popularity_score = log(tag_count + 1) + name_length_bonus + cuisine_presence_bonus
    """
    tag_count = restaurant.get("tag_count", 0)
    name = restaurant.get("name", "")
    cuisine = restaurant.get("cuisine", "")
    
    score = math.log1p(tag_count)
    
    # name_length_bonus (up to 0.5)
    score += min(len(name) / 40.0, 0.5)
    
    # cuisine_presence_bonus
    if cuisine and cuisine != "unknown":
        score += 1.0
        
    # Rich metadata bonus (phone, website, etc)
    osm_tags = restaurant.get("osm_tags", {})
    if osm_tags.get("website") or osm_tags.get("url"):
        score += 0.5
    if osm_tags.get("phone"):
        score += 0.3
        
    return score


def select_restaurants(
    restaurants: List[Dict],
    country: Optional[str] = None,
    num_needed: int = 6,
    exclude_names: Optional[Set[str]] = None,
    interests: Optional[List[str]] = None,
) -> List[Dict[str, Any]]:
    """
    Select high-quality restaurants using multi-signal ranking.
    0.40 Popularity + 0.30 Cuisine Match + 0.20 Semantic (Interests) + 0.10 Distance (ignored here, used in assignment)
    """
    if not restaurants:
        return []

    exclude = {n.lower() for n in (exclude_names or set())}
    local_pref = _LOCAL_CUISINE.get(country, [])
    user_interests = [i.lower() for i in (interests or [])]

    scored_candidates = []
    for r in restaurants:
        name = r.get("name", "")
        if name.lower() in exclude:
            continue
            
        # 1. Cuisine Detection/Inference
        cuisine = r.get("cuisine", "").lower()
        if not cuisine or cuisine == "unknown":
            cuisine = infer_cuisine(name)
            r["cuisine"] = cuisine
            
        # 2. Popularity Score
        pop_score = calculate_popularity(r)
        
        # 3. Cuisine Match Score (Local Preference)
        match_score = 0
        if any(lp in cuisine for lp in local_pref):
            match_score = 1.0
        elif any(lp in name.lower() for lp in local_pref):
            match_score = 0.8
            
        # 4. Semantic Similarity (User Interests)
        semantic_score = 0
        if user_interests:
            if any(i in cuisine or i in name.lower() for i in user_interests):
                semantic_score = 1.0
        
        # 5. Final Ranking Score (Distance is 0 here as we haven't anchored to POIs yet)
        final_score = (0.40 * pop_score) + (0.30 * match_score) + (0.20 * semantic_score)
        
        r["intelligence_score"] = final_score
        scored_candidates.append(r)

    # Sort and pick
    scored_candidates.sort(key=lambda x: x["intelligence_score"], reverse=True)
    
    # Selection Rule: Ensure we have enough top candidates
    selected = scored_candidates[:num_needed]
    
    logger.info(f"[RESTAURANT_INTEL] Ranked {len(scored_candidates)} restaurants. Best: {selected[0]['name'] if selected else 'None'}")
    return selected


def assign_restaurants_to_days(
    restaurants: List[Dict],
    day_clusters: List[List[Dict]],
) -> List[List[Dict]]:
    """
    Assign 1 lunch and 1 dinner per day near the POI cluster.
    """
    def _haversine(lat1, lon1, lat2, lon2):
        R = 6371
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2
             + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
             * math.sin(dlon / 2) ** 2)
        return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    if not restaurants:
        return [[] for _ in day_clusters]

    used_names = set()
    itinerary_restaurants = []

    for cluster in day_clusters:
        if not cluster:
            itinerary_restaurants.append([])
            continue

        c_lat = sum(p.get("lat", 0) for p in cluster) / len(cluster)
        c_lon = sum(p.get("lon", 0) for p in cluster) / len(cluster)

        # Re-score with Distance signal (0.10 weight)
        day_scored = []
        for r in restaurants:
            r_name = r.get("name", "").lower()
            if r_name in used_names:
                continue
                
            dist = _haversine(c_lat, c_lon, r.get("lat", 0), r.get("lon", 0))
            # 0.10 distance signal: inverse square distance clamped
            dist_score = 1.0 / (1.0 + dist)
            
            final_score = r.get("intelligence_score", 0) + (0.10 * dist_score)
            day_scored.append((final_score, r))

        day_scored.sort(key=lambda x: x[0], reverse=True)
        
        # Take 2 closest/best (Lunch & Dinner)
        selections = []
        for _, r in day_scored[:2]:
            selections.append(r)
            used_names.add(r.get("name", "").lower())
            
        itinerary_restaurants.append(selections)

    return itinerary_restaurants
