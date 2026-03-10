import asyncio
import logging
import sys
from services.overpass_provider import fetch_osm_pois
from services.wikipedia_authority import get_wikipedia_score
from services.tourism_classifier import filter_pois_v44_soft, is_significant
from services.authority_scoring_engine import compute_authority_scores
from services.poi_intelligence import (
    filter_noise, 
    apply_city_archetype,
    apply_v44_identity_logic,
    apply_tourism_bias, 
    compute_density_score, 
    balance_pool
)
from services.scheduler import generate_schedule, DBProvider

# Configure logging to stdout
logging.basicConfig(level=logging.INFO, stream=sys.stdout)

async def debug_varanasi():
    city = "Varanasi"
    days = 3
    interests = ["heritage", "nature", "local life"]
    
    print(f"\n--- DEBUGGING VARANASI ({days} DAYS) ---")
    
    # 1. Fetch
    raw_pois = await fetch_osm_pois(city)
    print(f"Raw POIs: {len(raw_pois)}")
    
    for poi in raw_pois:
        poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
        
    # 2. Pipeline
    valid_pois = filter_pois_v44_soft(raw_pois, strict=True)
    def dedupe(poi_list):
        unique = {}
        for p in poi_list:
            name_key = p.get("normalized_name") or p.get("name", "").lower().strip()
            if name_key not in unique:
                unique[name_key] = p
        return list(unique.values())
    unique_pois = dedupe(valid_pois)
    
    significant_pool = [p for p in unique_pois if is_significant(p)]
    processing_pool = significant_pool if len(significant_pool) >= days * 4 else unique_pois
    print(f"Processing Pool: {len(processing_pool)}")
    
    scored_pois = compute_authority_scores(processing_pool, interests)
    pois = filter_noise(scored_pois)
    pois = apply_city_archetype(pois)
    pois = apply_v44_identity_logic(pois, interests)
    pois = apply_tourism_bias(pois)
    pois = compute_density_score(pois)
    final_pool = balance_pool(pois)
    print(f"Final Pool for Scheduler: {len(final_pool)}")
    
    cat_counts = {}
    for p in final_pool:
        cat = p.get("category", "unknown")
        cat_counts[cat] = cat_counts.get(cat, 0) + 1
    print("Category Counts in Final Pool:", cat_counts)
    
    non_rel_pois = [p for p in final_pool if not (p.get("is_religious") or p.get("category") in ["temple", "shrine", "place_of_worship"])]
    print(f"Non-Religious POIs in Final Pool: {len(non_rel_pois)}")
    print("Top 10 Non-Religious POIs:")
    for p in non_rel_pois[:10]:
        print(f" - {p.get('name')} ({p.get('category')}) | Score: {p.get('authority_score')} | Religious: {p.get('is_religious')}")
    
    # 3. Schedule
    # Mock DBProvider for restaurants if needed, but generate_schedule does its own DB fetch
    try:
        from services.providers.db_provider import DBProvider
        # Ensure we have restaurants
        rests = DBProvider().get_restaurants(city, limit=10)
        print(f"Found {len(rests)} restaurants.")
        
        schedule = generate_schedule(
            city=city,
            attractions=final_pool,
            restaurants=rests,
            num_days=days,
            interests=interests
        )
        
        if "error" in schedule:
            print("ERROR in schedule:", schedule["error"])
        else:
            print("SUCCESS! Generated schedule.")
            for day in schedule['days']:
                print(f"Day {day['day_number']}: {len([a for a in day['activities'] if not a.get('is_meal')])} activities")
                
    except Exception as e:
        print("EXCEPTION in debug:")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_varanasi())
