"""
Authority Scoring Engine

V8 Wrapper: Delegates scoring to ranking_engine_v8.
Retains backward-compatible exports (CATEGORY_PRIORITY, INTEREST_BOOST)
for other modules that import them.
"""

import math
from typing import List, Dict, Set

# Base Category Priority mapping (retained for backward compat)
CATEGORY_PRIORITY = {
    "palace": 100,
    "fort": 95,
    "temple": 90,
    "museum": 85,
    "heritage": 85,
    "monument": 75,
    "park": 60,
    "garden": 60,
    "church": 50,
    "mosque": 50,
    "waterfall": 45,
    "viewpoint": 45,
    "artwork": 40,
    "memorial": 40,
    "gallery": 40,
    "attraction": 30
}

# Interest mapping (retained for backward compat)
INTEREST_BOOST = {
    "heritage": {"monument", "fort", "palace", "temple", "heritage", "church", "mosque"},
    "culture": {"museum", "gallery", "artwork", "monument", "temple"},
    "nature": {"park", "garden", "viewpoint", "waterfall"},
    "adventure": {"viewpoint", "waterfall", "fort", "park"}
}


def compute_authority_scores(
    attractions: List[Dict],
    interests: List[str],
    num_days: int = 2
) -> List[Dict]:
    """
    V8.1 Wrapper: Runs the full V8.1 pipeline.
    
    0. Semantic Sanitation (V8.1) — reject non-visit-worthy objects
    1. Wiki Authority Engine (batch scoring)
    2. POI Classifier (tier classification)
    3. Ranking Engine V8 (final scoring with dampening)
    """
    if not attractions:
        return []
    
    # Layer 0: V8.1 Semantic Sanitation
    from services.poi_classifier import sanitize_pois
    attractions = sanitize_pois(attractions)
    
    if not attractions:
        return []
        
    # FIX 1 — Pre-Trim POIs (Critical)
    from services.pretrim_layer import pretrim_pois
    attractions = pretrim_pois(attractions, limit=200)
    
    # Layer 2: Wiki Authority
    from services.wiki_authority_engine import batch_score_pois
    batch_score_pois(attractions)
    
    # Layer 1: Classification
    from services.poi_classifier import classify_all
    classify_all(attractions)
    
    # Layer 3: Ranking
    from services.ranking_engine_v8 import rank_pois
    ranked = rank_pois(attractions, interests=interests, num_days=num_days)
    
    # Feature 1: Landmark Dominance Layer (V9.3)
    try:
        from services.landmark_dominance import apply_landmark_dominance
        ranked = apply_landmark_dominance(ranked)
    except Exception as e:
        logger.warning(f"Landmark dominance layer failed: {e}")
    
    # Attach backward-compat tier labels
    for a in ranked:
        v8_tier = a.get("v8_tier", "tier_3")
        if v8_tier == "tier_1":
            a["tier"] = "A"
            a["is_signature"] = True
        elif v8_tier == "tier_2":
            a["tier"] = "B"
            a["is_signature"] = False
        else:
            a["tier"] = "C"
            a["is_signature"] = False
    
    return ranked
