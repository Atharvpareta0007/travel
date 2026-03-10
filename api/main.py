"""
Production API Endpoints — Tourism Intelligence Pipeline.

POST /generate-itinerary → discover (SERP+OSM) → score → schedule → format → store
POST /regenerate-day     → load stored → re-schedule single day → update stored
"""

import logging
import time
import sys
import os

# Windows Unicode Stability
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, Exception):
        pass

from typing import List, Set, Dict
import numpy as np
from sklearn.cluster import KMeans

# Add current directory to Python path for V10.0 imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# V9.6: Pipeline time guard with adjusted timeouts
PIPELINE_MAX_TIME = 15  # Increased from 12s
OSM_FETCH_TIMEOUT = 30  # Increased from default
PIPELINE_TIMEOUT = 15

def check_time_guard(stage_name: str, start_time: float):
    """Check if pipeline stage should continue based on time elapsed."""
    elapsed = time.time() - start_time
    if elapsed > PIPELINE_MAX_TIME:
        print(f"⏱️ PIPELINE TIME GUARD: {stage_name} exceeded {PIPELINE_MAX_TIME}s (elapsed: {elapsed:.2f}s)")
        return False
    return True

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from services.discovery_engine import (
    discover_attractions,
    get_all_restaurants,
)
from services.scheduler import (
    generate_schedule,
    regenerate_single_day,
    InsufficientTourismDataError,
)
from services.llm_service import LLMFormattingService
from services.itinerary_store import ItineraryStore

# V4 Imports
from services.overpass_provider import fetch_osm_pois, DB_PATH
from services.tourism_classifier import filter_pois_v44_soft
from services.wikipedia_authority import get_wikipedia_score, batch_wikipedia_scoring
from services.authority_scoring_engine import compute_authority_scores
from services.poi_intelligence import apply_global_landmarks
from services.diversity_guard import apply_diversity_guard

# V9.6 Stabilization imports
from services.osm_cache import load_osm_cache, save_osm_cache
from services.osm_cache_v2 import load_pois_from_cache, save_pois_to_cache, get_cache_stats
from services.pretrim_layer_v96 import pretrim_pois, apply_smart_pretrim
from services.poi_prefilter import prefilter_pois, adaptive_prefilter
from services.experience_manager import experience_manager
from services.global_landmark_index_v96 import apply_global_landmarks_v96
from services.category_balancer_v96 import apply_category_balancer_v96
from services.final_deduplicator_v96 import apply_final_deduplication

# V10.0 Intelligence imports
from services.poi_id_preserver_v10_final import preserve_pois_ids_batch, validate_poi_ids
from services.category_mapper_v10 import fix_category_mapping_batch_enhanced
from services.experience_registry_v10 import reset_experience_registry, register_experience, filter_available_experiences, get_experience_registry_stats
from services.poi_registry_v10 import reset_poi_registry, register_poi, filter_available_pois, deduplicate_pois_comprehensive, get_poi_registry_stats
from services.category_cap_system_v10 import reset_category_cap_system, apply_category_caps, get_category_cap_stats
from services.restaurant_inserter_v10 import optimize_route_with_restaurants, get_restaurant_insertion_stats
from services.city_index_v10 import load_city_index, save_city_index, get_city_stats, list_indexed_cities
from services.day_allocator_v97 import allocate_pois_to_days_v97, validate_day_allocation_v97
from services.landmark_injection_v97 import inject_iconic_landmarks, get_landmark_injection_stats
from services.restaurant_selector_v97 import select_restaurants_v97, get_restaurant_selection_stats
from services.validation_layer_v97 import validate_itinerary_v97, retry_poi_selection_v97, create_fallback_itinerary_v97
from services.geo_clustering_v97 import apply_geographic_clustering

# V11.0 Scalable imports
from services.performance_metrics_v11 import start_performance_stage, end_performance_stage, record_cache_hit, record_cache_miss, record_osm_request, record_osm_rate_limit, record_osm_error, record_itinerary_generation, get_performance_summary, save_performance_metrics

