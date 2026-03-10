"""
V14 Pipeline Orchestrator — 12-stage async itinerary generation.

Pipeline stages:
  1.  City Resolver         -> CITY_RESOLVED
  2.  OSM POI Fetch         -> OSM_FETCH_COMPLETE (parallel with restaurants)
  3.  POI Cleaning          -> POI_FILTERED
  4.  POI Deduplication     -> POI_DEDUPED
  5.  Landmark Detection    -> LANDMARKS_DETECTED
  6.  Semantic Retrieval    -> VECTOR_SEARCH_COMPLETE
  7.  Multi-Signal Ranking  -> RANKING_COMPLETE
  8.  Diversity Guard       -> DIVERSITY_APPLIED
  9.  Route Optimization    -> ROUTE_OPTIMIZED
  10. Restaurant Selection  -> RESTAURANTS_ASSIGNED
  11. Experience Injection  -> EXPERIENCES_INJECTED
  12. LLM Structuring       -> ITINERARY_GENERATED
      Validation            -> VALIDATED

Performance: asyncio.gather for parallel I/O.
Target: <2s avg, <3s P95.
"""

import time
import asyncio
import logging
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Any

# Windows Unicode Stability
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, Exception):
        pass

logger = logging.getLogger(__name__)

def load_pois_from_cache(city: str) -> List[Dict]:
    """Load mock/cached POIs from data/poi_cache/ directory."""
    try:
        # Resolve to absolute path relative to project root
        base_path = Path(__file__).resolve().parent.parent
        safe_name = city.lower().split(",")[0].strip().replace(" ", "_")
        cache_file = base_path / "data" / "poi_cache" / f"{safe_name}.json"
        
        if cache_file.exists():
            with open(cache_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Handle both list and dict structures
                if isinstance(data, list):
                    return data
                return data.get("pois", [])
        else:
            logger.warning(f"Cache file not found at {cache_file}")
    except Exception as e:
        logger.warning(f"Failed to load POI cache for {city}: {e}")
    return []


async def generate_itinerary_v14(
    destination: str,
    days: int = 3,
    traveler_type: str = "solo",
    interests: List[str] = None,
) -> Dict[str, Any]:
    """
    Full V14 async itinerary generation — 12-stage pipeline.

    Scales to 12,000+ cities without manual landmark lists.
    """
    from services.city_resolver_v14 import resolve_city, CityNotFoundError
    from services.osm_fetcher_v14 import fetch_pois, fetch_restaurants_osm
    from services.poi_filter_v14 import filter_valid_pois
    from services.poi_deduplicator_v14 import deduplicate_pois
    from services.landmark_detector_v14 import detect_landmarks
    from services.vector_search_v14 import (
    build_vector_index,
    search_pois,
    load_index_from_disk,
    get_query_embedding,
    _indexed_pois,
)
    from services.ranking_engine_v14 import rank_pois
    from services.diversity_guard_v14 import apply_diversity_to_days
    from services.route_optimizer_v14 import optimize_route
    from services.restaurant_engine_v14 import select_restaurants, assign_restaurants_to_days
    from services.experience_injector_v14 import inject_experiences
    from services.llm_structurer_v14 import structure_itinerary
    from services.itinerary_validator_v14 import validate_itinerary
    from services.discovery_engine import get_all_restaurants
    from services.osm_cache_v2 import save_pois_to_cache

    interests = interests or ["heritage", "nature"]
    pipeline_start = time.time()
    debug_log = []

    def _log(stage: str, msg: str):
        elapsed = round((time.time() - pipeline_start) * 1000)
        entry = f"[{elapsed}ms] {stage}: {msg}"
        debug_log.append(entry)
        try:
            logger.info(entry)
            print(f">> {entry}")
        except:
            # Silent fail for console encoding issues on Windows
            pass

    # ─── STAGE 1: City Resolution ───
    _log("CITY_RESOLVER", f"Resolving '{destination}'...")
    try:
        city_info = await resolve_city(destination)
    except CityNotFoundError as e:
        _log("CITY_RESOLVER", f"FAILED: {e}")
        return {
            "error": "CITY_NOT_FOUND",
            "message": f"Could not find city: {destination}",
            "destination": destination,
        }
    _log("CITY_RESOLVED", f"{city_info['name']} ({city_info['lat']}, {city_info['lon']})")

    # ─── STAGE 2: Parallel Data Acquisition (OSM + Restaurants + Vector Prep) ───
    _log("PARALLEL_FETCH", "Starting parallel acquisition (OSM + Restaurants + Query Embedding)...")
    
    # 2a. Check for offline .pkl index (Fast Path)
    is_precomputed = load_index_from_disk(city_info["name"])
    
    # 2b. Start query embedding task in parallel with OSM if not precomputed
    query_task = asyncio.to_thread(get_query_embedding, f"{traveler_type} {' '.join(interests)}")
    
    if is_precomputed:
        deduped_pois = _indexed_pois
        _log("PRECOMPUTE_LOAD", f"Loaded {len(deduped_pois)} POIs instantly from disk!")
        osm_restaurants = [p for p in deduped_pois if p.get("category") == "restaurant"]
        attractions_only = [p for p in deduped_pois if p.get("category") != "restaurant"]
    else:
        # 2c. Check for JSON POI cache (Demo/Production Cache)
        _log("CACHE_CHECK", "Checking local POI cache...")
        raw_pois = load_pois_from_cache(city_info["name"])
        
        if raw_pois:
            _log("CACHE_HIT", f"Loaded {len(raw_pois)} POIs from local cache")
            dedicated_restaurants = []
        else:
            _log("CACHE_MISS", "Starting live OSM fetch...")
            # Start fetch tasks
            pois_task = fetch_pois(city_info["lat"], city_info["lon"], radius_km=10)
            restaurants_task = fetch_restaurants_osm(city_info["lat"], city_info["lon"], radius_km=5)
            
            # Parallel Execution
            raw_pois, dedicated_restaurants = await asyncio.gather(pois_task, restaurants_task)
            _log("OSM_FETCH_COMPLETE", f"{len(raw_pois or [])} POIs + {len(dedicated_restaurants or [])} restaurants")
    
        if not raw_pois:
            _log("OSM_FETCH", "Retrying with 20km radius...")
            raw_pois = await fetch_pois(city_info["lat"], city_info["lon"], radius_km=20)
            dedicated_restaurants = []
    
        if not raw_pois:
            await query_task
            return _create_fallback_itinerary(destination, days, city_info, traveler_type, interests)
    
        # ─── STAGE 3-5: POI Processing ───
        filtered_pois = filter_valid_pois(raw_pois)
        deduped_pois = deduplicate_pois(filtered_pois)
        
        extracted_restaurants = [p for p in deduped_pois if p.get("category") == "restaurant"]
        attractions_only = [p for p in deduped_pois if p.get("category") != "restaurant"]
        
        # Merge pools and deduplicate
        all_restaurants = dedicated_restaurants + extracted_restaurants
        seen_rest = set()
        osm_restaurants = []
        for r in all_restaurants:
            r_name = (r.get("name") or "").lower().strip()
            if r_name and r_name not in seen_rest:
                osm_restaurants.append(r)
                seen_rest.add(r_name)
        
        # Save cache
        save_pois_to_cache(city_info["name"], attractions_only)
        
        # ─── STAGE 6: Indexing ───
        _log("VECTOR_BUILD", f"Indexing {len(attractions_only)} POIs...")
        build_vector_index(attractions_only)

    all_poi_names = {p['name'].lower() for p in deduped_pois}

    # Await query embedding (final parallel component of Stage 2/6)
    query_vec = await query_task
    
    # ─── STAGE 7: Semantic & Authority Ranking ───
    _log("RANKING", "Performing 4-signal authority ranking...")
    searched_pois = search_pois(f"{traveler_type} {' '.join(interests)}", top_k=max(30, days * 10))
    
    candidate_pool = searched_pois if searched_pois else attractions_only
    ranked_pois, top_landmarks = rank_pois(
        candidate_pool,
        center_lat=city_info["lat"],
        center_lon=city_info["lon"]
    )
    
    _log("RANKING_COMPLETE", f"Ranked {len(ranked_pois)} POIs. Landmarks: {[p['name'] for p in top_landmarks[:2]]}")

    # ─── STAGE 8-9: Route Optimization with Landmark Guarantee ───
    _log("ROUTE_OPTIMIZER", f"Clustering with Top 2 Landmark Guarantee...")
    
    # Guarantee top 2 global markers are at the very start to force inclusion
    top2_names = {p['name'] for p in top_landmarks[:2]}
    guaranteed_pool = top_landmarks[:2] + [p for p in ranked_pois if p['name'] not in top2_names]
    
    day_clusters = optimize_route(guaranteed_pool, num_days=days, activities_per_day=5)
    _log("ROUTE_OPTIMIZED", f"Days: {[len(c) for c in day_clusters]}")

    # ─── STAGE 8: Diversity Guard ───
    _log("DIVERSITY_GUARD", "Applying category diversity caps...")
    day_clusters = apply_diversity_to_days(day_clusters, target_per_day=5)
    _log("DIVERSITY_APPLIED", f"After diversity: {[len(c) for c in day_clusters]}")

    # ─── STAGE 10: Restaurant Intelligence Layer ───
    _log("RESTAURANT_ENGINE", f"Selecting high-quality restaurants for {city_info['name']}...")
    
    # 1. First Pass: Intelligence-based ranking
    # Merged pool from dedicated fetch and POI extraction
    intelligent_restaurants = select_restaurants(
        osm_restaurants,
        country=city_info.get("country"),
        num_needed=max(20, days * 4), # Over-select for geographical proximity check
        exclude_names=all_poi_names,
        interests=interests
    )
    
    # 2. Fallback check: If intelligence scores are low, find markets or cafes from the main POI pool
    if not intelligent_restaurants or (len(intelligent_restaurants) < days * 2 and any(p.get("category") == "market" for p in deduped_pois)):
        _log("RESTAURANT_FALLBACK", "Low high-quality results, injecting marketplaces/food-streets")
        markets = [p for p in deduped_pois if p.get("category") == "market"]
        for m in markets:
            if m.get("name").lower() not in all_poi_names:
                intelligent_restaurants.append(m)
    
    # 3. Geographical Assignment (1 Lunch, 1 Dinner per day)
    day_restaurants = assign_restaurants_to_days(
        intelligent_restaurants,
        day_clusters
    )
    
    total_sel = sum(len(d) for d in day_restaurants)
    _log("RESTAURANT_COMPLETE", f"{total_sel} high-intel restaurants assigned to {days} days")

    # ─── STAGE 11: Experience Injection ───
    _log("EXPERIENCE_INJECTOR", "Filling gaps...")
    day_clusters = inject_experiences(day_clusters, interests=interests, min_activities=4)
    _log("EXPERIENCES_INJECTED", f"After injection: {[len(c) for c in day_clusters]}")

    # ─── STAGE 12: LLM Structuring ───
    _log("LLM_STRUCTURER", "Structuring itinerary...")
    itinerary = structure_itinerary(
        day_clusters=day_clusters,
        day_restaurants=day_restaurants,
        city_info=city_info,
        traveler_type=traveler_type,
        interests=interests,
    )

    # ─── Validation ───
    is_valid, validation_msg = validate_itinerary(itinerary)
    _log("VALIDATION", f"{'PASS' if is_valid else 'FAIL'}: {validation_msg}")

    if not is_valid:
        _log("VALIDATION", "Regenerating with relaxed params...")
        day_clusters = optimize_route(ranked_pois, num_days=days, activities_per_day=6)
        day_clusters = inject_experiences(day_clusters, interests=interests, min_activities=5)
        day_restaurants = assign_restaurants_to_days(intelligent_restaurants, day_clusters)
        itinerary = structure_itinerary(
            day_clusters=day_clusters,
            day_restaurants=day_restaurants,
            city_info=city_info,
            traveler_type=traveler_type,
            interests=interests,
        )
        is_valid_2, msg_2 = validate_itinerary(itinerary)
        _log("VALIDATION_RETRY", f"{'PASS' if is_valid_2 else 'FAIL'}: {msg_2}")

    # ─── Metadata ───
    backend_ms = round((time.time() - pipeline_start) * 1000)
    itinerary["_backend_ms"] = backend_ms
    itinerary["_attractions_discovered"] = len(raw_pois)
    itinerary["_pois_filtered"] = len(filtered_pois)
    itinerary["_pois_deduped"] = len(deduped_pois)
    landmark_count = len(top_landmarks)
    itinerary["_landmarks_detected"] = landmark_count
    itinerary["_pois_ranked"] = len(ranked_pois)
    itinerary["_restaurants_found"] = len(osm_restaurants)
    itinerary["version"] = "v14.1-multi-signal"
    itinerary["_pipeline_log"] = debug_log

    _log("ITINERARY_GENERATED", f"Complete in {backend_ms}ms")

    # ─── Cache valid itineraries ───
    itinerary_days = itinerary.get("days", [])
    cache_valid = (
        len(itinerary_days) > 0
        and all(len(d.get("activities", [])) > 0 for d in itinerary_days)
    )

    if cache_valid:
        try:
            from services.itinerary_store import ItineraryStore
            store = ItineraryStore()
            itin_id = store.save_itinerary(
                city_info["name"],
                {"days": day_clusters, "restaurants": day_restaurants},
                itinerary,
            )
            itinerary["itinerary_id"] = itin_id
            _log("CACHE", f"Stored as itinerary #{itin_id}")
        except Exception as e:
            logger.warning(f"[CACHE] Failed to store: {e}")
            itinerary["itinerary_id"] = None
    else:
        itinerary["itinerary_id"] = None

    return itinerary


def _create_fallback_itinerary(
    destination: str,
    days: int,
    city_info: Dict,
    traveler_type: str,
    interests: List[str],
) -> Dict[str, Any]:
    """Fallback itinerary when no POIs found."""
    from services.experience_injector_v14 import inject_experiences
    from services.llm_structurer_v14 import structure_itinerary

    empty_clusters = [[] for _ in range(days)]
    filled = inject_experiences(empty_clusters, interests=interests, min_activities=5)

    itinerary = structure_itinerary(
        day_clusters=filled,
        day_restaurants=[[] for _ in range(days)],
        city_info=city_info,
        traveler_type=traveler_type,
        interests=interests,
    )

    itinerary["_note"] = "Fallback itinerary - no POIs found from OSM"
    itinerary["version"] = "v14.1-fallback"
    return itinerary
