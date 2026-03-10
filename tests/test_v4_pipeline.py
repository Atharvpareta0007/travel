import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.overpass_provider import fetch_osm_pois
from services.tourism_classifier import is_valid_tourism_poi
from services.wikipedia_authority import get_wikipedia_score
from services.authority_scoring_engine import compute_authority_scores
from services.scheduler import generate_schedule, validate_itinerary
from services.discovery_engine import get_all_restaurants

async def test_v4_pipeline():
    city = "Jaipur"
    interests = ["heritage", "culture"]
    num_days = 1
    
    print(f"============================================================")
    print(f"TESTING V4 INTELLIGENCE ENGINE (Offline) - {city}")
    print(f"============================================================")
    
    print("1. Fetching OSM Overpass POIs...")
    raw_pois = await fetch_osm_pois(city)
    print(f"   => Found {len(raw_pois)} raw OSM elements")
    
    print("\n2. Applying Strict Tourism Classifier...")
    valid_pois = []
    for poi in raw_pois:
        if is_valid_tourism_poi(poi["tags"], poi["name"]):
            poi["category"] = poi["tags"].get("tourism") or poi["tags"].get("historic") or "attraction"
            valid_pois.append(poi)
    print(f"   => Kept {len(valid_pois)} valid tourism POIs")
    
    print("\n3. Wikipedia Authority Scoring...")
    for poi in valid_pois:
        poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
        
    scored_pois = compute_authority_scores(valid_pois, interests)
    print(f"   => Kept {len(scored_pois)} POIs passing Authority threshold (score >= 50)")
    
    if scored_pois:
        print("\n   Top 5 POIs:")
        for sp in scored_pois[:5]:
            print(f"      - {sp['name']:25s} | Cat: {sp['category']:12s} | WikiViews: {sp['wikipedia_score']:8d} | Score: {sp['authority_score']:.1f}")
            
    print("\n4. Fetching DB Restaurants...")
    restaurants = get_all_restaurants(city)
    print(f"   => Found {len(restaurants)} restaurants")
    
    print("\n5. Deterministic GEO Scheduler (KMeans + Anchor Enforcement)...")
    schedule = generate_schedule(
        city=city,
        attractions=scored_pois,
        restaurants=restaurants,
        num_days=num_days,
        interests=interests
    )
    
    if "error" in schedule:
        print(f"❌ Scheduler failed: {schedule}")
        return
        
    print(f"   => Successfully generated {len(schedule.get('days', []))} days")
    
    print("\n6. Strict Validation Engine...")
    is_valid, errors = validate_itinerary(schedule, anchors=scored_pois[:num_days])
    if is_valid:
        print("   ✅ PASSED: No banks/ATMs, No dupes, Anchors enforced, WikiScores > 0, >=5 items per day")
    else:
        print(f"   ❌ FAILED:\n      " + "\n      ".join(errors))

if __name__ == "__main__":
    asyncio.run(test_v4_pipeline())