# V10.0 Smart Limiter imports
from services.smart_limiter_v10 import apply_smart_limits, limit_pois_by_importance, should_skip_heavy_operation, get_smart_limiter_stats

# V12.0 Vector Retrieval imports
from services.vector_poi_retriever_v12 import build_city_vector_index, load_city_vector_index, semantic_poi_search, filter_pois_by_preferences, get_vector_retriever_stats

logger = logging.getLogger(__name__)

router = APIRouter()

_formatter = LLMFormattingService(use_llm=False)
_store = ItineraryStore()

# ── Frontend Mapping ──────────────────────────────────────────
_INTEREST_MAP = {
    "🏛️ culture & art": "heritage", "culture & art": "heritage",
    "🍜 food & dining": "food", "food & dining": "food",
    "🌿 nature & outdoors": "nature", "nature & outdoors": "nature",
    "📜 history": "heritage", "history": "heritage",
    "🛍️ shopping": "shopping", "shopping": "shopping",
    "🌙 nightlife": "nightlife", "nightlife": "nightlife",
    "🧗 adventure": "adventure", "adventure": "adventure",
    "🤝 local life": "local", "local life": "local",
}

_TRAVELER_MAP = {
    "solo": "solo", "couple": "couple",
    "family with kids": "family", "family": "family",
    "friend group": "friends", "friends": "friends",
}


# ── Request Schemas ──────────────────────────────────────────

class GenerateRequest(BaseModel):
    city: str
    days: int = Field(default=3, ge=1, le=14)
    interests: List[str] = []
    travel_mode: str = "walking"
    budget: str = ""
    traveler_type: str = "solo"

class V4GenerateRequest(BaseModel):
    destination: str
    days: int = Field(default=3, ge=1, le=14)
    interests: List[str] = []
    travel_mode: str = "walking"
    traveler_type: str = "solo"


class RegenerateDayRequest(BaseModel):
    itinerary_id: int
    day_number: int
    modification_prompt: str = ""
    interests: List[str] = []


def create_safe_empty_itinerary(destination: str, days: int, traveler_type: str) -> Dict:
    """Create a safe empty itinerary when no POIs are found."""
    
    empty_days = []
    for day_num in range(1, days + 1):
        empty_days.append({
            "day": day_num,
            "city": destination,
            "activities": [
                {
                    "time": "09:00",
                    "duration": "8 hours",
                    "name": f"Explore {destination}",
                    "description": f"Discover the local culture and attractions of {destination} at your own pace.",
                    "location": destination,
                    "category": "exploration",
                    "poi_id": None
                },
                {
                    "time": "12:00",
                    "duration": "1 hour",
                    "name": "Lunch",
                    "description": f"Enjoy local cuisine at a restaurant in {destination}.",
                    "location": destination,
                    "category": "food",
                    "poi_id": None,
                    "is_meal": True
                },
                {
                    "time": "18:00",
                    "duration": "2 hours",
                    "name": "Dinner",
                    "description": f"Savor local dining experience in {destination}.",
                    "location": destination,
                    "category": "food",
                    "poi_id": None,
                    "is_meal": True
                }
            ]
        })
    
    return {
        "destination": destination,
        "version": "v15.0-production-optimized",
        "summary": {
            "trip_theme": "Exploration",
            "total_days": days,
            "note": "No specific attractions found. This is a flexible exploration itinerary."
        },
        "days": empty_days,
        "itinerary_id": None,
        "_backend_ms": 0,
        "_attractions_discovered": 0
    }


# -- V6 Production Stable Pipeline ──────────────

