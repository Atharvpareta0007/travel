"""Quick smoke test for the production pipeline."""
import sys
import os

# Ensure project root is on path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, project_root)
os.chdir(project_root)

from services.providers.db_provider import DBProvider
from services.scheduler import generate_schedule
from services.llm_service import LLMFormattingService

db = DBProvider()

# 1. Get data
pois = db.get_pois("Indore", min_confidence=50, limit=36)
restaurants = db.get_restaurants("Indore", min_confidence=0, limit=12)
print(f"POIs: {len(pois)}, Restaurants: {len(restaurants)}")

# 2. Schedule
schedule = generate_schedule(
    city="Indore",
    pois=pois,
    restaurants=restaurants,
    num_days=3,
    interests=["heritage", "food"],
)

if "error" in schedule:
    print(f"ERROR: {schedule}")
    sys.exit(1)

print(f"\nSchedule: {len(schedule['days'])} days")
for day in schedule["days"]:
    acts = day["activities"]
    print(f"  Day {day['day']}: {len(acts)} activities")
    for a in acts:
        print(f"    {a['time']}-{a['end_time']} | {a['place_name'][:40]:40s} | {a['category']}")

# 3. Format
formatter = LLMFormattingService()
result = formatter.format_itinerary(schedule, traveler_type="couple", interests=["heritage", "food"])

print(f"\n--- Formatted Output ---")
print(f"Title: {result['title']}")
print(f"Version: {result['version']}")
print(f"Days: {len(result['days'])}")
for d in result["days"]:
    print(f"\n  {d['title']}: {len(d['activities'])} activities")
    for a in d["activities"]:
        has_cost = "cost" in a
        print(f"    {a['time']:10s} | {a['name'][:40]:40s} | cost_present={'YES' if has_cost else 'NO'}")

all_no_cost = all("cost" not in a for d in result["days"] for a in d["activities"])
all_days_have_acts = all(len(d["activities"]) > 0 for d in result["days"])

print(f"\n{'=' * 50}")
print(f"No cost fields:     {'PASS' if all_no_cost else 'FAIL'}")
print(f"All days have acts: {'PASS' if all_days_have_acts else 'FAIL'}")
print(f"3 days generated:   {'PASS' if len(result['days']) == 3 else 'FAIL'}")
print(f"{'=' * 50}")
