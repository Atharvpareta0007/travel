import asyncio
import time
import json
from services.restaurant_engine_v14 import select_restaurants, calculate_popularity, infer_cuisine

def test_intel_scoring():
    print("--- Testing Restaurant Intelligence Scoring ---")
    
    # Sample restaurant data
    test_restaurants = [
        {
            "name": "Ichiran Ramen",
            "cuisine": "ramen",
            "tag_count": 12,
            "osm_tags": {"website": "https://ichiran.com", "phone": "123456", "amenity": "restaurant"}
        },
        {
            "name": "Quick Burger",
            "cuisine": "burger",
            "tag_count": 2,
            "osm_tags": {"amenity": "fast_food"}
        },
        {
            "name": "Sushi Dai",
            "cuisine": "", # Testing inference
            "tag_count": 15,
            "osm_tags": {"website": "https://sushidai.jp", "amenity": "restaurant"}
        },
        {
            "name": "Chappan Dukan",
            "cuisine": "street_food",
            "tag_count": 20,
            "osm_tags": {"amenity": "food_court", "description": "Famous street food street in Indore"}
        }
    ]
    
    start_time = time.time()
    
    # 1. Test Cuisine Inference
    for r in test_restaurants:
        if not r["cuisine"]:
            r["cuisine"] = infer_cuisine(r["name"])
            print(f"Inferred cuisine for {r['name']}: {r['cuisine']}")
    
    # 2. Test Ranking Performance
    selection = select_restaurants(
        test_restaurants,
        country="Japan",
        num_needed=2,
        interests=["food", "heritage"]
    )
    
    elapsed_ms = (time.time() - start_time) * 1000
    
    print(f"\nRanking Performance: {elapsed_ms:.2f}ms (Target: <50ms)")
    
    print("\nSelected Top Restaurants for Japan:")
    for r in selection:
        print(f"- {r['name']} (Cuisine: {r['cuisine']}, Score: {r['intelligence_score']:.2f})")
    
    # Verify Ichiran and Sushi Dai are on top for Japan
    top_names = [r["name"] for r in selection]
    if "Ichiran Ramen" in top_names and "Sushi Dai" in top_names:
        print("\n✅ QUALITY PASS: Tokyo/Japan favorites correctly prioritized.")
    else:
        print("\n❌ QUALITY FAIL: Tokyo favorites missing from top results.")

    if elapsed_ms < 50:
        print("✅ SPEED PASS: Ranking completed in <50ms.")
    else:
        print("❌ SPEED FAIL: Ranking too slow.")

if __name__ == "__main__":
    test_intel_scoring()