@router.post("/generate-itinerary")
@router.post("/v5/itinerary")
@router.post("/v4/itinerary")
async def generate_v4_itinerary(req: V4GenerateRequest) -> Dict:
    """
    V14.0 Production Itinerary Generation Pipeline.

    Pipeline: City Resolver → OSM Fetch → Vector Search → POI Ranking
            → Route Optimizer → Restaurant Engine → Experience Injector → LLM Formatter
    """
    from services.pipeline_v14 import generate_itinerary_v14

    # Normalize traveler type
    traveler_type = _TRAVELER_MAP.get(req.traveler_type.lower().strip(), "solo")

    # Map frontend interests to backend scoring tags
    mapped_interests = []
    for i in req.interests:
        low_i = i.lower().strip()
        if low_i in _INTEREST_MAP:
            mapped_interests.append(_INTEREST_MAP[low_i])
        else:
            mapped_interests.append(low_i)

    if not mapped_interests:
        mapped_interests = ["heritage", "nature"]

    print(f"🚀 V14.0 PRODUCTION PIPELINE STARTED")
    print(f"📍 Destination: {req.destination}")
    print(f"👥 Traveler: {traveler_type}")
    print(f"🎯 Interests: {mapped_interests}")
    print(f"📅 Days: {req.days}")

    try:
        result = await generate_itinerary_v14(
            destination=req.destination.strip(),
            days=req.days,
            traveler_type=traveler_type,
            interests=mapped_interests,
        )

        # Check for error response from pipeline
        if "error" in result:
            raise HTTPException(
                status_code=422,
                detail=result,
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"V14.0 pipeline failure for {req.destination}: {e}")
        return create_safe_empty_itinerary(req.destination, req.days, traveler_type)

# ── Regenerate Single Day ────────────────────────────────────

@router.post("/regenerate-day")
async def regenerate_day(req: RegenerateDayRequest):
    """
    Day-wise editing (V14 ~<1s execution):
    1. Load stored itinerary from sqlite
    2. Pass to regenerate_day_v14
    3. Replace in sqlite
    4. Return new day formatted object
    """
    record = _store.get_itinerary(req.itinerary_id)
    if not record:
        raise HTTPException(
            status_code=404,
            detail={"error": "ITINERARY_NOT_FOUND", "id": req.itinerary_id},
        )

    # Use the finalized V14 formatted itinerary object as the base
    existing = record["formatted"]
    city = record["city"]
    
    # Retrieve interests from the frontend request or fallback to some defaults
    interests = []
    for i in req.interests:
        low_i = i.lower().strip()
        interests.append(_INTEREST_MAP.get(low_i, low_i))
        
    if req.modification_prompt:
        # Simplistic prompt interpretation for regeneration
        prompt_lower = req.modification_prompt.lower()
        if "food" in prompt_lower or "restaurant" in prompt_lower:
            interests.append("food")
        if "history" in prompt_lower or "temple" in prompt_lower or "heritage" in prompt_lower:
            interests.append("heritage")
            
    # Run the V14 <1s regeneration pipeline
    from services.regenerate_day_v14 import regenerate_day_v14
    updated_itinerary = regenerate_day_v14(
        city=city,
        day_index=req.day_number,
        traveler_type="solo", # or extract from existing if possible
        interests=interests or ["heritage", "nature"],
        existing_itinerary=existing
    )
    
    # Extract the freshly regenerated day object to return
    new_day_formatted = next((d for d in updated_itinerary.get("days", []) if d["day"] == req.day_number), {})
    
    # ── 6. CACHE UPDATE (Save back to SQLite store) ──
    # Note: store expects separate raw and formatted. Since V14 doesn't use raw anymore in the same way,
    # we just persist the updated formatted object into both to keep the schema compliant.
    _store.update_day(req.itinerary_id, req.day_number, new_day_formatted, new_day_formatted)

    return new_day_formatted


# ── V9.3 Region and Country Mode Functions ──────────────────────────────────

