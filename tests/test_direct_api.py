#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.main import V4GenerateRequest
import json

async def test_direct_api():
    print("🔥 Testing Direct API Function (No HTTP Server)")
    print("=" * 60)
    
    # Test Varanasi directly
    try:
        from api.main import generate_v4_itinerary
        
        request = V4GenerateRequest(
            destination="Paris",
            days=2,
            interests=["Culture", "History"]
        )
        
        print("🚀 Calling generate_v4_itinerary directly...")
        result = await generate_v4_itinerary(request)
        
        print("✅ SUCCESS!")
        print(f"Result type: {type(result)}")
        print(f"Result: {result}")
        print(f"Version: {result.get('version')}")
        print(f"Days: {len(result.get('days', []))}")
        
        if result.get('days'):
            total_activities = sum(len(day.get('activities', [])) for day in result['days'])
            print(f"Total Activities: {total_activities}")
            
            for i, day in enumerate(result['days']):
                print(f"\nDay {i+1}:")
                for activity in day.get('activities', []):
                    name = activity.get('name', 'Unknown')  # Fixed: use 'name' not 'place_name'
                    is_meal = activity.get('is_meal', False)
                    cat = activity.get('category', 'Unknown')
                    print(f"  - [{'MEAL' if is_meal else 'POI'}] {name} ({cat})")
        else:
            print("❌ No days in result!")
            
    except Exception as e:
        print(f"❌ DIRECT API ERROR: {e}")
        import traceback
        print("\n🔥 FULL STACK TRACE 🔥")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_direct_api())
