"""
V9.6 Persistent OSM Cache with TTL
Reduces Overpass API calls and improves performance significantly.
"""

import json
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, List

CACHE_DIR = Path("cache/osm")
CACHE_TTL_HOURS = 24  # Cache expires after 24 hours

def ensure_cache_dir():
    """Ensure cache directory exists."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

def get_cache_path(city: str) -> Path:
    """Convert city name to cache file path."""
    safe_name = city.lower().replace(' ', '_').replace('/', '_').replace('\\', '_')
    return CACHE_DIR / f"{safe_name}.json"

def load_osm_cache(city: str) -> Optional[Dict]:
    """
    Load cached OSM data if exists and not expired.
    
    Args:
        city: City name to load cache for
        
    Returns:
        Dict with POI data or None if cache miss/expired
    """
    cache_path = get_cache_path(city)
    
    if not cache_path.exists():
        return None
    
    try:
        with open(cache_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
            # Check if cache has required structure
            if 'fetched_at' not in data or 'pois' not in data:
                print(f"⚠️ Invalid cache structure for {city}, removing")
                cache_path.unlink()
                return None
            
            # Check if cache expired (using UTC timestamps)
            from datetime import datetime, timezone
            try:
                fetched_at = datetime.fromisoformat(data['fetched_at'])
                if fetched_at.tzinfo is None:
                    fetched_at = fetched_at.replace(tzinfo=timezone.utc)
                
                file_age = datetime.now(timezone.utc) - fetched_at
            except (ValueError, TypeError):
                print(f"⚠️ Invalid timestamp in cache for {city}, removing")
                cache_path.unlink()
                return None
            
            if file_age.total_seconds() > (CACHE_TTL_HOURS * 3600):
                print(f"💾 OSM cache expired for {city} (age: {file_age})")
                return None
            
            print(f"💾 OSM cache HIT: {city} (age: {file_age})")
            return data
            
    except Exception as e:
        print(f"⚠️ OSM cache read error for {city}: {e}")
        # Remove corrupted cache file
        try:
            cache_path.unlink()
        except:
            pass
        return None

def save_osm_cache(city: str, data: Dict) -> None:
    """
    Save OSM data to disk cache.
    
    Args:
        city: City name
        data: Dictionary with POI data and metadata
    """
    try:
        ensure_cache_dir()
        cache_path = get_cache_path(city)
        
        cache_data = {
            'city': city,
            'fetched_at': datetime.now().isoformat(),
            'pois': data.get('pois', []),
            'metadata': {
                'count': len(data.get('pois', [])),
                'source': 'overpass_api',
                'version': 'v9.6'
            }
        }
        
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 OSM cache SAVED: {city} ({len(cache_data['pois'])} POIs)")
        
    except Exception as e:
        print(f"⚠️ OSM cache write error for {city}: {e}")

def load_pois_from_cache(city: str) -> Optional[List[Dict]]:
    """
    Convenience function to load just POIs from cache.
    
    Args:
        city: City name
        
    Returns:
        List of POI dictionaries or None
    """
    cache_data = load_osm_cache(city)
    if cache_data:
        return cache_data.get('pois', [])
    return None

def save_pois_to_cache(city: str, pois: List[Dict]) -> None:
    """
    Convenience function to save just POIs to cache.
    
    Args:
        city: City name
        pois: List of POI dictionaries
    """
    data = {'pois': pois}
    save_osm_cache(city, data)

def clear_cache(city: Optional[str] = None) -> None:
    """
    Clear cache for specific city or all cities.
    
    Args:
        city: City name to clear, or None to clear all
    """
    if city:
        cache_path = get_cache_path(city)
        if cache_path.exists():
            cache_path.unlink()
            print(f"🗑️ Cleared cache for {city}")
    else:
        ensure_cache_dir()
        cleared_count = 0
        for cache_file in CACHE_DIR.glob("*.json"):
            cache_file.unlink()
            cleared_count += 1
        print(f"🗑️ Cleared all OSM cache ({cleared_count} files)")

def get_cache_stats() -> Dict:
    """
    Get cache statistics.
    
    Returns:
        Dictionary with cache statistics
    """
    ensure_cache_dir()
    
    cache_files = list(CACHE_DIR.glob("*.json"))
    total_size = sum(f.stat().st_size for f in cache_files)
    
    expired_count = 0
    valid_count = 0
    
    for cache_file in cache_files:
        file_age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
        if file_age > timedelta(hours=CACHE_TTL_HOURS):
            expired_count += 1
        else:
            valid_count += 1
    
    return {
        'total_files': len(cache_files),
        'valid_files': valid_count,
        'expired_files': expired_count,
        'total_size_mb': total_size / (1024 * 1024),
        'cache_dir': str(CACHE_DIR),
        'ttl_hours': CACHE_TTL_HOURS
    }

def cleanup_expired_cache() -> None:
    """Remove all expired cache files."""
    ensure_cache_dir()
    
    expired_files = []
    for cache_file in CACHE_DIR.glob("*.json"):
        file_age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
        if file_age > timedelta(hours=CACHE_TTL_HOURS):
            expired_files.append(cache_file)
    
    for cache_file in expired_files:
        cache_file.unlink()
    
    if expired_files:
        print(f"🗑️ Cleaned up {len(expired_files)} expired cache files")
    else:
        print("✅ No expired cache files to clean")

def list_cached_cities() -> List[str]:
    """
    Get list of all cached cities.
    
    Returns:
        List of city names with valid cache
    """
    ensure_cache_dir()
    cities = []
    
    for cache_file in CACHE_DIR.glob("*.json"):
        file_age = datetime.now() - datetime.fromtimestamp(cache_file.stat().st_mtime)
        if file_age <= timedelta(hours=CACHE_TTL_HOURS):
            # Extract city name from filename
            city_name = cache_file.stem.replace('_', ' ').title()
            cities.append(city_name)
    
    return sorted(cities)

# Cache warming function
def warm_cache(cities: List[str]) -> None:
    """
    Pre-load cache for popular cities (call during startup).
    
    Args:
        cities: List of city names to warm cache for
    """
    print(f"🔥 Warming cache for {len(cities)} cities...")
    
    for city in cities:
        if not load_osm_cache(city):
            print(f"  📥 Cache miss for {city}, will fetch on first request")
        else:
            print(f"  ✅ Cache hit for {city}")
    
    print("🔥 Cache warming complete")
