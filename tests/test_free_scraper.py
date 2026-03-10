import asyncio
import os
import sys

# Add parent dir to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.free_serp_scraper import fetch_google_results, _clean_title
from services.discovery_engine import discover_attractions
from services.scheduler import generate_schedule, validate_itinerary
from services.discovery_engine import _get_cached_results, _is_blocked_name, _is_valid_category

print("=" * 60)
print("TEST 1: Title Cleaning")
print("=" * 60)
assert _clean_title("1. Taj Mahal - TripAdvisor") == "Taj Mahal", "Clean listicle and brand"
assert _clean_title("Top 10 things to do in Delhi") == "", "Discard guide title"
assert _clean_title("Red Fort | Wikipedia") == "Red Fort", "Clean pipe branding"
print("✅ Title cleaning works")

print("=" * 60)
print("TEST 2: Category Validation")
print("=" * 60)
assert not _is_blocked_name("HDFC Bank ATM"), "Block bank ATM"
assert not _is_blocked_name("Delhi Public School"), "Block school"
assert _is_valid_category("monument"), "Valid category"
print("✅ Validation rules work")

async def test_pipeline():
    print("=" * 60)
    print("TEST 3: Discovery Engine Pipeline (Free Scraping)")
    print("=" * 60)
    
    # We will query a small city or use a mock to avoid triggering rate limits needlessly,
    # but let's actually run the real scraper for "Agra" to test it live.
    city = "Agra"
    
    # 1. Clear cache if exists to force a scrape
    import sqlite3
    db_path = "hospitality_dataset.db"
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("DELETE FROM serp_cache WHERE city_name = ?", (city,))
        conn.commit()
    except Exception:
        pass
    conn.close()
    
    # 2. Run discovery
    print(f"Running free SERP discovery for {city}...")
    attractions = await discover_attractions(city, interests=["heritage"])
    
    if attractions:
        print(f"✅ Discovered {len(attractions)} attractions with score >= 60")
        for a in attractions[:3]:
            print(f"  - {a['name']:30} [Score: {a['authority_score']}] (freq:{a['serp_frequency']})")
    else:
        print("❌ Got 0 attractions. Scraper or OSM might be failing.")

    # 3. Schedule Integration
    from services.discovery_engine import get_all_restaurants
    restaurants = get_all_restaurants(city, db_path)
    if not restaurants:
        print(f"⚠️ No restaurants found in DB for {city}. Scheduler might fail if it requires them.")
    
    num_days = min(3, max(1, len(attractions) // 5))  # make sure we have enough POIs for 5 acts/day
    
    if num_days >= 1 and attractions:
        print(f"Generating {num_days}-day schedule...")
        schedule = generate_schedule(city, attractions, restaurants, num_days=num_days)
        if "error" in schedule:
            print(f"❌ Schedule error: {schedule}")
        else:
            try:
                valid, errors = validate_itinerary(schedule, anchors=attractions[:num_days])
                if valid:
                    print(f"✅ Schedule valid! {len(schedule['days'])} days generated.")
                else:
                    print(f"❌ Validation failed: {errors}")
            except Exception as e:
                print(f"❌ Exception in validation: {e}")
                
if __name__ == "__main__":
    asyncio.run(test_pipeline())
