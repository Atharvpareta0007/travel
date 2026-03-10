"""
V9.2.1 Resilience Layer
Hardened infrastructure with caching, retry logic, and fallback mechanisms
"""

import json
import time
import random
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Cache files
GEO_CACHE_FILE = Path("geo_cache.json")
OSM_CACHE_FILE = Path("osm_cache.json")

# Overpass endpoint rotation
OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter", 
    "https://z.overpass-api.de/api/interpreter",
    "https://overpass.openstreetmap.ru/api/interpreter"
]

# V9.6: Enhanced timeout protection
MAX_RETRY_PER_ENDPOINT = 1
ENDPOINT_TIMEOUT = 20  # Reduced from 25
MAX_FETCH_TIME = 30  # Global fetch timeout

class ResilientGeoClient:
    """Resilient geographic data client with caching and retry logic."""
    
    def __init__(self):
        self.geo_cache = self._load_cache(GEO_CACHE_FILE)
        self.osm_cache = self._load_cache(OSM_CACHE_FILE)
        self.session = self._create_resilient_session()
        self.endpoint_cooldowns = {}
        
    def _load_cache(self, cache_file: Path) -> Dict:
        """Load cache from file."""
        try:
            if cache_file.exists():
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"⚠️ Cache load failed: {e}")
        return {}
    
    def _save_cache(self, cache_file: Path, cache_data: Dict):
        """Save cache to file."""
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Cache save failed: {e}")
    
    def _create_resilient_session(self) -> requests.Session:
        """Create HTTP session with retry strategy."""
        session = requests.Session()
        
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET", "POST"]
        )
        
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session
    
    def _get_cache_key(self, query: str, params: Dict = None) -> str:
        """Generate cache key."""
        import hashlib
        key_data = f"{query}_{str(params or {})}"
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def call_nominatim(self, query: str) -> Optional[Dict]:
        """Call Nominatim with caching and resilience."""
        cache_key = f"nominatim_{self._get_cache_key(query)}"
        
        # Check cache
        if cache_key in self.geo_cache:
            cached_data = self.geo_cache[cache_key]
            if time.time() - cached_data["timestamp"] < 86400:  # 24h cache
                print("=== RESILIENCE LAYER ===")
                print("Nominatim: cache_hit")
                print("========================")
                return cached_data["data"]
        
        # Make live call with proper headers
        try:
            headers = {
                'User-Agent': 'TravelIntelligence/1.0 (geographic data access)',
                'Accept': 'application/json',
                'Accept-Language': 'en-US,en;q=0.9'
            }
            
            params = {
                "q": query,
                "format": "json",
                "limit": 1,
                "addressdetails": 1,
                "extratags": 1
            }
            
            response = self.session.get(
                "https://nominatim.openstreetmap.org/search",
                params=params,
                headers=headers,
                timeout=10
            )
            response.raise_for_status()
            
            data = response.json()
            
            if data:
                # Cache the result
                self.geo_cache[cache_key] = {
                    "data": data[0],
                    "timestamp": time.time()
                }
                self._save_cache(GEO_CACHE_FILE, self.geo_cache)
                
                print("=== RESILIENCE LAYER ===")
                print("Nominatim: live_call")
                print("========================")
                
                return data[0]
            
        except Exception as e:
            print(f"❌ Nominatim failed: {e}")
        
        return None
    
    def overpass_request_handler(self, query: str, max_retries: int = 1) -> List[Dict]:
        """Call Overpass with aggressive performance controls and cooldown logic."""
        start_time = time.time()
        cache_key = f"overpass_{self._get_cache_key(query)}"
        
        # Check cache
        if cache_key in self.osm_cache:
            cached_data = self.osm_cache[cache_key]
            if time.time() - cached_data["timestamp"] < 3600:  # 1h cache
                print("=== RESILIENCE LAYER ===")
                print("Overpass: cache_hit")
                print("======================")
                return cached_data["data"]
        
        rate_limit_failures = 0
        
        # V9.6: Global fetch timeout protection
        if time.time() - start_time > MAX_FETCH_TIME:
            print("⏱️ GLOBAL TIMEOUT: Fetch exceeded maximum time")
            return []
        
        # Aggressive endpoint rotation with hard timeout
        for endpoint_idx, endpoint in enumerate(OVERPASS_ENDPOINTS):
            # Check global timeout
            if time.time() - start_time > MAX_FETCH_TIME:
                print("⏱️ GLOBAL TIMEOUT: Aborting endpoint rotation")
                break
                
            if endpoint in self.endpoint_cooldowns and time.time() < self.endpoint_cooldowns[endpoint]:
                print(f"⏭️ Skipping {endpoint} (in cooldown)")
                continue
            
            print(f"=== RESILIENCE LAYER ===")
            print(f"Trying endpoint {endpoint_idx + 1}/{len(OVERPASS_ENDPOINTS)}: {endpoint}")
            print("======================")
            
            try:
                headers = {
                    'User-Agent': 'TravelIntelligence/1.0 (OSM data access)',
                    'Accept': 'application/json',
                    'Content-Type': 'application/x-www-form-urlencoded'
                }
                
                # V9.6: Reduced timeout with immediate failure
                response = self.session.post(
                    endpoint,
                    data=query,
                    headers=headers,
                    timeout=ENDPOINT_TIMEOUT  # Reduced timeout
                )
                
                if response.status_code == 429:
                    self.endpoint_cooldowns[endpoint] = time.time() + 300
                    rate_limit_failures += 1
                    print(f"⚠️ Endpoint {endpoint} returned 429, adding to cooldown")
                    if rate_limit_failures >= 2:
                        print("⚡ FAIL FAST: 2 endpoints returned 429. Aborting early.")
                        return []
                    continue
                response.raise_for_status()
                
                data = response.json()
                elements = data.get("elements", [])
                
                # V9.6: Hard cap elements to prevent timeouts
                if len(elements) > 1500:
                    elements = elements[:1500]
                    print(f"⚡ ELEMENT CAP: Limited to 1500 elements")
                
                if elements:
                    # Cache the result
                    self.osm_cache[cache_key] = {
                        "data": elements,
                        "timestamp": time.time()
                    }
                    self._save_cache(OSM_CACHE_FILE, self.osm_cache)
                    
                    elapsed = time.time() - start_time
                    print(f"=== RESILIENCE LAYER ===")
                    print(f"Overpass endpoint used: {endpoint}")
                    print(f"Elements found: {len(elements)}")
                    print(f"Response time: {elapsed:.2f}s")
                    print("======================")
                    
                    return elements
                else:
                    print(f"No elements found on {endpoint}, trying next...")
                    break  # Move to next endpoint
                        
            except requests.exceptions.HTTPError as e:
                # Catch 429 if the retry somehow raised it (though we removed 429 from retry list)
                if hasattr(e, 'response') and e.response.status_code == 429:
                    self.endpoint_cooldowns[endpoint] = time.time() + 300
                    rate_limit_failures += 1
                    print(f"⚠️ Endpoint {endpoint} returned 429, adding to cooldown")
                    if rate_limit_failures >= 2:
                        print("⚡ FAIL FAST: 2 endpoints returned 429. Aborting early.")
                        return []
                    continue
                print(f"❌ Endpoint {endpoint} failed HTTPError: {e}")
                continue
            except Exception as e:
                print(f"❌ Endpoint {endpoint} failed: {e}")
                if "timeout" in str(e).lower() or f"{ENDPOINT_TIMEOUT} seconds" in str(e):
                    print("⏱️ Timeout detected, moving to next endpoint immediately")
                    break  # No retry on timeout
                continue  # Try next endpoint
        
        print("❌ All Overpass endpoints failed or timed out")
        return []
        
    def call_overpass(self, query: str, max_retries: int = 1) -> List[Dict]:
        """Call Overpass wrapper for legacy usage."""
        return self.overpass_request_handler(query, max_retries)
    
    def fallback_country_detection(self, query: str) -> Dict:
        """Fallback country/state detection using heuristics."""
        print(f"🔄 Using fallback detection for: {query}")
        
        # Simple heuristics for common places
        country_keywords = {
            'france': {'type': 'country', 'area_km2': 643801, 'center': (46.2276, 2.2137)},
            'japan': {'type': 'country', 'area_km2': 377975, 'center': (36.2048, 138.2529)},
            'india': {'type': 'country', 'area_km2': 3287263, 'center': (20.5937, 78.9629)},
            'usa': {'type': 'country', 'area_km2': 9833517, 'center': (37.0902, -95.7129)},
            'germany': {'type': 'country', 'area_km2': 357022, 'center': (51.1657, 10.4515)},
        }
        
        state_keywords = {
            'rajasthan': {'type': 'region', 'area_km2': 342239, 'center': (27.0238, 74.2179)},
            'california': {'type': 'region', 'area_km2': 423970, 'center': (36.7783, -119.4179)},
            'goa': {'type': 'region', 'area_km2': 3902, 'center': (15.2993, 74.1240)},
            'bavaria': {'type': 'region', 'area_km2': 70550, 'center': (48.7904, 11.4979)},
        }
        
        city_keywords = {
            'paris': {'type': 'city', 'area_km2': 105, 'center': (48.8566, 2.3522)},
            'tokyo': {'type': 'city', 'area_km2': 2194, 'center': (35.6762, 139.6503)},
            'new york': {'type': 'city', 'area_km2': 783, 'center': (40.7128, -74.0060)},
            'varanasi': {'type': 'city', 'area_km2': 112, 'center': (25.3176, 82.9739)},
            'jaipur': {'type': 'city', 'area_km2': 467, 'center': (26.9124, 75.7873)},
            'jaisalmer': {'type': 'city', 'area_km2': 25, 'center': (26.9157, 70.9237)},
            'manali': {'type': 'city', 'area_km2': 35, 'center': (32.2399, 77.1887)},
        }
        
        query_lower = query.lower()
        
        # Check all keyword sets
        for keywords in [country_keywords, state_keywords, city_keywords]:
            for keyword, data in keywords.items():
                if keyword in query_lower:
                    return {
                        "display_name": keyword.title(),
                        "type": data["type"],
                        "area_km2": data["area_km2"],
                        "center": data["center"],
                        "fallback": True
                    }
        
        # Default fallback
        return {
            "display_name": query,
            "type": "city",
            "area_km2": 100,
            "center": (25.0, 82.0),
            "fallback": True
        }