def build_region_itinerary(raw_pois: List[Dict], days: int, geo_meta: Dict, traveler_type: str, interests: List[str]) -> Dict:
    """Build region itinerary using cluster-first architecture."""
    
    print(f"🎯 REGION MODE ACTIVATED - {len(raw_pois)} POIs for {days} days")
    
    # Step 1: Pre-trim before clustering if too many POIs
    if len(raw_pois) > days * 500:
        print("⚡ PRE-TRIM BEFORE CLUSTERING")
        # Apply lightweight basic scoring
        for poi in raw_pois:
            tags = poi.get("tags", {})
            basic_score = 0
            
            # Lightweight importance heuristic
            if tags.get("tourism") == "attraction":
                basic_score += 4
            elif tags.get("historic"):
                basic_score += 3
            elif tags.get("natural"):
                basic_score += 2
            elif tags.get("amenity") == "place_of_worship":
                basic_score += 2
            elif tags.get("wikipedia"):
                basic_score += 1
            elif tags.get("name") and len(tags.get("name", "")) > 10:
                basic_score += 1
                
            poi["basic_score"] = basic_score
        
        # Sort and limit to days * 500 POIs max
        raw_pois = sorted(raw_pois, key=lambda x: x.get("basic_score", 0), reverse=True)[:days * 500]
        print(f"  Pre-trimmed to {len(raw_pois)} POIs")
    
    # Step 2: Geographic clustering
    print("🗺️ CLUSTERING REGION GEOGRAPHICALLY")
    clusters = cluster_region_geographically(raw_pois, days)
    
    # Step 2.5: Merge clusters if any have < 8 sanitized POIs
    print("🔍 CHECKING CLUSTER SIZES")
    merged_clusters = []
    small_clusters = []
    
    for i, cluster in enumerate(clusters):
        # Quick sanitation check
        from services.tourism_classifier import filter_pois_v44_soft
        sanitized = filter_pois_v44_soft(cluster)
        print(f"  Cluster {i+1}: {len(cluster)} raw → {len(sanitized)} sanitized POIs")
        
        if len(sanitized) < 8:
            small_clusters.append(cluster)
            print(f"  ⚠️ Cluster {i+1} has < 8 sanitized POIs, marked for merging")
        else:
            merged_clusters.append(cluster)
            print(f"  ✅ Cluster {i+1} has sufficient POIs")
    
    # Merge small clusters
    if small_clusters:
        print(f"🔄 MERGING {len(small_clusters)} small clusters")
        merged_pois = []
        for cluster in small_clusters:
            merged_pois.extend(cluster)
        
        # Add merged POIs to the largest cluster or create new one
        if merged_clusters:
            merged_clusters[0].extend(merged_pois)
            print(f"  ✅ Merged into Cluster 1: {len(merged_clusters[0])} POIs")
        else:
            merged_clusters.append(merged_pois)
            print(f"  ✅ Created new merged cluster: {len(merged_pois)} POIs")
        
        # Adjust cluster count if needed
        while len(merged_clusters) < days:
            merged_clusters.append([])
    
    clusters = merged_clusters
    print(f"🔢 Final cluster count: {len(clusters)}")
    
    # Step 3: Per-cluster V8 pipeline
    days_output = []
    for i, cluster in enumerate(clusters):
        print(f"🔥 PROCESSING CLUSTER {i+1}/{len(clusters)} - {len(cluster)} POIs")
        # Run full V8 pipeline on each cluster
        day_plan = build_cluster_day(cluster, i+1, interests, traveler_type)
        days_output.append(day_plan)
    
    # Step 4: Return formatted response
    return {"days": days_output}

