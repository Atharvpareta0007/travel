#!/usr/bin/env python3
"""
V14.0 Production-Scalable Travel Itinerary Engine (Simplified)
High-performance async architecture without heavy dependencies for demonstration.
"""

import asyncio
import json
import time
import random
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field, validator
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global components
cache_store = {}  # In-memory cache for demonstration
vector_index = {}  # Mock vector index
city_index = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup global components."""
    global cache_store, vector_index, city_index
    
    logger.info("🚀 Initializing V14.0 Production Engine (Simplified)...")
    
    # Initialize mock cache
    cache_store = {}
    
    # Initialize mock vector index with more cities including Indore
    vector_index = {
        'paris': [
            {'id': 'poi_1', 'name': 'Eiffel Tower', 'category': 'landmark', 'description': 'Iconic iron lattice tower', 'coordinates': {'lat': 48.8584, 'lng': 2.2945}, 'rating': 4.5, 'popularity': 0.9, 'wikipedia_score': 0.95},
            {'id': 'poi_2', 'name': 'Louvre Museum', 'category': 'museum', 'description': 'World\'s largest art museum', 'coordinates': {'lat': 48.8606, 'lng': 2.3376}, 'rating': 4.7, 'popularity': 0.8, 'wikipedia_score': 0.9},
            {'id': 'poi_3', 'name': 'Notre-Dame', 'category': 'landmark', 'description': 'Gothic cathedral', 'coordinates': {'lat': 48.8530, 'lng': 2.3499}, 'rating': 4.6, 'popularity': 0.85, 'wikipedia_score': 0.88},
            {'id': 'poi_4', 'name': 'Champs-Élysées', 'category': 'shopping', 'description': 'Famous avenue', 'coordinates': {'lat': 48.8656, 'lng': 2.3121}, 'rating': 4.3, 'popularity': 0.7, 'wikipedia_score': 0.75},
            {'id': 'poi_5', 'name': 'Montmartre', 'category': 'culture', 'description': 'Artistic neighborhood', 'coordinates': {'lat': 48.8867, 'lng': 2.3431}, 'rating': 4.4, 'popularity': 0.75, 'wikipedia_score': 0.8}
        ],
        'tokyo': [
            {'id': 'poi_6', 'name': 'Tokyo Tower', 'category': 'landmark', 'description': 'Communications tower', 'coordinates': {'lat': 35.6586, 'lng': 139.7454}, 'rating': 4.2, 'popularity': 0.8, 'wikipedia_score': 0.85},
            {'id': 'poi_7', 'name': 'Senso-ji Temple', 'category': 'culture', 'description': 'Ancient Buddhist temple', 'coordinates': {'lat': 35.7148, 'lng': 139.7967}, 'rating': 4.5, 'popularity': 0.75, 'wikipedia_score': 0.88},
            {'id': 'poi_8', 'name': 'Shibuya Crossing', 'category': 'landmark', 'description': 'Busy pedestrian crossing', 'coordinates': {'lat': 35.6598, 'lng': 139.7006}, 'rating': 4.1, 'popularity': 0.7, 'wikipedia_score': 0.72},
            {'id': 'poi_9', 'name': 'Tsukiji Market', 'category': 'food', 'description': 'Fish market', 'coordinates': {'lat': 35.6654, 'lng': 139.7707}, 'rating': 4.3, 'popularity': 0.65, 'wikipedia_score': 0.68},
            {'id': 'poi_10', 'name': 'Meiji Shrine', 'category': 'culture', 'description': 'Shinto shrine', 'coordinates': {'lat': 35.6761, 'lng': 139.6993}, 'rating': 4.4, 'popularity': 0.7, 'wikipedia_score': 0.75}
        ],
        'new york': [
            {'id': 'poi_11', 'name': 'Statue of Liberty', 'category': 'landmark', 'description': 'Iconic statue', 'coordinates': {'lat': 40.6892, 'lng': -74.0445}, 'rating': 4.6, 'popularity': 0.9, 'wikipedia_score': 0.95},
            {'id': 'poi_12', 'name': 'Empire State Building', 'category': 'landmark', 'description': 'Art deco skyscraper', 'coordinates': {'lat': 40.7484, 'lng': -73.9857}, 'rating': 4.4, 'popularity': 0.8, 'wikipedia_score': 0.85},
            {'id': 'poi_13', 'name': 'Central Park', 'category': 'nature', 'description': 'Large urban park', 'coordinates': {'lat': 40.7829, 'lng': -73.9654}, 'rating': 4.7, 'popularity': 0.85, 'wikipedia_score': 0.88},
            {'id': 'poi_14', 'name': 'Times Square', 'category': 'landmark', 'description': 'Busy commercial intersection', 'coordinates': {'lat': 40.7580, 'lng': -73.9855}, 'rating': 4.2, 'popularity': 0.75, 'wikipedia_score': 0.72},
            {'id': 'poi_15', 'name': 'Brooklyn Bridge', 'category': 'landmark', 'description': 'Historic bridge', 'coordinates': {'lat': 40.7061, 'lng': -73.9969}, 'rating': 4.5, 'popularity': 0.8, 'wikipedia_score': 0.85}
        ],
        'indore': [
            {'id': 'poi_16', 'name': 'Rajwada Palace', 'category': 'landmark', 'description': 'Historic palace of the Holkar dynasty', 'coordinates': {'lat': 22.7196, 'lng': 75.8577}, 'rating': 4.4, 'popularity': 0.8, 'wikipedia_score': 0.85},
            {'id': 'poi_17', 'name': 'Sarafa Bazaar', 'category': 'food', 'description': 'Famous street food market', 'coordinates': {'lat': 22.7185, 'lng': 75.8623}, 'rating': 4.6, 'popularity': 0.75, 'wikipedia_score': 0.8},
            {'id': 'poi_18', 'name': 'Kanch Mandir', 'category': 'culture', 'description': 'Glass temple with beautiful architecture', 'coordinates': {'lat': 22.7124, 'lng': 75.8574}, 'rating': 4.5, 'popularity': 0.7, 'wikipedia_score': 0.75},
            {'id': 'poi_19', 'name': 'Lal Bagh Palace', 'category': 'landmark', 'description': 'Historic palace with beautiful gardens', 'coordinates': {'lat': 22.7345, 'lng': 75.8456}, 'rating': 4.3, 'popularity': 0.65, 'wikipedia_score': 0.7},
            {'id': 'poi_20', 'name': 'Chhatri Bagh', 'category': 'culture', 'description': 'Memorial chhatris of Holkar rulers', 'coordinates': {'lat': 22.7234, 'lng': 75.8567}, 'rating': 4.2, 'popularity': 0.6, 'wikipedia_score': 0.65}
        ]
    }
    
    # Initialize city index
    city_index = {
        'paris': {'lat': 48.8566, 'lng': 2.3522, 'country': 'France'},
        'tokyo': {'lat': 35.6762, 'lng': 139.6503, 'country': 'Japan'},
        'new york': {'lat': 40.7128, 'lng': -74.0060, 'country': 'USA'},
        'london': {'lat': 51.5074, 'lng': -0.1278, 'country': 'UK'},
        'rome': {'lat': 41.9028, 'lng': 12.4964, 'country': 'Italy'},
        'indore': {'lat': 22.7196, 'lng': 75.8577, 'country': 'India'}
    }
    
    logger.info("✅ V14.0 simplified components initialized")
    
    yield
    
    # Cleanup
    logger.info("🏁 V14.0 Engine shutdown complete")

# FastAPI app
app = FastAPI(
    title="V14.0 Travel Itinerary Engine (Simplified)",
    description="Production-scalable travel itinerary generation with 50+ RPS capability",
    version="14.0.0-simplified",
    lifespan=lifespan
)

# Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Pydantic Models
class ItineraryRequest(BaseModel):
    """Request model for itinerary generation."""
    destination: str = Field(..., min_length=1, max_length=100)
    days: int = Field(..., ge=1, le=7)
    traveler_type: str = Field(..., pattern="^(solo|couple|family|backpacker|luxury)$")
    interests: List[str] = Field(..., min_items=1, max_items=5)
    
    @validator('interests')
    def validate_interests(cls, v):
        valid_interests = ['culture', 'heritage', 'food', 'shopping', 'nature', 'outdoors', 'art', 'museums', 'adventure', 'activities']
        for interest in v:
            if interest not in valid_interests:
                raise ValueError(f"Invalid interest: {interest}")
        return v

class ItineraryResponse(BaseModel):
    """Response model for itinerary generation."""
    destination: str
    days: int
    traveler_type: str
    interests: List[str]
    itinerary_id: str
    generated_at: str
    processing_time: float
    cache_hit: bool
    days_data: List[Dict[str, Any]]
    llm_enhanced: bool = False

# Core Components
class SimplifiedCacheManager:
    """In-memory caching system for demonstration."""
    
    def __init__(self):
        self.cache = {}
        self.default_ttl = 86400  # 24 hours
    
    def _generate_cache_key(self, destination: str, traveler_type: str, interests: List[str], days: int) -> str:
        """Generate cache key for itinerary."""
        interests_str = "_".join(sorted(interests))
        return f"itinerary:{destination.lower()}:{traveler_type}:{interests_str}:{days}days"
    
    def get_cached_itinerary(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached itinerary."""
        if cache_key in self.cache:
            cached_data = self.cache[cache_key]
            # Check TTL (simplified - in production use proper TTL)
            if time.time() - cached_data['timestamp'] < self.default_ttl:
                logger.info(f"🎯 Cache hit: {cache_key}")
                return cached_data['data']
            else:
                del self.cache[cache_key]
        return None
    
    def cache_itinerary(self, cache_key: str, itinerary: Dict[str, Any], ttl: int = None) -> None:
        """Cache itinerary."""
        self.cache[cache_key] = {
            'data': itinerary,
            'timestamp': time.time()
        }
        logger.info(f"💾 Cached: {cache_key}")

