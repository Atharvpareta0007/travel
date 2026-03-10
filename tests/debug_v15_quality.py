import asyncio
import json
import sys
import os

# Add root to path
sys.path.append(os.getcwd())

from services.pipeline_v14 import generate_itinerary_v14

async def debug_itinerary():
    print("🚀 Generating Debug Itinerary for Varanasi...")
    try:
        itinerary = await generate_itinerary_v14(
            destination="Varanasi",
            days=2,
            traveler_type="solo",
            interests=["heritage", "spirituality"]
        )
        
        # Save to a temp file for inspection
        with open("itinerary_debug.json", "w", encoding="utf-8") as f:
            json.dump(itinerary, f, indent=2)
            
        print("✅ Itinerary generated successfully!")
        print(f"Summary: {itinerary.get('summary', {}).get('trip_theme', 'No summary')}")
        print(f"Total Days: {len(itinerary.get('days', []))}")
        
        # Check first day activities
        if itinerary.get("days"):
            day1 = itinerary["days"][0]
            print(f"\nDay 1 Activities ({len(day1.get('activities', []))}):")
            for act in day1.get("activities", []):
                print(f" - [{act.get('type')}] {act.get('name')}: {act.get('description', 'No description')[:50]}...")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_itinerary())
