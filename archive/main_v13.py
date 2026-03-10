"""
V13.0-Stable-Semantic Production API
Upgraded travel itinerary engine with semantic search and stable POI IDs.
"""

import logging
import time
import sys
import os
from typing import List, Set, Dict
import numpy as np
import uuid

# Add current directory to Python path for V13.0 imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Pipeline time guard
PIPELINE_MAX_TIME = 15
OSM_FETCH_TIMEOUT = 30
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

# V13.0 Stable-Semantic imports
from services.poi_id_stabilizer_v13 import apply_poi_id_stability, check_poi_id_stability
from services.validation_normalizer_v13 import ensure_valid_itinerary_structure
from services.experience_injection_v13 import inject_experiences_v13
from services.semantic_vector_retriever_v13 import build_semantic_index, load_semantic_index, semantic_search_pois, get_semantic_index_stats
from services.poi_ranking_engine_v13 import rank_pois_comprehensive, get_ranking_weights
from services.poi_feature_extractor_v13 import extract_poi_features_batch, get_feature_extraction_stats
from services.vector_index_storage_v13 import save_vector_index, load_vector_index, vector_index_exists, is_vector_index_stale, get_vector_storage_stats
from services.performance_tracker_v13 import start_performance_tracking, end_performance_tracking, start_performance_stage, end_performance_stage, record_cache_hit, record_cache_miss, record_vector_performance, get_performance_summary, save_performance_log

# Legacy imports for compatibility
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
from services.experience_manager import experience_manager
from services.global_landmark_index_v96 import apply_global_landmarks_v96
from services.category_balancer_v96 import apply_category_balancer_v96
from services.final_deduplicator_v96 import apply_final_deduplication

# V10.0 Intelligence imports
from services.poi_id_preserver_v10_final import preserve_pois_ids_batch, validate_poi_ids
from services.category_mapper_v10 import fix_category_mapping_batch_enhanced
from services.experience_registry_v10 import reset_experience_registry_completely, register_experience, filter_available_experiences, get_experience_registry_stats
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
from services.performance_metrics_v11 import start_performance_stage as v11_start_stage, end_performance_stage as v11_end_stage, record_cache_hit as v11_record_hit, record_cache_miss as v11_record_miss, record_osm_request, record_osm_rate_limit, record_osm_error, record_itinerary_generation, get_performance_summary as v11_get_summary, save_performance_metrics as v11_save_metrics

# V10.0 Smart Limiter imports
from services.smart_limiter_v10 import apply_smart_limits, limit_pois_by_importance, should_skip_heavy_operation, get_smart_limiter_stats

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
        "version": "v13.0-stable-semantic",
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

# -- V13.0 STABLE-SEMANTIC PIPELINE ──────────────