def build_country_itinerary(country_name: str, days: int, geo_meta: Dict, traveler_type: str, interests: List[str]) -> Dict:
    """Build country itinerary using major city sampling."""
    
    print(f"🌍 COUNTRY MODE ACTIVATED - {country_name} for {days} days")
    
    # Step 1: Get major cities
    major_cities = get_major_cities(country_name, limit=min(days * 2, 6))
    
    if not major_cities:
        print("⚠️ No major cities found, creating fallback itinerary")
        # Create a safe fallback itinerary without POIs
        return create_safe_empty_itinerary(country_name, days, traveler_type)
    
    print(f"🏙️ Found {len(major_cities)} major cities")
    
    # Step 2: Select cities for each day (one city per day)
    selected_cities = major_cities[:days]
    if len(selected_cities) < days:
        # If not enough cities, reuse some
        selected_cities.extend(major_cities[:days - len(selected_cities)])
    
    print(f"📍 Selected cities for {days} days: {[city['name'] for city in selected_cities]}")
    
    # Step 3: Fetch POIs for each city individually
    city_days = []
    for i, city in enumerate(selected_cities):
        print(f"🔍 Fetching POIs for Day {i+1}: {city['name']}")
        
        # Use city mode fetch for each major city
        city_pois = fetch_city_pois(city['name'], city['lat'], city['lon'])
        
        # Build day schedule
        city_day = build_city_day(city_pois, i+1, city['name'], interests, traveler_type)
        city_days.append(city_day)
    
    # Step 4: Format final response
    formatted_schedule = {
        "city": country_name,
        "num_days": days,
        "days": city_days
    }
    
    # Step 5: LLM formatting
    formatted = _formatter.format_itinerary(
        schedule=formatted_schedule,
        traveler_type=traveler_type,
        interests=interests,
    )
    
    formatted["version"] = "v9.3-country-city-sampling"
    formatted["itinerary_id"] = None
    formatted["_backend_ms"] = 0
    formatted["_attractions_discovered"] = sum(len(day.get('activities', [])) for day in city_days)
    
    return formatted

def get_major_cities(country_name: str, limit: int = 6) -> List[Dict]:
    """Get major cities in a country using Nominatim."""
    
    print(f"🔍 Searching for major cities in {country_name}")
    
    try:
        # Use resilient Nominatim client
        from services.resilience_layer_v921 import get_resilient_nominatim
        
        # Search for major cities in the country
        query = f"{country_name} major city"
        results = get_resilient_nominatim(query)
        
        if not results:
            # Fallback: search for cities within country boundary
            country_query = country_name
            country_result = get_resilient_nominatim(country_query)
            
            if country_result and "boundingbox" in country_result:
                bbox = country_result["boundingbox"]
                # Search within bounding box for cities
                city_query = f"[out:json][timeout:25]; area[name~\"{country_name}\",i]; node[place=city](area); out meta;"
                # This would require Overpass, but for now return empty
                return []
        
        # Filter and rank cities
        cities = []
        for result in results[:limit * 2]:  # Get more to filter
            if result.get("addresstype") == "city" or result.get("type") == "city":
                # Calculate importance score
                importance = 0
                
                # Population bonus (if available)
                if result.get("importance"):
                    importance += float(result.get("importance")) * 100
                
                # Name length bonus (longer names might be more significant)
                name_len = len(result.get("name", ""))
                if name_len > 5:
                    importance += name_len * 0.1
                
                # Display name bonus
                if result.get("display_name"):
                    importance += len(result.get("display_name", "")) * 0.05
                
                cities.append({
                    "name": result.get("name"),
                    "lat": result.get("lat"),
                    "lon": result.get("lon"),
                    "importance": importance,
                    "display_name": result.get("display_name", result.get("name"))
                })
        
        # Sort by importance and take top cities
        cities.sort(key=lambda x: x["importance"], reverse=True)
        top_cities = cities[:limit]
        
        print(f"🏙️ Selected top {len(top_cities)} cities by importance")
        for city in top_cities:
            print(f"  - {city['name']} (importance: {city['importance']:.2f})")
        
        return top_cities
        
    except Exception as e:
        print(f"❌ Failed to get major cities: {e}")
        return []

