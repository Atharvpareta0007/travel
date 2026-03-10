"""
Test script for V14 Regenerate Day functionality.
Flow:
1. Generate an initial itinerary for Indore (caches POIs)
2. Regenerate Day 2
3. Verify latency < 1s
4. Verify Day 2 has new POIs
5. Verify Day 1 and 3 are untouched
"""

import sys
import time
import asyncio
from pprint import pprint

sys.path.insert(0, ".")

from services.pipeline_v14 import generate_itinerary_v14
from services.regenerate_day_v14 import regenerate_day_v14

async def test_regeneration():
    print("--- 1. Generating Initial Itinerary (and caching POIs) ---")
    start = time.time()
    initial_itin = await generate_itinerary_v14(
        destination="Indore",
        days=3,
        traveler_type="solo",
        interests=["culture"]
    )
    print(f"Initial generated in {time.time() - start:.2f}s")
    
    # Extract names for each day
    days_data = initial_itin.get("days", [])
    day_names = []
    for d in days_data:
        names = [a.get("name") for a in d.get("activities", [])]
        day_names.append(names)
        print(f"  Day {d['day']}: {names}")

    print("\n--- 2. Regenerating Day 2 ---")
    
    # We want to replace day 2 (index 1)
    start_regen = time.time()
    updated_itin = regenerate_day_v14(
        city="Indore",
        day_index=2, # the actual day number
        traveler_type="solo",
        interests=["culture", "food"],
        existing_itinerary=initial_itin
    )
    regen_latency = time.time() - start_regen
    print(f"Regeneration completed in {regen_latency:.3f}s")
    
    new_days_data = updated_itin.get("days", [])
    new_day_names = []
    
    for d in new_days_data:
        names = [a.get("name") for a in d.get("activities", [])]
        new_day_names.append(names)
        print(f"  Day {d['day']}: {names}")
        
    print("\n--- 3. Verifying Results ---")
    
    # Checks
    latency_ok = regen_latency < 1.0
    day1_unchanged = (day_names[0] == new_day_names[0])
    day3_unchanged = (day_names[2] == new_day_names[2])
    day2_changed = (day_names[1] != new_day_names[1])
    
    # Check for overlaps
    pool13 = set(day_names[0] + day_names[2])
    day2_set = set(new_day_names[1])
    overlap = pool13.intersection(day2_set)
    no_overlap = len(overlap) == 0
    
    print(f"Latency < 1s:         {'PASS' if latency_ok else 'FAIL'} ({regen_latency:.3f}s)")
    print(f"Day 1 Untouched:      {'PASS' if day1_unchanged else 'FAIL'}")
    print(f"Day 3 Untouched:      {'PASS' if day3_unchanged else 'FAIL'}")
    print(f"Day 2 Changed:        {'PASS' if day2_changed else 'FAIL'}")
    print(f"No POI Duplication:   {'PASS' if no_overlap else f'FAIL (Overlap: {overlap})'}")
    
    if latency_ok and day1_unchanged and day3_unchanged and day2_changed and no_overlap:
        print("\n✅ ALL TESTS PASSED")
    else:
        print("\n❌ SOME TESTS FAILED")

if __name__ == "__main__":
    asyncio.run(test_regeneration())
