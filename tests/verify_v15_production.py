import asyncio
import time
import json
from services.pipeline_v14 import generate_itinerary_v14

async def test_city(city_name, days=3):
    print(f"\n--- Testing {city_name} ({days} days) ---")
    start = time.time()
    
    try:
        result = await generate_itinerary_v14(
            destination=city_name,
            days=days,
            traveler_type="couple",
            interests=["heritage", "food", "nature"]
        )
        
        elapsed = (time.time() - start) * 1000
        print(f"Latency: {elapsed:.2f}ms")
        
        # Check for landmarks
        landmarks = []
        for day in result.get("days", []):
            for act in day.get("activities", []):
                if act.get("is_global_landmark"):
                    landmarks.append(act["name"])
        
        print(f"Detected Global Landmarks: {list(set(landmarks))}")
        
        # Validation checks
        if "days" not in result or len(result["days"]) != days:
            print("❌ Day count mismatch")
        elif len(landmarks) < 2:
            print(f"❌ Low landmark count ({len(landmarks)})")
        elif elapsed > 3000:
            print(f"⚠️ Latency high: {elapsed:.2f}ms")
        else:
            print("✅ SUCCESS: Quality & Performance verified.")
            
    except Exception as e:
        print(f"❌ CRITICAL ERROR for {city_name}: {e}")

async def run_suite():
    # Pre-load model manually if needed (background task would usually do it)
    from services.vector_search_v14 import _get_model
    _get_model()
    
    await test_city("Tokyo")
    await test_city("Paris")
    await test_city("New York")

if __name__ == "__main__":
    asyncio.run(run_suite())
