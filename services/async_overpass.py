"""
V9.6 Async Overpass Client - Non-blocking HTTP requests for better performance.
"""

import aiohttp
import asyncio
from typing import List, Dict, Tuple, Optional
import time

class AsyncOverpassClient:
    """Async client for Overpass API with better performance."""
    
    def __init__(self, timeout: int = 30):
        self.timeout = aiohttp.ClientTimeout(total=timeout)
        self.endpoints = [
            "https://overpass-api.de/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter",
            "https://z.overpass-api.de/api/interpreter",
            "https://overpass.openstreetmap.ru/api/interpreter"
        ]
    
    async def fetch_pois(self, city: str, lat: float, lon: float, radius_km: float) -> List[Dict]:
        """
        Async POI fetching - much faster for concurrent requests.
        
        Args:
            city: City name for logging
            lat: Latitude
            lon: Longitude
            radius_km: Search radius in kilometers
            
        Returns:
            List of POI dictionaries
        """
        query = self._build_query(lat, lon, radius_km)
        
        for i, endpoint in enumerate(self.endpoints):
            try:
                async with aiohttp.ClientSession(timeout=self.timeout) as session:
                    async with session.post(
                        endpoint,
                        data=query,
                        headers={
                            'User-Agent': 'TravelIntelligence/1.0 (OSM data access)',
                            'Content-Type': 'application/x-www-form-urlencoded'
                        }
                    ) as response:
                        
                        if response.status == 200:
                            data = await response.json()
                            pois = data.get('elements', [])
                            
                            print(f"🌐 Async fetched {len(pois)} POIs for {city} from endpoint {i+1}")
                            return pois
                        elif response.status == 429:
                            print(f"⚠️ Rate limited on endpoint {i+1}, trying next...")
                            continue
                        else:
                            print(f"❌ Endpoint {i+1} returned status {response.status}")
                            continue
                            
            except asyncio.TimeoutError:
                print(f"⏱️ Timeout on endpoint {i+1}, trying next...")
                continue
            except Exception as e:
                print(f"❌ Error on endpoint {i+1}: {e}")
                continue
        
        print(f"❌ All endpoints failed for {city}")
        return []
    
    async def fetch_multiple_cities(self, cities: List[Tuple[str, float, float, float]]) -> Dict[str, List[Dict]]:
        """
        Fetch POIs for multiple cities in parallel.
        
        Args:
            cities: List of (city_name, lat, lon, radius) tuples
            
        Returns:
            Dictionary mapping city names to POI lists
        """
        print(f"🌐 Fetching {len(cities)} cities concurrently...")
        start_time = time.time()
        
        # Create tasks for all cities
        tasks = [
            self.fetch_pois(city, lat, lon, radius)
            for city, lat, lon, radius in cities
        ]
        
        # Execute all tasks concurrently
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Build results dictionary
        city_results = {}
        for i, result in enumerate(results):
            city_name = cities[i][0]
            if isinstance(result, Exception):
                print(f"❌ Failed to fetch {city_name}: {result}")
                city_results[city_name] = []
            else:
                city_results[city_name] = result
        
        elapsed = time.time() - start_time
        total_pois = sum(len(pois) for pois in city_results.values())
        
        print(f"🌐 Concurrent fetch complete: {total_pois} POIs in {elapsed:.2f}s")
        
        return city_results
    
    def _build_query(self, lat: float, lon: float, radius_km: float) -> str:
        """Build Overpass query for POI fetching."""
        
        # Convert radius to bounding box
        lat_delta = radius_km / 111.0
        lon_delta = radius_km / (111.0 * abs(lat))
        
        bbox = f"{lat - lat_delta},{lon - lon_delta},{lat + lat_delta},{lon + lon_delta}"
        
        query = f"""
        [out:json][timeout:25];
        (
          node["tourism"]({bbox});
          node["historic"]({bbox});
          node["amenity"~"place_of_worship|fountain|monument"]({bbox});
          node["natural"]({bbox});
          node["leisure"~"park|garden"]({bbox});
          way["tourism"]({bbox});
          relation["tourism"]({bbox});
        );
        out geom;
        """
        
        return query

# Global async client instance
async_client = AsyncOverpassClient()

async def fetch_pois_async(city: str, lat: float, lon: float, radius_km: float) -> List[Dict]:
    """
    Convenience function for async POI fetching.
    
    Args:
        city: City name
        lat: Latitude
        lon: Longitude
        radius_km: Search radius
        
    Returns:
        List of POI dictionaries
    """
    return await async_client.fetch_pois(city, lat, lon, radius_km)

async def fetch_multiple_cities_async(cities: List[Tuple[str, float, float, float]]) -> Dict[str, List[Dict]]:
    """
    Convenience function for concurrent multi-city fetching.
    
    Args:
        cities: List of (city_name, lat, lon, radius) tuples
        
    Returns:
        Dictionary mapping city names to POI lists
    """
    return await async_client.fetch_multiple_cities(cities)

# Synchronous wrapper for compatibility with existing code
def fetch_pois_sync(city: str, lat: float, lon: float, radius_km: float) -> List[Dict]:
    """
    Synchronous wrapper for async POI fetching.
    
    Args:
        city: City name
        lat: Latitude
        lon: Longitude
        radius_km: Search radius
        
    Returns:
        List of POI dictionaries
    """
    try:
        # Run async function in event loop
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # If already in event loop, create new one
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as executor:
                future = executor.submit(asyncio.run, fetch_pois_async(city, lat, lon, radius_km))
                return future.result()
        else:
            return asyncio.run(fetch_pois_async(city, lat, lon, radius_km))
    except Exception as e:
        print(f"❌ Async fetch failed for {city}: {e}")
        return []

# Performance comparison function
async def benchmark_async_vs_sync(cities: List[Tuple[str, float, float, float]]) -> Dict:
    """
    Benchmark async vs sync performance.
    
    Args:
        cities: List of cities to test
        
    Returns:
        Performance comparison results
    """
    print("🏁 Starting performance benchmark...")
    
    # Test async
    start_time = time.time()
    async_results = await fetch_multiple_cities_async(cities)
    async_time = time.time() - start_time
    
    # Test sync (simplified)
    start_time = time.time()
    sync_results = {}
    for city, lat, lon, radius in cities:
        sync_results[city] = fetch_pois_sync(city, lat, lon, radius)
    sync_time = time.time() - start_time
    
    return {
        'cities_tested': len(cities),
        'async_time': async_time,
        'sync_time': sync_time,
        'speedup': sync_time / async_time if async_time > 0 else 0,
        'async_pois': sum(len(pois) for pois in async_results.values()),
        'sync_pois': sum(len(pois) for pois in sync_results.values()),
        'recommendation': 'async' if async_time < sync_time else 'sync'
    }