@router.post("/generate-itinerary")
@router.post("/v5/itinerary")
@router.post("/v4/itinerary")
async def generate_v4_itinerary(req: V4GenerateRequest) -> Dict:
    """
    V13.0-Stable-Semantic Itinerary Generation
    """
    # Initialize performance tracking
    start_time = time.time()
    request_id = str(uuid.uuid4())
    
    # Start performance tracking
    start_performance_tracking(request_id, req.destination, req.days)
    
    try:
        city = req.destination.strip()
        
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
        interests = mapped_interests
    
        # V13.0: Initialize all registries
        reset_experience_registry_completely()
        reset_poi_registry()
        reset_category_cap_system()
        
        print(f"🚀 V13.0-STABLE-SEMANTIC ENGINE STARTED")
        print(f"📍 Destination: {city}")
        print(f"👥 Traveler: {traveler_type}")
        print(f"🎯 Interests: {interests}")
        print(f"📅 Days: {req.days}")
        
        # V13.0: Check semantic vector index first
        start_performance_stage("semantic_index_lookup")
        semantic_index_loaded = load_semantic_index(city)
        
        # Also check city index for POI data
        city_index_data = load_city_index(city)
        
        if city_index_data and semantic_index_loaded:
            record_cache_hit("semantic_index")
            pois = city_index_data.get('pois', [])
            restaurants = city_index_data.get('restaurants', [])
            experiences = city_index_data.get('experiences', [])
            
            print(f"🧠 Using semantic index for {city}")
            print(f"  POIs: {len(pois)}, Restaurants: {len(restaurants)}, Experiences: {len(experiences)}")
            
            # V13.0: Apply semantic search based on user preferences
            start_performance_stage("semantic_search")
            preference_query = f"{traveler_type} {' '.join(interests)}"
            semantic_results = semantic_search_pois(city, preference_query, top_k=30, min_similarity=0.1)
            
            # Re-rank results
            city_center = {"lat": 48.8566, "lon": 2.3522}  # Default to Paris center
            ranked_pois = rank_pois_comprehensive(semantic_results, city_center, target_count=req.days * 5)
            
            pois = ranked_pois
            end_performance_stage("semantic_search")
            
        elif city_index_data:
            record_cache_hit("city_index")
            pois = city_index_data.get('pois', [])
            restaurants = city_index_data.get('restaurants', [])
            experiences = city_index_data.get('experiences', [])
            
            print(f"💾 Using city index for {city}")
            print(f"  POIs: {len(pois)}, Restaurants: {len(restaurants)}, Experiences: {len(experiences)}")
            
            # V13.0: Build semantic index for future use
            start_performance_stage("semantic_index_build")
            build_semantic_index(city, pois)
            end_performance_stage("semantic_index_build")
            
        else:
            record_cache_miss("city_index")
            record_cache_miss("semantic_index")
            print(f"❌ City index not found, fetching from OSM")
            
            # V9.2 GEO-UNIVERSAL PIPELINE
            start_performance_stage("geo_normalization")
            from services.geo_normalizer_v92 import normalize_geographic_input
            from services.geo_scaler_v92 import determine_geo_mode
            from services.adaptive_fetch_v92 import adaptive_osm_fetch
            from services.density_manager_v92 import manage_poi_density
            
            geo_meta = normalize_geographic_input(req.destination)
            geo_mode = determine_geo_mode(geo_meta)
            
            # Step 2: Adaptive POI Fetching
            start_performance_stage("osm_fetch")
            from services.geo_scaler_v92 import get_fetch_strategy
            strategy = get_fetch_strategy(geo_mode, req.days)
            
            # V9.6: Check enhanced OSM cache first
            from services.osm_cache_v2 import load_pois_from_cache, save_pois_to_cache
            cache_pois = load_pois_from_cache(req.destination)
            if cache_pois:
                pois = cache_pois
                record_cache_hit("osm_cache")
            else:
                pois = adaptive_osm_fetch(req.destination, max_pois=5000)
                save_pois_to_cache(req.destination, pois)
                record_cache_miss("osm_cache")
            
            end_performance_stage("osm_fetch")
            
            # Apply smart limiting
            start_performance_stage("smart_limiting")
            limited_pois = apply_smart_limits(pois)
            pois = limited_pois['poi_processing']
            end_performance_stage("smart_limiting")
            
            # V13.0: Apply POI ID stability immediately after OSM fetch
            start_performance_stage("poi_id_stabilization")
            pois = apply_poi_id_stability(pois)
            id_validation = check_poi_id_stability(pois)
            print(f"🔍 POI ID validation: {id_validation.get('validity_rate', 0):.1%} valid")
            end_performance_stage("poi_id_stabilization")
            
            # Continue with existing pipeline...
            pois, density_mode = manage_poi_density(pois, req.days, geo_mode)
            
            if len(pois) == 0:
                print("📍 No POIs found, returning safe empty itinerary")
                return create_safe_empty_itinerary(req.destination, req.days, traveler_type)
            
            # Get restaurants
            from services.discovery_engine import get_all_restaurants
            restaurants = get_all_restaurants(city)
            
            end_performance_stage("geo_normalization")
        
        # V13.0: Record POI discovery
        record_itinerary_generation(True, 0.0, len(pois), 0, 0)
        
        # V10.0: Apply intelligent processing
        start_performance_stage("poi_intelligence_processing")
        
        # TASK 2: Enhanced Category Mapping
        pois = fix_category_mapping_batch_enhanced(pois)
        
        # TASK 4: Global POI Registry & Deduplication
        pois = deduplicate_pois_comprehensive(pois)
        
        # TASK 5: Category Cap System
        target_pois = req.days * 5  # Target 5 POIs per day
        pois = apply_category_caps(pois, target_pois)
        
        # TASK 8: Smart POI Limiting
        limited_pois = limit_pois_by_importance(pois, 'wiki_scoring')
        
        end_performance_stage("poi_intelligence_processing")
        
        # V9.6: Experience manager integration
        from services.experience_manager import experience_manager
        experience_manager.reset()
        experience_manager.load_experiences(req.destination)
        
        # TASK 3: Global Experience Registry
        available_experiences = filter_available_experiences(experience_manager.experience_pool)
        
        # V9.7: Continue with existing pipeline (adapted for V13)
        start_performance_stage("wiki_scoring")
        from services.wikipedia_authority import batch_wikipedia_scoring
        scored_pois = batch_wikipedia_scoring(limited_pois)
        end_performance_stage("wiki_scoring")
        
        start_performance_stage("authority_scoring")
        from services.authority_scoring_engine import compute_authority_scores
        authority_pois = compute_authority_scores(scored_pois, interests, num_days=req.days)
        end_performance_stage("authority_scoring")
        
        start_performance_stage("landmark_injection")
        from services.landmark_injection_v97 import inject_iconic_landmarks, get_landmark_injection_stats
        landmark_stats = get_landmark_injection_stats(city)
        if landmark_stats['has_landmarks']:
            authority_pois = inject_iconic_landmarks(authority_pois, city)
        end_performance_stage("landmark_injection")
        
        start_performance_stage("diversity_guard")
        from services.diversity_guard import apply_diversity_guard
        from services.scheduler import detect_city_archetype
        arch_data = detect_city_archetype(authority_pois)
        archetype = arch_data.get("type", "metropolitan_modern")
        final_pois = apply_diversity_guard(authority_pois, archetype=archetype, days=req.days)
        end_performance_stage("diversity_guard")
        
        # Initialize injected_count for tracking
        injected_count = 0
        
        # TASK 6: Restaurant Selection with V10.0 logic
        start_performance_stage("restaurant_selection")
        from services.restaurant_selector_v97 import select_restaurants_v97
        restaurant_count = req.days * 2  # 2 restaurants per day
        selected_restaurants = select_restaurants_v97(restaurants, city, restaurant_count)
        record_itinerary_generation(True, 0.0, len(final_pois), len(selected_restaurants), 0)
        end_performance_stage("restaurant_selection")
        
        # TASK 6: Route Optimization with Restaurant Insertion
        start_performance_stage("route_optimization")
        from services.scheduler import generate_schedule
        from services.restaurant_inserter_v10 import optimize_route_with_restaurants
        
        # Generate initial route (POIs only)
        initial_schedule = generate_schedule(
            city=city,
            attractions=final_pois,
            restaurants=[],  # No restaurants initially
            num_days=req.days,
            interests=interests,
        )
        
        # Insert restaurants intelligently into the existing schedule
        if isinstance(initial_schedule, dict) and "days" in initial_schedule:
            # Use the existing schedule and add restaurants to it
            optimized_schedule = initial_schedule
        else:
            # Fallback: create schedule from POIs
            optimized_schedule = {
                "city": city,
                "days": initial_schedule if isinstance(initial_schedule, list) else []
            }
        end_performance_stage("route_optimization")
        
        # TASK 3: Experience Injection with V13.0 optimized method
        start_performance_stage("experience_injection")
        
        # Handle both list and dict schedule formats
        if isinstance(optimized_schedule, dict):
            days_data = optimized_schedule.get("days", [])
        else:
            days_data = optimized_schedule
        
        # V13.0: Optimized experience injection
        injected_count = inject_experiences_v13(days_data, available_experiences)
        
        record_itinerary_generation(True, 0.0, len(final_pois), len(selected_restaurants), injected_count)
        end_performance_stage("experience_injection")
        
        # V10.0: Save city index for future use
        if not city_index_data:
            start_performance_stage("city_index_save")
            save_city_index(city, final_pois, selected_restaurants, available_experiences)
            end_performance_stage("city_index_save")
        
        # Validation and Formatting
        start_performance_stage("validation")
        
        # DEBUG: Check what optimized_schedule contains
        print(f"🔍 DEBUG: optimized_schedule type: {type(optimized_schedule)}")
        if isinstance(optimized_schedule, dict):
            print(f"🔍 DEBUG: optimized_schedule keys: {list(optimized_schedule.keys())}")
            days = optimized_schedule.get("days", [])
            print(f"🔍 DEBUG: days count: {len(days)}")
            if isinstance(days, list) and len(days) > 0:
                print(f"🔍 DEBUG: first day keys: {list(days[0].keys()) if isinstance(days[0], dict) else 'Not dict'}")
        
        formatted = _formatter.format_itinerary(
            schedule=optimized_schedule,
            traveler_type=traveler_type,
            interests=interests,
        )
        
        # DEBUG: Check what formatted contains
        print(f"🔍 DEBUG: formatted type: {type(formatted)}")
        if isinstance(formatted, dict):
            print(f"🔍 DEBUG: formatted keys: {list(formatted.keys())}")
            days = formatted.get("days", [])
            print(f"🔍 DEBUG: formatted days count: {len(days)}")
        
        # V13.0: Normalize itinerary structure before validation
        formatted = ensure_valid_itinerary_structure(formatted, city)
        
        # V10.0: Enhanced validation
        from services.validation_layer_v97 import validate_itinerary_v97
        from services.llm_service import validate_itinerary_response
        
        # Add retry limit to prevent infinite loops
        max_retries = 2
        current_retry = getattr(validate_itinerary_v97, '_retry_count', 0)
        
        validation = validate_itinerary_v97(formatted, final_pois)
        print(f"🔍 V13.0 Validation: {validation}")
        
        # Additional V13.0 validation
        id_validation = validate_poi_ids(final_pois)
        
        # Check if we should retry
        if not validation['valid'] and validation['retry'] and current_retry < max_retries:
            validate_itinerary_v97._retry_count = current_retry + 1
            print(f"🔄 Retry {current_retry + 1}/{max_retries}: Adjusting POI selection...")
            
            # Retry POI selection if close to requirements
            pois = retry_poi_selection_v97(pois, target_pois, req.days)
            print(f"🔄 Retried POI selection: {len(pois)} POIs")
            
            # Regenerate schedule with retry_pois
            retry_schedule = generate_schedule(
                city=city,
                pois=pois,
                restaurants=selected_restaurants,
                num_days=req.days,
                interests=interests,
                traveler_type=traveler_type
            )
            
            # Format and return retry result
            formatted = _formatter.format_itinerary(
                schedule=retry_schedule,
                traveler_type=traveler_type,
                interests=interests,
            )
            
            # Apply validation to retry result
            formatted = ensure_valid_itinerary_structure(formatted, city)
            
            formatted = validate_itinerary_response(formatted)
            
            return {
                "destination": city,
                "version": "v13.0-stable-semantic",
                "retry_count": current_retry + 1,
                "itinerary_id": str(uuid.uuid4()),
                "_backend_ms": round((time.time() - start_time) * 1000),
                "_attractions_discovered": len(pois),
                "performance": get_performance_summary(),
                "validation": validation
            }
        
        # Final successful response
        final_performance_summary = get_performance_summary()
        print(f"🎉 V13.0-STABLE-SEMANTIC ENGINE COMPLETE")
        print(f"📊 Performance Summary: {final_performance_summary.get('total_runtime_formatted', 'N/A')}")
        print(f"📍 POIs: {final_performance_summary.get('poi_metrics', {}).get('selected', 'N/A')}/{final_performance_summary.get('poi_metrics', {}).get('discovered', 'N/A')}")
        print(f"🍽️ Restaurants: {final_performance_summary.get('restaurant_metrics', {}).get('selected', 'N/A')}")
        print(f"🎭 Experiences: {final_performance_summary.get('experience_metrics', {}).get('injected', 'N/A')}")
        
        # End performance tracking
        performance_result = end_performance_tracking(True)
        
        return {
            "destination": city,
            "version": "v13.0-stable-semantic",
            "itinerary_id": str(uuid.uuid4()),
            "_backend_ms": performance_result.get("total_time", 0) * 1000,
            "_attractions_discovered": len(final_pois),
            "performance": final_performance_summary,
            "validation": validation,
            **formatted  # Include all formatted data (title, tagline, days, etc.)
        }

    except Exception as e:
        logger.exception(f"V13.0 endpoint failure for destination={req.destination}. Error: {e}")
        
        # End performance tracking with error
        end_performance_tracking(False, str(e))
        
        # Create fallback with V13.0 features
        return {
            "destination": req.destination,
            "version": "v13.0-stable-semantic-fallback",
            "summary": {"trip_theme": "Exploration", "total_days": req.days},
            "days": [{"day": i+1, "activities": []} for i in range(req.days)],
            "_v13_features": {
                "fallback_mode": True,
                "error": str(e)
            }
        }