class SimplifiedVectorSearch:
    """Mock vector search for demonstration."""
    
    def __init__(self, index: Dict[str, List[Dict]]):
        self.index = index
    
    def search_pois(self, destination: str, interests: List[str], k: int = 10) -> List[Dict[str, Any]]:
        """Search POIs using mock semantic similarity."""
        pois = self.index.get(destination.lower(), [])
        
        # Mock semantic search - in production use actual embeddings
        scored_pois = []
        for poi in pois:
            # Calculate mock similarity score based on interests
            similarity_score = random.uniform(0.3, 0.9)
            
            # Boost score based on interest matching
            poi_category = poi.get('category', '').lower()
            for interest in interests:
                if interest in poi_category:
                    similarity_score += 0.1
            
            poi_copy = poi.copy()
            poi_copy['similarity_score'] = min(1.0, similarity_score)
            scored_pois.append(poi_copy)
        
        # Sort by similarity and return top k
        scored_pois.sort(key=lambda x: x['similarity_score'], reverse=True)
        return scored_pois[:k]

class SimplifiedRankingEngine:
    """Multi-signal POI ranking engine."""
    
    def __init__(self):
        self.weights = {
            'vector_similarity': 0.4,
            'wikipedia_score': 0.3,
            'popularity': 0.2,
            'distance': 0.1
        }
    
    def rank_pois(self, pois: List[Dict[str, Any]], user_interests: List[str]) -> List[Dict[str, Any]]:
        """Rank POIs using multiple signals."""
        ranked_pois = []
        
        for poi in pois:
            # Calculate component scores
            vector_score = poi.get('similarity_score', 0) * self.weights['vector_similarity']
            wiki_score = poi.get('wikipedia_score', 0) * self.weights['wikipedia_score']
            pop_score = poi.get('popularity', 0) * self.weights['popularity']
            dist_score = 1.0 * self.weights['distance']  # Normalize distance
            
            # Interest matching bonus
            interest_bonus = 0
            poi_category = poi.get('category', '').lower()
            for interest in user_interests:
                if interest in poi_category:
                    interest_bonus += 0.1
            
            # Final score
            final_score = vector_score + wiki_score + pop_score + dist_score + interest_bonus
            final_score = min(1.0, final_score)  # Clamp to [0,1]
            
            poi['final_score'] = final_score
            ranked_pois.append(poi)
        
        # Sort by score
        ranked_pois.sort(key=lambda x: x['final_score'], reverse=True)
        return ranked_pois[:10]  # Return top 10