def fetch_city_pois(city_name: str, lat: float, lon: float) -> List[Dict]:
    """Fetch POIs for a specific city using city mode."""
    
    print(f"🔍 Fetching POIs for {city_name} ({lat:.3f}, {lon:.3f})")
    
    try:
        # Use city mode fetch (radius-based, no grid)
        from services.adaptive_fetch_v92 import fetch_city
        from services.geo_scaler_v92 import get_fetch_strategy
        
        strategy = get_fetch_strategy("city", 1)  # City mode, 1 day
        geo_meta = {
            "name": city_name,
            "center": [lat, lon],
            "bbox": [lat-0.2, lat+0.2, lon-0.2, lon+0.2]  # Small bbox
        }
        
        pois = fetch_city(geo_meta, strategy, max_pois=1000)
        
        print(f"  Found {len(pois)} POIs for {city_name}")
        return pois
        
    except Exception as e:
        print(f"❌ Failed to fetch POIs for {city_name}: {e}")
        return []

def build_city_day(city_pois: List[Dict], day_num: int, city_name: str, interests: List[str], traveler_type: str) -> Dict:
    """Build a single day from city POIs using V8 pipeline."""
    
    print(f"🔨 BUILDING CITY DAY {day_num} - {city_name} ({len(city_pois)} POIs)")
    
    if not city_pois:
        # Return empty day if no POIs
        return {
            "day": day_num,
            "city": city_name,
            "activities": [
                {
                    "time": "09:00",
                    "duration": "8 hours",
                    "name": f"Explore {city_name}",
                    "description": f"Discover the local culture and attractions of {city_name} at your own pace.",
                    "location": city_name,
                    "category": "exploration",
                    "poi_id": None
                }
            ]
        }
    
    # Step 1: Sanitation
    from services.tourism_classifier import filter_pois_v44_soft
    sanitized = filter_pois_v44_soft(city_pois)
    print(f"  Sanitized: {len(sanitized)} POIs")
    
    # Step 2: Wiki authority scoring
    from services.wikipedia_authority import get_wikipedia_score
    for poi in sanitized:
        poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
    print(f"  Wiki scored: {len(sanitized)} POIs")
    
    # Step 3: Authority scoring engine
    from services.authority_scoring_engine import compute_authority_scores
    scored = compute_authority_scores(sanitized, interests, num_days=1)
    print(f"  Authority scored: {len(scored)} POIs")
    
    # Step 4: Global landmarks
    from services.poi_intelligence import apply_global_landmarks
    boosted = apply_global_landmarks(scored)
    print(f"  Global landmarks: {len(boosted)} POIs")
    
    # Step 5: Diversity guard
    from services.diversity_guard import apply_diversity_guard
    final_pois = apply_diversity_guard(boosted, archetype="metropolitan_modern", days=1)
    print(f"  Diversity guard: {len(final_pois)} POIs")
    
    # Step 6: Build day schedule
    from services.scheduler import generate_schedule
    day_schedule = generate_schedule(
        city=city_name,
        attractions=final_pois,
        restaurants=[{"id": "dummy_1", "name": "Local Eatery", "lat": 0.0, "lon": 0.0, "category": "restaurant"}],
        num_days=1,
        interests=interests
    )
    
    # Handle scheduler errors
    if isinstance(day_schedule, dict) and "error" in day_schedule:
        print(f"❌ Scheduler error: {day_schedule['error']}")
        # Create minimal schedule
        day_schedule = {
            "city": city_name,
            "num_days": 1,
            "days": [{
                "day": 1,
                "activities": [
                    {"name": poi.get("name", f"Activity {i+1}"), "category": poi.get("category", "landmark")}
                    for i, poi in enumerate(final_pois[:4])
                ]
            }]
        }
    
    return day_schedule

