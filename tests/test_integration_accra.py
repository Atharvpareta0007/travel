import asyncio
import json
from services.overpass_provider import fetch_osm_pois
from services.tourism_classifier import filter_pois_v45
from services.wikipedia_authority import get_wikipedia_score
from services.authority_scoring_engine import compute_authority_scores
from services.scheduler import generate_schedule
from services.discovery_engine import get_all_restaurants

async def test_full_pipeline():
    city = "Accra"
    interests = ["heritage", "shopping"]
    
    print(f"1. Fetching OSM for {city}...")
    raw_pois = await fetch_osm_pois(city)
    print(f"Raw POIs: {len(raw_pois)}")
    
    print("2. Scoring Wikipedia...")
    for poi in raw_pois:
        poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
        
    print("3. Filtering v4.5...")
    valid_pois = filter_pois_v45(raw_pois)
    print(f"Valid POIs: {len(valid_pois)}")
    
    print("4. Scoring Authority...")
    scored_pois = compute_authority_scores(valid_pois, interests)
    
    print("5. POI Intelligence...")
    from services.poi_intelligence import (
        filter_noise, 
        apply_v44_identity_logic,
        apply_tourism_bias, 
        compute_density_score, 
        balance_pool
    )
    pois = filter_noise(scored_pois)
    pois = apply_v44_identity_logic(pois, interests)
    pois = apply_tourism_bias(pois)
    pois = compute_density_score(pois)
    final_pool = balance_pool(pois)
    print(f"Final Pool: {len(final_pool)}")
    for p in final_pool[:5]:
        print(f" - {p['name']}: wiki={p.get('wikipedia_score')}, tier={p.get('tier')}, score={p.get('authority_score')}")
    
    print("6. Fetching Restaurants...")
    restaurants = get_all_restaurants(city)
    print(f"Restaurants: {len(restaurants)}")
    
    print("7. Generating Schedule...")
    try:
        schedule = generate_schedule(
            city=city,
            attractions=final_pool,
            restaurants=restaurants,
            num_days=2,
            interests=interests
        )
        print("Success!")
        # print(json.dumps(schedule, indent=2))
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_full_pipeline())
