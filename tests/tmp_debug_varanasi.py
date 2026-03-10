import asyncio
import time
from services.overpass_provider import fetch_osm_pois
from services.poi_intelligence import segregate_and_filter_pois
from services.authority_scoring_engine import compute_authority_scores
from services.poi_intelligence import apply_global_landmarks
from services.diversity_guard import apply_diversity_guard
from services.scheduler import detect_city_archetype, generate_schedule
from services.discovery_engine import get_all_restaurants

async def debug_varanasi():
    city = "Varanasi"
    interests = ["Culture", "History"]
    num_days = 2
    
    print(f"--- Debugging {city} ---")
    
    # 1. Fetch
    raw_pois = await fetch_osm_pois(city)
    print(f"Raw OSM: {len(raw_pois)}")
    
    # 2. Filter
    cleaned_pois, osm_restaurants = segregate_and_filter_pois(raw_pois)
    print(f"Cleaned POIs: {len(cleaned_pois)}")
    
    # 3. Archetype (Early)
    arch_data = detect_city_archetype(cleaned_pois)
    archetype = arch_data.get("type", "metropolitan_modern")
    print("\n--- ARCHETYPE DEBUG BLOCK ---")
    print(f"Archetype Data: {arch_data}")
    print(f"Selected Archetype: {archetype}")
    print("-----------------------------\n")
    
    # Hydrate
    for p in cleaned_pois:
        p["city_archetype"] = archetype
        p["religious_ratio"] = arch_data.get("religious_ratio", 0)
        p["heritage_ratio"] = arch_data.get("heritage_ratio", 0)
        
    # 4. Score
    scored_pois = compute_authority_scores(cleaned_pois, interests, num_days=num_days)
    boosted = apply_global_landmarks(scored_pois)
    pois = apply_diversity_guard(boosted, archetype=archetype)
    print(f"Final Scored Pool: {len(pois)}")
    
    # 5. Restaurants
    restaurants = get_all_restaurants(city)
    print(f"Restaurants Found: {len(restaurants)}")
    
    # 6. Schedule
    try:
        schedule = generate_schedule(city, pois, restaurants, num_days, interests)
        print(f"Schedule Result: {len(schedule.get('days', [])) if schedule else 0} days")
        if schedule:
            for d in schedule.get("days", []):
                print(f"  Day {d['day']}: {len(d['activities'])} activities")
    except Exception as e:
        print(f"Schedule Failed: {e}")

if __name__ == "__main__":
    asyncio.run(debug_varanasi())