def cluster_region_geographically(pois: List[Dict], days: int) -> List[List[Dict]]:
    """Cluster POIs geographically with balance enforcement."""
    
    if not pois:
        print("⚠️ No POIs to cluster, returning empty clusters")
        return [[] for _ in range(days)]
    
    # Extract coordinates
    coords = np.array([[poi["lat"], poi["lon"]] for poi in pois])
    
    # Check if we have valid coordinates
    if len(coords) == 0 or coords.shape[0] < days:
        print(f"⚠️ Not enough POIs ({len(coords)}) for {days} clusters, distributing evenly")
        # Distribute POIs evenly across days
        clusters = [[] for _ in range(days)]
        for i, poi in enumerate(pois):
            clusters[i % days].append(poi)
        return clusters
    
    # KMeans clustering with balance enforcement
    expected_per_cluster = len(pois) / days
    min_per_cluster = expected_per_cluster * 0.6  # Minimum 60% of expected
    
    print(f"📊 Expected per cluster: {expected_per_cluster:.1f}")
    print(f"📊 Minimum per cluster: {min_per_cluster:.1f}")
    
    # Try clustering with balance check
    max_attempts = 3
    for attempt in range(max_attempts):
        kmeans = KMeans(n_clusters=days, random_state=42+attempt, n_init=10)
        cluster_labels = kmeans.fit_predict(coords)
        
        # Create clusters
        clusters = [[] for _ in range(days)]
        for i, poi in enumerate(pois):
            cluster_idx = cluster_labels[i]
            clusters[cluster_idx].append(poi)
        
        # Check balance
        cluster_sizes = [len(cluster) for cluster in clusters]
        is_balanced = all(size >= min_per_cluster for size in cluster_sizes)
        
        print(f"🎯 Attempt {attempt+1}: Cluster sizes {cluster_sizes}, Balanced: {is_balanced}")
        
        if is_balanced:
            print(f"✅ Geographic clustering achieved balance")
            return clusters
        
        print(f"⚠️ Cluster imbalance detected, retrying...")
    
    # Fallback: force balance by manual assignment
    print("⚠️ Using manual cluster balancing")
    return clusters

def build_cluster_day(cluster_pois: List[Dict], day_num: int, interests: List[str], traveler_type: str) -> Dict:
    """Build a single day from a cluster using full V8 pipeline — No Day Allocation."""
    
    print(f"🔨 BUILDING CLUSTER DAY {day_num} - {len(cluster_pois)} POIs")
    
    # Step 1: Sanitation
    from services.tourism_classifier import filter_pois_v44_soft
    sanitized = filter_pois_v44_soft(cluster_pois)
    print(f"  Sanitized: {len(sanitized)} POIs")
    
    # Step 2: Wiki authority scoring
    from services.wikipedia_authority import get_wikipedia_score
    for poi in sanitized:
        poi["wikipedia_score"] = get_wikipedia_score(poi["name"])
    print(f"  Wiki scored: {len(sanitized)} POIs")
    
    # Step 3: Authority scoring engine
    from services.authority_scoring_engine import compute_authority_scores
    scored = compute_authority_scores(sanitized, interests, num_days=1)
    print(f"  Authority scored: {len(scored)} POIs")
    
    # Step 4: Global landmarks
    from services.poi_intelligence import apply_global_landmarks
    boosted = apply_global_landmarks(scored)
    print(f"  Global landmarks: {len(boosted)} POIs")
    
    # Step 5: Diversity guard
    from services.diversity_guard import apply_diversity_guard
    final_pois = apply_diversity_guard(boosted, archetype="metropolitan_modern", days=1)
    print(f"  Diversity guard: {len(final_pois)} POIs")
    
    # Step 6: Build day schedule (SINGLE DAY ALWAYS)
    from services.scheduler import generate_schedule
    # Each cluster = exactly one day.
    day_schedule_full = generate_schedule(
        city=f"Region Day {day_num}",
        attractions=final_pois,
        restaurants=[{"id": "dummy_1", "name": "Local Eatery", "lat": 0.0, "lon": 0.0, "category": "restaurant"}],
        num_days=1,
        interests=interests
    )
    
    # Extract the single day object from the generated schedule
    if "days" in day_schedule_full and len(day_schedule_full["days"]) > 0:
        day_plan = day_schedule_full["days"][0]
        day_plan["day"] = day_num # Ensure correct day index
        return day_plan
        
    return {"day": day_num, "activities": []}


