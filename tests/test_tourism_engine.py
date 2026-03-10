"""Integration test for the tourism intelligence engine."""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.discovery_engine import (
    _is_blocked_name, _is_valid_category,
    compute_authority_scores, get_all_restaurants,
)
from services.scheduler import (
    generate_schedule, validate_itinerary, _is_blocked,
    select_anchors, cluster_attractions, sort_by_proximity,
)
from services.llm_service import LLMFormattingService

print("=" * 60)
print("TEST 1: Blocklist validation")
print("=" * 60)

# Must REJECT these
assert _is_blocked_name("Punjab National Bank - ATM"), "Should block bank ATM"
assert _is_blocked_name("SBI Main Branch"), "Should block SBI"
assert _is_blocked_name("Rajesh Exports Pvt Ltd"), "Should block company"
assert _is_blocked_name("City Hospital"), "Should block hospital"
assert _is_blocked_name("DAV School"), "Should block school"
print("  ✅ All blocked names correctly rejected")

# Must ACCEPT these
assert not _is_blocked_name("Taj Mahal"), "Should accept Taj Mahal"
assert not _is_blocked_name("Red Fort"), "Should accept Red Fort"
assert not _is_blocked_name("India Gate"), "Should accept India Gate"
assert not _is_blocked_name("Rajarani Temple"), "Should accept temple"
print("  ✅ All valid names correctly accepted")

print()
print("=" * 60)
print("TEST 2: Category validation")
print("=" * 60)

assert _is_valid_category("monument"), "monument should be valid"
assert _is_valid_category("fort"), "fort should be valid"
assert _is_valid_category("museum"), "museum should be valid"
assert _is_valid_category("park"), "park should be valid"
assert _is_valid_category("market"), "market should be valid"
assert not _is_valid_category("bank"), "bank should be rejected"
assert not _is_valid_category("office"), "office should be rejected"
assert not _is_valid_category("school"), "school should be rejected"
print("  ✅ Category whitelist/blocklist working")

print()
print("=" * 60)
print("TEST 3: Authority scoring")
print("=" * 60)

test_attractions = [
    {"name": "Red Fort", "lat": 28.65, "lon": 77.24, "category": "fort", "serp_frequency": 5},
    {"name": "India Gate", "lat": 28.61, "lon": 77.23, "category": "monument", "serp_frequency": 4},
    {"name": "Qutub Minar", "lat": 28.52, "lon": 77.18, "category": "monument", "serp_frequency": 3},
    {"name": "Lotus Temple", "lat": 28.55, "lon": 77.26, "category": "temple", "serp_frequency": 3},
    {"name": "Chandni Chowk", "lat": 28.65, "lon": 77.23, "category": "market", "serp_frequency": 2},
    {"name": "Lodi Garden", "lat": 28.59, "lon": 77.22, "category": "garden", "serp_frequency": 2},
    {"name": "Humayun Tomb", "lat": 28.59, "lon": 77.25, "category": "monument", "serp_frequency": 4},
    {"name": "Jama Masjid", "lat": 28.65, "lon": 77.23, "category": "mosque", "serp_frequency": 3},
]

scored = compute_authority_scores(test_attractions, ["heritage", "culture"])
print(f"  Top 3 by authority score:")
for a in scored[:3]:
    print(f"    {a['name']:25s} score={a['authority_score']:6.1f}  cat={a['category']}")
assert scored[0]["authority_score"] > 0, "Top attraction should have score > 0"
print("  ✅ Authority scoring working")

print()
print("=" * 60)
print("TEST 4: Scheduler with anchors")
print("=" * 60)

restaurants = [
    {"id": 1, "name": "Karim's", "lat": 28.65, "lon": 77.23, "cuisine": "Mughlai"},
    {"id": 2, "name": "Moti Mahal", "lat": 28.64, "lon": 77.24, "cuisine": "Tandoori"},
    {"id": 3, "name": "Bukhara", "lat": 28.60, "lon": 77.20, "cuisine": "Indian"},
    {"id": 4, "name": "Paranthe Wali Gali", "lat": 28.66, "lon": 77.23, "cuisine": "Street"},
    {"id": 5, "name": "Saravana", "lat": 28.63, "lon": 77.22, "cuisine": "South Indian"},
    {"id": 6, "name": "Al Jawahar", "lat": 28.65, "lon": 77.24, "cuisine": "Mughlai"},
]

schedule = generate_schedule(
    city="Delhi",
    attractions=scored,
    restaurants=restaurants,
    num_days=3,
    interests=["heritage", "culture"],
)

if "error" in schedule:
    print(f"  ❌ Schedule error: {schedule}")
else:
    print(f"  Generated {len(schedule['days'])} days:")
    for day in schedule["days"]:
        acts = day["activities"]
        act_names = [a["place_name"] for a in acts]
        blocked = [n for n in act_names if _is_blocked_name(n)]
        print(f"    Day {day['day']}: {len(acts)} activities")
        for a in acts:
            score_str = f"  auth={a.get('authority_score', '-'):>5}" if not a.get("is_meal") else ""
            print(f"      {a['time']}-{a['end_time']} | {a['place_name']:25s} | {a['category']}{score_str}")
        if blocked:
            print(f"      ❌ BLOCKED NAMES FOUND: {blocked}")

    # Validate
    valid, errors = validate_itinerary(schedule)
    if valid:
        print("  ✅ Validation PASSED — no blocked POIs, no duplicates")
    else:
        print(f"  ⚠️ Validation issues: {errors}")

print()
print("=" * 60)
print("TEST 5: LLM Formatter output")
print("=" * 60)

if "error" not in schedule:
    formatter = LLMFormattingService()
    result = formatter.format_itinerary(schedule, traveler_type="couple", interests=["heritage"])
    print(f"  Title: {result['title']}")
    print(f"  Days: {len(result['days'])}")
    for d in result["days"]:
        has_cost = any("cost" in a for a in d["activities"])
        print(f"    {d['title']}: {len(d['activities'])} acts | cost_field={'YES ❌' if has_cost else 'NO ✅'}")

    no_cost = all("cost" not in a for d in result["days"] for a in d["activities"])
    print(f"\n  No cost fields: {'✅ PASS' if no_cost else '❌ FAIL'}")

print()
print("=" * 60)
print("ALL TESTS COMPLETE")
print("=" * 60)
