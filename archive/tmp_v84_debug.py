import asyncio
import json
import traceback
from services.overpass_provider import fetch_osm_pois
from services.authority_scoring_engine import compute_authority_scores
from services.ranking_engine_v8 import rank_pois

async def debug_v84():
    for city in ["Paris", "Varanasi"]:
        print(f"\n--- Debugging {city} (V8.4) ---")
        try:
            pois = await fetch_osm_pois(city)
            from services.poi_intelligence import segregate_and_filter_pois
            cleaned, _ = segregate_and_filter_pois(pois)
            
            scored = compute_authority_scores(cleaned, ["Culture", "History"], num_days=2)
            print(f"Success for {city}! Pool size: {len(scored)}")
        except Exception as e:
            print(f"FAILED for {city}: {e}")
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_v84())