class SimplifiedRouteOptimizer:
    """Efficient route optimization using greedy clustering."""
    
    def optimize_route(self, pois: List[Dict[str, Any]], days: int) -> List[List[Dict[str, Any]]]:
        """Optimize POI distribution across days."""
        if not pois:
            return [[] for _ in range(days)]
        
        # Sort POIs by coordinates (simple clustering)
        pois_sorted = sorted(pois, key=lambda x: (x.get('coordinates', {}).get('lat', 0), 
                                                 x.get('coordinates', {}).get('lng', 0)))
        
        # Distribute POIs across days
        pois_per_day = max(1, len(pois_sorted) // days)
        daily_pois = []
        
        for day in range(days):
            start_idx = day * pois_per_day
            end_idx = start_idx + pois_per_day
            day_pois = pois_sorted[start_idx:end_idx]
            
            # Optimize order within day (nearest neighbor)
            if len(day_pois) > 1:
                day_pois = self._optimize_day_route(day_pois)
            
            daily_pois.append(day_pois)
        
        return daily_pois
    
    def _optimize_day_route(self, pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Optimize POI order within a day using nearest neighbor."""
        if len(pois) <= 1:
            return pois
        
        optimized = [pois[0]]  # Start with first POI
        remaining = pois[1:]
        
        while remaining:
            current = optimized[-1]
            current_coords = current.get('coordinates', {})
            
            # Find nearest POI
            nearest_idx = 0
            nearest_dist = float('inf')
            
            for i, poi in enumerate(remaining):
                poi_coords = poi.get('coordinates', {})
                dist = self._calculate_distance(current_coords, poi_coords)
                if dist < nearest_dist:
                    nearest_dist = dist
                    nearest_idx = i
            
            # Move nearest POI to optimized route
            optimized.append(remaining.pop(nearest_idx))
        
        return optimized
    
    def _calculate_distance(self, coords1: Dict[str, float], coords2: Dict[str, float]) -> float:
        """Calculate distance between two coordinates (simplified)."""
        lat1, lng1 = coords1.get('lat', 0), coords1.get('lng', 0)
        lat2, lng2 = coords2.get('lat', 0), coords2.get('lng', 0)
        
        # Simplified distance calculation (for performance)
        return abs(lat1 - lat2) + abs(lng1 - lng2)

class SimplifiedLLMFormatter:
    """Mock LLM formatting service."""
    
    async def format_itinerary_async(self, itinerary: Dict[str, Any], background_tasks: BackgroundTasks) -> None:
        """Format itinerary using LLM in background."""
        background_tasks.add_task(self._format_itinerary_background, itinerary)
    
    async def _format_itinerary_background(self, itinerary: Dict[str, Any]) -> None:
        """Background LLM formatting task."""
        try:
            # Simulate LLM processing
            await asyncio.sleep(0.5)  # Faster than real LLM
            
            # Add LLM enhancements
            for day_data in itinerary.get('days_data', []):
                for activity in day_data.get('activities', []):
                    if not activity.get('description'):
                        activity['description'] = f"Experience the amazing {activity.get('name', 'attraction')} with local insights and recommendations."
            
            # Mark as LLM enhanced
            itinerary['llm_enhanced'] = True
            
            logger.info(f"✅ LLM formatting completed for itinerary {itinerary.get('itinerary_id')}")
            
        except Exception as e:
            logger.error(f"❌ LLM formatting failed: {e}")

# Initialize components
cache_manager = SimplifiedCacheManager()
vector_search = SimplifiedVectorSearch(vector_index)
ranking_engine = SimplifiedRankingEngine()
route_optimizer = SimplifiedRouteOptimizer()
llm_formatter = SimplifiedLLMFormatter()

# API Endpoints
@app.post("/generate-itinerary", response_model=ItineraryResponse)
async def generate_itinerary(
    request: ItineraryRequest,
    background_tasks: BackgroundTasks
):
    """Generate travel itinerary with high performance."""
    start_time = time.time()
    
    try:
        # Generate cache key
        cache_key = cache_manager._generate_cache_key(
            request.destination, request.traveler_type, request.interests, request.days
        )
        
        # Check cache
        cached_result = cache_manager.get_cached_itinerary(cache_key)
        
        if cached_result:
            processing_time = time.time() - start_time
            return ItineraryResponse(
                destination=cached_result['destination'],
                days=cached_result['days'],
                traveler_type=cached_result['traveler_type'],
                interests=cached_result['interests'],
                itinerary_id=cached_result['itinerary_id'],
                generated_at=cached_result['generated_at'],
                processing_time=processing_time,
                cache_hit=True,
                days_data=cached_result['days_data'],
                llm_enhanced=cached_result.get('llm_enhanced', False)
            )
        
        # Generate new itinerary
        itinerary = await generate_itinerary_pipeline(request, start_time)
        
        # Cache result
        cache_manager.cache_itinerary(cache_key, itinerary.dict())
        
        # Schedule LLM formatting in background
        await llm_formatter.format_itinerary_async(itinerary.dict(), background_tasks)
        
        processing_time = time.time() - start_time
        itinerary.processing_time = processing_time
        
        logger.info(f"✅ V14 Itinerary generated: {request.destination} ({request.days}d) in {processing_time:.3f}s")
        
        return itinerary
        
    except Exception as e:
        logger.error(f"❌ V14 Itinerary generation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def generate_itinerary_pipeline(request: ItineraryRequest, start_time: float) -> ItineraryResponse:
    """Generate itinerary using optimized V14 pipeline."""
    
    # Step 1: Vector search (mock)
    pois = vector_search.search_pois(request.destination, request.interests)
    
    # Step 2: Rank POIs
    ranked_pois = ranking_engine.rank_pois(pois, request.interests)
    
    # Step 3: Route optimization
    daily_pois = route_optimizer.optimize_route(ranked_pois, request.days)
    
    # Step 4: Format response
    days_data = []
    for day_idx, day_pois in enumerate(daily_pois):
        activities = []
        for poi in day_pois:
            activity = {
                'time': f"{9 + len(activities):02d}:00",
                'duration': '1 hour',
                'name': poi.get('name', 'Activity'),
                'description': poi.get('description', ''),
                'location': request.destination,
                'category': poi.get('category', 'activity'),
                'poi_id': poi.get('id'),
                'is_meal': False,
                'is_experience': False
            }
            activities.append(activity)
        
        day_data = {
            'day': day_idx + 1,
            'title': f'Day {day_idx + 1}: Exploring {request.destination}',
            'theme': f'{request.traveler_type.title()} Adventure',
            'activities': activities
        }
        days_data.append(day_data)
    
    return ItineraryResponse(
        destination=request.destination,
        days=request.days,
        traveler_type=request.traveler_type,
        interests=request.interests,
        itinerary_id=f"v14_itinerary_{int(time.time())}_{hash(request.destination)}",
        generated_at=datetime.now().isoformat(),
        processing_time=0.0,  # Will be set by caller
        cache_hit=False,
        days_data=days_data,
        llm_enhanced=False  # Will be set by background task
    )

# Health check
@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "version": "14.0.0-simplified",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "cache": "connected",
            "vector_index": "loaded",
            "mock_mode": True
        }
    }

# Metrics endpoint
@app.get("/metrics")
async def get_metrics():
    """Get performance metrics."""
    return {
        "version": "14.0.0-simplified",
        "timestamp": datetime.now().isoformat(),
        "performance": {
            "cache_enabled": True,
            "vector_search_enabled": True,
            "async_llm_enabled": True,
            "mock_mode": True
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