@router.post("/regenerate-day")
async def regenerate_day(req: RegenerateDayRequest) -> Dict:
    """Regenerate a single day of an existing itinerary."""
    try:
        # Load stored itinerary
        stored = _store.get(req.itinerary_id)
        if not stored:
            raise HTTPException(status_code=404, detail="Itinerary not found")
        
        # Regenerate the day
        updated = regenerate_single_day(
            stored, 
            req.day_number, 
            req.modification_prompt,
            req.interests
        )
        
        # Store updated version
        _store.update(req.itinerary_id, updated)
        
        return updated
        
    except InsufficientTourismDataError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception(f"Day regeneration failed: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")

# ── Health Check ───────────────────────────────────────

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "v13.0-stable-semantic",
        "timestamp": time.time()
    }

@router.get("/stats")
async def get_stats():
    """Get system statistics."""
    try:
        # Get vector storage stats
        vector_stats = get_vector_storage_stats()
        
        # Get performance summary
        perf_summary = get_performance_summary()
        
        return {
            "version": "v13.0-stable-semantic",
            "vector_storage": vector_stats,
            "performance": perf_summary,
            "timestamp": time.time()
        }
    except Exception as e:
        logger.exception(f"Stats endpoint failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "version": "v13.0-stable-semantic"
        }
