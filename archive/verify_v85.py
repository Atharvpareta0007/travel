import asyncio
import json
import traceback
from services.overpass_provider import fetch_osm_pois
from services.authority_scoring_engine import compute_authority_scores
from services.ranking_engine_v8 import rank_pois

async def verify_v85():
    for city in ["Paris", "Varanasi"]:
        print(f"\n--- Verifying {city} (V8.5) ---")
        try:
            pois = await fetch_osm_pois(city)
            from services.poi_intelligence import segregate_and_filter_pois
            cleaned, _ = segregate_and_filter_pois(pois)
            
            # Use real scoring pipeline
            scored = compute_authority_scores(cleaned, ["Culture", "History"], num_days=2)
            
            # v8_final_score is already attached by compute_authority_scores
            # but rank_pois performs the slot allocation
            final_pool = rank_pois(scored, num_days=2, interests=["Culture", "History"])
            
            print(f"Final Selection Size: {len(final_pool)}")
            
            # Now call the scheduler
            from services.scheduler import generate_schedule
            from services.discovery_engine import get_all_restaurants
            
            restaurants = get_all_restaurants(city)
            schedule = generate_schedule(city, final_pool, restaurants, num_days=2, interests=["Culture", "History"])
            
            print(f"Schedule Result: {len(schedule.get('days', []))} days")
            for day in schedule.get("days", []):
                print(f"  Day {day['day']}: {len(day['activities'])} activities")
                
        except Exception as e:
            print(f"FAILED for {city}: {e}")
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(verify_v85())
