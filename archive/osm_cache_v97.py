"""
V9.7 OSM Cache Layer
Improved caching with 7-day expiration policy.
"""

import json
import os
import time
from typing import Dict, List, Optional
from pathlib import Path

# Cache directory
CACHE_DIR = Path("cache/osm")
CACHE_EXPIRY_DAYS = 7

def ensure_cache_dir():
    """Ensure cache directory exists."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

def get_cache_file_path(city: str) -> Path:
    """Get cache file path for a city."""
    # Sanitize city name for file system
    safe_city = "".join(c for c in city if c.isalnum() or c in (' ', '-', '_')).rstrip()
    safe_city = safe_city.replace(' ', '_').lower()
    return CACHE_DIR / f"{safe_city}.json"

def is_cache_valid(cache_file: Path) -> bool:
    """Check if cache file exists and is not expired."""
    if not cache_file.exists():
        return False
    
    # Check file age
    file_age = time.time() - cache_file.stat().st_mtime
    max_age = CACHE_EXPIRY_DAYS * 24 * 60 * 60  # Convert days to seconds
    
    return file_age < max_age

def load_cached_osm_data(city: str) -> Optional[Dict]:
    """
    Load cached OSM data for a city.
    
    Args:
        city: City name
        
    Returns:
        Cached OSM data or None if not available/expired
    """
    ensure_cache_dir()
    cache_file = get_cache_file_path(city)
    
    if not is_cache_valid(cache_file):
        return None
    
    try:
        with open(cache_file, 'r', encoding='utf-8') as f:
            cached_data = json.load(f)
        
        # Add cache metadata
        cached_data['_cache_info'] = {
            'source': 'cache',
            'cached_at': cache_file.stat().st_mtime,
            'age_days': (time.time() - cache_file.stat().st_mtime) / (24 * 60 * 60),
            'file_path': str(cache_file)
        }
        
        print(f"💾 OSM cache HIT: {city} (age: {cached_data['_cache_info']['age_days']:.1f} days)")
        return cached_data
        
    except (json.JSONDecodeError, IOError) as e:
        print(f"⚠️ Cache read error for {city}: {e}")
        return None

def save_cached_osm_data(city: str, data: Dict) -> None:
    """
    Save OSM data to cache.
    
    Args:
        city: City name
        data: OSM data to cache
    """
    ensure_cache_dir()
    cache_file = get_cache_file_path(city)
    
    try:
        # Remove cache metadata if present
        data_to_save = data.copy()
        if '_cache_info' in data_to_save:
            del data_to_save['_cache_info']
        
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(data_to_save, f, indent=2, ensure_ascii=False)
        
        print(f"💾 OSM cache SAVED: {city} → {cache_file}")
        
    except (IOError, TypeError) as e:
        print(f"⚠️ Cache write error for {city}: {e}")

def clear_cache_for_city(city: str) -> bool:
    """
    Clear cache for a specific city.
    
    Args:
        city: City name
        
    Returns:
        True if cache was cleared, False if no cache existed
    """
    ensure_cache_dir()
    cache_file = get_cache_file_path(city)
    
    if cache_file.exists():
        try:
            cache_file.unlink()
            print(f"🗑️ Cache cleared for {city}")
            return True
        except OSError as e:
            print(f"⚠️ Error clearing cache for {city}: {e}")
            return False
    else:
        print(f"ℹ️ No cache to clear for {city}")
        return False

def clear_all_cache() -> int:
    """
    Clear all OSM cache files.
    
    Returns:
        Number of cache files cleared
    """
    ensure_cache_dir()
    cleared_count = 0
    
    try:
        for cache_file in CACHE_DIR.glob("*.json"):
            cache_file.unlink()
            cleared_count += 1
        
        print(f"🗑️ Cleared {cleared_count} cache files")
        return cleared_count
        
    except OSError as e:
        print(f"⚠️ Error clearing cache: {e}")
        return 0

def get_cache_stats() -> Dict:
    """
    Get cache statistics.
    
    Returns:
        Cache statistics dictionary
    """
    ensure_cache_dir()
    
    cache_files = list(CACHE_DIR.glob("*.json"))
    total_size = sum(f.stat().st_size for f in cache_files)
    
    valid_caches = 0
    expired_caches = 0
    
    for cache_file in cache_files:
        if is_cache_valid(cache_file):
            valid_caches += 1
        else:
            expired_caches += 1
    
    return {
        'total_files': len(cache_files),
        'valid_caches': valid_caches,
        'expired_caches': expired_caches,
        'total_size_mb': total_size / (1024 * 1024),
        'cache_dir': str(CACHE_DIR),
        'expiry_days': CACHE_EXPIRY_DAYS
    }

def cleanup_expired_cache() -> int:
    """
    Clean up expired cache files.
    
    Returns:
        Number of expired files removed
    """
    ensure_cache_dir()
    
    expired_count = 0
    for cache_file in CACHE_DIR.glob("*.json"):
        if not is_cache_valid(cache_file):
            try:
                cache_file.unlink()
                expired_count += 1
            except OSError as e:
                print(f"⚠️ Error removing expired cache {cache_file}: {e}")
    
    if expired_count > 0:
        print(f"🗑️ Cleaned up {expired_count} expired cache files")
    
    return expired_count
