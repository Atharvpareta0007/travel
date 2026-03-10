import asyncio
import json
import traceback
from services.overpass_provider import fetch_osm_pois
from services.authority_scoring_engine import compute_authority_scores
from services.scheduler import generate_schedule

async def debug_full_pipeline():
    city = "Varanasi"
    print(f"\n--- Full Pipeline Debug: {city} ---")
    try:
        pois = await fetch_osm_pois(city)
        from services.poi_intelligence import segregate_and_filter_pois
        cleaned, _ = segregate_and_filter_pois(pois)
        
        # 1. Scoring & Ranking
        scored = compute_authority_scores(cleaned, ["Culture", "History"], num_days=2)
        print(f"Ranked pool size: {len(scored)}")
        
        # 2. Scheduling
        # Mock restaurants since fetch_osm_pois might not return many for Varanasi
        from services.providers.db_provider import DBProvider
        db = DBProvider()
        restaurants = db.get_restaurants(city, limit=20)
        
        schedule = generate_schedule(city, scored, restaurants, num_days=2, interests=["Culture", "History"])
        
        print(f"Schedule generated with {len(schedule.get('days', []))} days")
        for day in schedule.get("days", []):
            acts = [a for a in day.get("activities", []) if not a.get("is_meal")]
            print(f"  Day {day['day']}: {len(acts)} POIs")
            for a in day.get("activities", []):
                print(f"    {a.get('time')} - {a.get('place_name')} ({a.get('type')})")
                
    except Exception as e:
        print(f"CRASHED: {e}")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_full_pipeline())
