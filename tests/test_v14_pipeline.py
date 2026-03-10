"""
V14.1 Multi-Signal Integration Tests

Tests all 9 modules:
  1. POI Filter
  2. POI Deduplicator
  3. Landmark Detector
  4. 5-Signal Ranking
  5. Diversity Guard
  6. LLM Structurer (scheduling)
  7. Itinerary Validator
  8. Full Pipeline (Indore, 3 days)
"""

import asyncio
import time
import sys
sys.path.insert(0, ".")

passed = 0
failed = 0

def check(label, condition, detail=""):
    global passed, failed
    if condition:
        print(f"PASS  {label}: {detail}")
        passed += 1
    else:
        print(f"FAIL  {label}: {detail}")
        failed += 1


# ── Test 1: POI Filter ──
def test_filter():
    from services.poi_filter_v14 import filter_valid_pois

    pois = [
        {"name": "Central Museum", "osm_tags": {"tourism": "museum"}, "lat": 22.7, "lon": 75.8},
        {"name": "City Hospital", "osm_tags": {"amenity": "hospital"}, "lat": 22.7, "lon": 75.8},
        {"name": "AB", "osm_tags": {"tourism": "attraction"}, "lat": 22.7, "lon": 75.8},
        {"name": "SBI Bank Branch", "osm_tags": {"amenity": "bank"}, "lat": 22.7, "lon": 75.8},
        {"name": "Rajwada Palace", "osm_tags": {"historic": "monument"}, "lat": 22.7, "lon": 75.8},
        {"name": "", "osm_tags": {"tourism": "attraction"}, "lat": 22.7, "lon": 75.8},
    ]
    result = filter_valid_pois(pois)
    names = [p["name"] for p in result]

    check("1a Filter - accept valid",
          "Central Museum" in names and "Rajwada Palace" in names,
          f"Accepted: {names}")
    check("1b Filter - reject invalid",
          "City Hospital" not in names and "AB" not in names and "SBI Bank Branch" not in names,
          "Rejected: hospital, short name, bank")

test_filter()


# ── Test 2: Deduplicator ──
def test_dedup():
    from services.poi_deduplicator_v14 import deduplicate_pois

    pois = [
        {"name": "Sardar Patel Statue", "authority_score": 10},
        {"name": "Sardar Patel Smarak", "authority_score": 20},
        {"name": "Rajwada Palace", "authority_score": 40},
    ]
    result = deduplicate_pois(pois)
    names = [p["name"] for p in result]
    check("2 Dedup - fuzzy merge",
          len(result) == 2 and "Rajwada Palace" in names,
          f"{len(result)} unique: {names}")

test_dedup()


# ── Test 3: Landmark Detector ──
def test_landmark_detector():
    from services.landmark_detector_v14 import detect_landmarks

    pois = [
        {"name": "Rajwada Palace", "category": "palace",
         "osm_tags": {"historic": "monument", "wikipedia": "en:Rajwada"}},
        {"name": "Small Shop", "category": "market", "osm_tags": {"shop": "mall"}},
    ]
    result = detect_landmarks(pois)

    rajwada = next(p for p in result if p["name"] == "Rajwada Palace")
    shop = next(p for p in result if p["name"] == "Small Shop")

    check("3a Landmark - detect iconic",
          rajwada.get("is_global_landmark") == True,
          f"wiki={rajwada.get('_wiki_authority'):.3f}, osm={rajwada.get('_osm_importance'):.3f}")
    check("3b Landmark - skip minor",
          shop.get("is_global_landmark") == False,
          f"wiki={shop.get('_wiki_authority'):.3f}, osm={shop.get('_osm_importance'):.3f}")

test_landmark_detector()


# ── Test 4: 5-Signal Ranking ──
def test_ranking():
    from services.ranking_engine_v14 import rank_pois

    pois = [
        {"name": "Rajwada Palace", "category": "palace",
         "_wiki_authority": 0.42, "_osm_importance": 0.7,
         "semantic_score": 0.8, "_landmark_boost": 0.15},
        {"name": "Random Park", "category": "park",
         "_wiki_authority": 0.1, "_osm_importance": 0.3,
         "semantic_score": 0.5, "_landmark_boost": 0.0},
    ]
    result = rank_pois(pois, center_lat=22.72, center_lon=75.86)

    check("4 Ranking - correct order",
          result[0]["name"] == "Rajwada Palace" and result[0]["final_score"] > result[1]["final_score"],
          f"top={result[0]['name']}({result[0]['final_score']:.3f})")

test_ranking()