# Global resilient client instance
_resilient_client = ResilientGeoClient()

def get_resilient_nominatim(query: str) -> Optional[Dict]:
    """Get Nominatim data with resilience."""
    return _resilient_client.call_nominatim(query)

def get_resilient_overpass(query: str) -> List[Dict]:
    """Get Overpass data with resilience."""
    return _resilient_client.call_overpass(query)

def get_fallback_geodata(query: str) -> Dict:
    """Get fallback geodata."""
    return _resilient_client.fallback_country_detection(query)

def clear_caches():
    """Clear all caches."""
    global _resilient_client
    _resilient_client.geo_cache.clear()
    _resilient_client.osm_cache.clear()
    
    if GEO_CACHE_FILE.exists():
        GEO_CACHE_FILE.unlink()
    if OSM_CACHE_FILE.exists():
        OSM_CACHE_FILE.unlink()
    
    print("🗑️ All caches cleared")

# Test function
def test_resilience():
    """Test resilience layer."""
    
    print("🧪 Testing V9.2.1 Resilience Layer")
    print("=" * 50)
    
    # Test Nominatim with cache
    print("1. Testing Nominatim with cache...")
    result1 = get_resilient_nominatim("Paris")
    result2 = get_resilient_nominatim("Paris")  # Should hit cache
    
    # Test fallback
    print("2. Testing fallback detection...")
    fallback = get_fallback_geodata("UnknownPlace123")
    
    # Test Overpass
    print("3. Testing Overpass...")
    query = """
    [out:json][timeout:30];
    node["tourism"="attraction"](48.8,2.3,48.9,2.4);
    out meta;
    """
    overpass_result = get_resilient_overpass(query)
    
    print(f"✅ Nominatim: {'success' if result1 else 'failed'}")
    print(f"✅ Cache hit: {'success' if result2 else 'failed'}")
    print(f"✅ Fallback: {fallback['type']}")
    print(f"✅ Overpass: {len(overpass_result)} elements")

if __name__ == "__main__":
    test_resilience()
