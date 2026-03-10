import asyncio
import logging
import sys
import os

# Add current directory to path
sys.path.append(os.getcwd())

from services.overpass_provider import fetch_osm_pois
from services.tourism_classifier import filter_pois_v44_soft
from services.wikipedia_authority import get_wikipedia_score
from services.authority_scoring_engine import compute_authority_scores
from services.poi_intelligence import (
    filter_noise, 
    apply_v44_identity_logic,
    apply_tourism_bias, 
    compute_density_score, 
    balance_pool,
    debug_tiers
)

async def debug_indore():
    city = "Indore"
    days = 3
    interests = ["heritage", "nature"]
    required_minimum = days * 4

    print(f"--- Debugging V4.4 Pipeline for {city} ---")
    
    # 1. Fetch
    raw_pois = await fetch_osm_pois(city)
    print(f"Raw POIs: {len(raw_pois)}")

    # 2. Wikipedia Scoring
    for poi in raw_pois:
        poi["wikipedia_score"] = get_wikipedia_score(poi["name"])

    # 3. Filtering Strategy
    print("\nPhase 1: Strict Filtering")
    valid_pois = filter_pois_v44_soft(raw_pois, strict=True)
    
    def dedupe(poi_list):
        unique = {}
        for p in poi_list:
            name_key = p.get("name", "").lower().strip()
            if name_key not in unique:
                unique[name_key] = p
        return list(unique.values())

    unique_pois = dedupe(valid_pois)
    print(f"Strict Unique POIs: {len(unique_pois)}")

    if len(unique_pois) < required_minimum:
        print(f"Expanding to LOOSE filtering (required {required_minimum})")
        valid_pois = filter_pois_v44_soft(raw_pois, strict=False)
        unique_pois = dedupe(valid_pois)
        print(f"Loose Unique POIs: {len(unique_pois)}")

    # 4. Authority Scoring
    scored_pois = compute_authority_scores(unique_pois, interests)
    
    # 5. Intelligence Layer
    original_pool_size = len(scored_pois)
    pois = filter_noise(scored_pois)
    pois = apply_v44_identity_logic(pois, interests)
    pois = apply_tourism_bias(pois)
    pois = compute_density_score(pois)
    final_pool = balance_pool(pois)
    
    debug_tiers(original_pool_size, scored_pois, final_pool)
    
    print(f"\nFinal Pool Size: {len(final_pool)}")
    print("Top 5 POIs:")
    for p in final_pool[:5]:
        print(f" - {p['name']} | Tier: {p['tier']} | Score: {p['authority_score']}")

if __name__ == "__main__":
    asyncio.run(debug_indore())