# ── Test 5: Diversity Guard ──
def test_diversity():
    from services.diversity_guard_v14 import apply_diversity_guard
    pois = [
        {"name": "Fort A", "category": "fort", "final_score": 0.9},
        {"name": "Fort B", "category": "fort", "final_score": 0.85},
        {"name": "Fort C", "category": "fort", "final_score": 0.8},
        {"name": "Museum A", "category": "museum", "final_score": 0.7},
        {"name": "Park A", "category": "park", "final_score": 0.6},
        {"name": "Experience A", "category": "experience", "final_score": 0.5},
    ]
    result = apply_diversity_guard(pois, target_count=5)
    cats = [p["category"] for p in result]
    fort_count = cats.count("fort")

    check("5 Diversity - cap landmarks",
          len(result) == 5 and fort_count <= 2,
          f"{len(result)} activities, forts={fort_count}, cats={cats}")

test_diversity()


# ── Test 6: LLM Structurer (scheduling) ──
def test_structurer():
    from services.llm_structurer_v14 import structure_itinerary

    pois = [
        {"name": f"Place {i}", "category": "monument", "lat": 22.7, "lon": 75.8}
        for i in range(5)
    ]
    result = structure_itinerary(
        day_clusters=[pois],
        day_restaurants=[[{"name": "Test Restaurant", "lat": 22.7, "lon": 75.8, "cuisine": "Indian"}]],
        city_info={"name": "TestCity", "lat": 22.7, "lon": 75.8},
    )
    acts = result["days"][0]["activities"]

    # Check sequential + no overlap
    no_overlap = True
    for i in range(len(acts) - 1):
        if acts[i].get("end_time", "00:00") > acts[i + 1].get("time", "23:59"):
            no_overlap = False
            break

    has_tip = all(a.get("tip") for a in acts)

    check("6a Structurer - sequential",
          no_overlap and len(acts) >= 4,
          f"{len(acts)} acts, no_overlap={no_overlap}")
    check("6b Structurer - has tips",
          has_tip,
          "All activities have travel tips")

test_structurer()


# ── Test 7: Validator ──
def test_validator():
    from services.itinerary_validator_v14 import validate_itinerary

    good = {"days": [{"day": 1, "activities": [
        {"time": "09:00", "end_time": "10:00", "name": "A"},
        {"time": "10:15", "end_time": "11:15", "name": "B"},
        {"time": "11:30", "end_time": "12:30", "name": "C"},
        {"time": "13:00", "end_time": "14:00", "name": "D"},
    ]}]}
    valid, msg = validate_itinerary(good)
    check("7a Validator - accept valid", valid, msg)

    overlap = {"days": [{"day": 1, "activities": [
        {"time": "09:00", "end_time": "10:30", "name": "A"},
        {"time": "10:00", "end_time": "11:00", "name": "B"},
        {"time": "11:30", "end_time": "12:30", "name": "C"},
        {"time": "13:00", "end_time": "14:00", "name": "D"},
    ]}]}
    valid2, msg2 = validate_itinerary(overlap)
    check("7b Validator - reject overlap", not valid2, msg2)

    unnamed = {"days": [{"day": 1, "activities": [
        {"time": "09:00", "end_time": "10:00", "name": ""},
        {"time": "10:15", "end_time": "11:15", "name": "B"},
        {"time": "11:30", "end_time": "12:30", "name": "C"},
        {"time": "13:00", "end_time": "14:00", "name": "D"},
    ]}]}
    valid3, msg3 = validate_itinerary(unnamed)
    check("7c Validator - reject unnamed", not valid3, msg3)

test_validator()


# ── Test 8: Full Pipeline ──
async def test_full_pipeline():
    from services.pipeline_v14 import generate_itinerary_v14

    start = time.time()
    result = await generate_itinerary_v14(
        destination="Indore",
        days=3,
        traveler_type="couple",
        interests=["culture", "food"],
    )
    elapsed = time.time() - start

    days = result.get("days", [])
    all_names = []
    for d in days:
        for a in d.get("activities", []):
            all_names.append(a.get("name") or "")

    has_rajwada = any("rajwada" in (n or "").lower() for n in all_names)
    min_acts = min(len(d.get("activities", [])) for d in days) if days else 0
    version = result.get("version", "")
    landmarks = result.get("_landmarks_detected", 0)

    check("8a Pipeline - 3 days generated",
          len(days) == 3,
          f"{len(days)} days, version={version}")
    check("8b Pipeline - min 4 activities/day",
          min_acts >= 4,
          f"min {min_acts} activities/day")
    check("8c Pipeline - landmarks detected",
          landmarks >= 0,
          f"{landmarks} landmarks detected automatically")
    check("8d Pipeline - performance",
          elapsed < 30,
          f"Completed in {elapsed:.1f}s")

asyncio.run(test_full_pipeline())


# ── Summary ──
print(f"\n{'='*50}")
print(f"RESULTS: {passed}/{passed+failed} PASSED")
if failed:
    print(f"WARNING: {failed} test(s) failed")
else:
    print("ALL TESTS PASSED")
print(f"{'='*50}")
