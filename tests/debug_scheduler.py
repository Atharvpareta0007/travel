#!/usr/bin/env python3

import asyncio
import sys
import os
import json

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def debug_scheduler():
    """Debug what the scheduler is outputting."""
    
    print("🔍 Debugging scheduler output...")
    
    # Import scheduler
    from services.scheduler import generate_schedule
    from services.poi_selector_v97 import select_pois_v97
    from services.discovery_engine import discover_attractions
    
    # Get POIs for Paris
    pois = await discover_attractions("Paris", interests=["culture", "heritage"])
    print(f"📍 Found {len(pois)} POIs")
    
    # Select POIs
    selected_pois = select_pois_v97(pois, "Paris", interests=["culture", "heritage"], num_days=2)
    print(f"📍 Selected {len(selected_pois)} POIs")
    
    # Generate schedule
    schedule = generate_schedule(selected_pois, "Paris", num_days=2)
    
    print(f"\n📅 Schedule type: {type(schedule)}")
    print(f"📅 Schedule keys: {list(schedule.keys()) if isinstance(schedule, dict) else 'Not a dict'}")
    
    if isinstance(schedule, dict):
        days = schedule.get("days", [])
        print(f"\n📅 Days type: {type(days)}")
        print(f"📅 Days count: {len(days)}")
        
        if isinstance(days, list) and len(days) > 0:
            print(f"\n📅 First day type: {type(days[0])}")
            if isinstance(days[0], dict):
                print(f"📅 First day keys: {list(days[0].keys())}")
                activities = days[0].get("activities", [])
                print(f"📅 First day activities: {len(activities)}")
                if activities:
                    print(f"📅 First activity sample: {json.dumps(activities[0], indent=2)[:300]}...")

if __name__ == "__main__":
    asyncio.run(debug_scheduler())
