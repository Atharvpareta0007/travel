"""
V9.6 OSM Cache Layer - Reduces Overpass API calls and improves performance.
"""

import json
import os
import time
from pathlib import Path
from typing import List, Dict, Optional

# Cache directory
CACHE_DIR = Path("cache/osm")
CACHE_TTL = 24 * 60 * 60  # 24 hours in seconds

def ensure_cache_dir():
    """Ensure cache directory exists."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

def get_cache_key(query: str, radius_km: float, query_version: str = "v1") -> str:
    """Generate cache key for OSM query."""
    # Clean query name for filesystem
    clean_query = query.replace(" ", "_").replace("/", "_").replace("\\", "_")
    return f"{clean_query}_{radius_km}km_{query_version}.json"

def load_osm_cache(query: str, radius_km: float, query_version: str = "v1") -> Optional[List[Dict]]:
    """Load POIs from OSM cache if available and not expired."""
    
    ensure_cache_dir()
    cache_key = get_cache_key(query, radius_km, query_version)
    cache_path = CACHE_DIR / cache_key
    
    if not cache_path.exists():
        return None
    
    try:
        with open(cache_path, 'r', encoding='utf-8') as f:
            cache_data = json.load(f)
        
        # Check if cache is expired
        cache_time = cache_data.get("timestamp", 0)
        if time.time() - cache_time > CACHE_TTL:
            print(f"🗑️ OSM cache expired for {query}")
            cache_path.unlink()  # Remove expired cache
            return None
        
        pois = cache_data.get("pois", [])
        print(f"💾 OSM cache hit: {query} - {len(pois)} POIs")
        return pois
        
    except Exception as e:
        print(f"❌ Failed to load OSM cache: {e}")
        # Remove corrupted cache file
        try:
            cache_path.unlink()
        except:
            pass
        return None

def save_osm_cache(query: str, radius_km: float, pois: List[Dict], query_version: str = "v1") -> None:
    """Save POIs to OSM cache."""
    
    ensure_cache_dir()
    cache_key = get_cache_key(query, radius_km, query_version)
    cache_path = CACHE_DIR / cache_key
    
    try:
        cache_data = {
            "timestamp": time.time(),
            "query": query,
            "radius_km": radius_km,
            "pois": pois
        }
        
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(cache_data, f, ensure_ascii=False, indent=2)
        
        print(f"💾 OSM cache saved: {query} - {len(pois)} POIs")
        
    except Exception as e:
        print(f"❌ Failed to save OSM cache: {e}")

def clear_osm_cache() -> None:
    """Clear all OSM cache files."""
    
    ensure_cache_dir()
    
    try:
        for cache_file in CACHE_DIR.glob("*.json"):
            cache_file.unlink()
        print(f"🗑️ OSM cache cleared")
        
    except Exception as e:
        print(f"❌ Failed to clear OSM cache: {e}")

def get_cache_stats() -> Dict:
    """Get OSM cache statistics."""
    
    ensure_cache_dir()
    
    try:
        cache_files = list(CACHE_DIR.glob("*.json"))
        total_size = sum(f.stat().st_size for f in cache_files)
        
        return {
            "cache_files": len(cache_files),
            "total_size_mb": total_size / (1024 * 1024),
            "cache_dir": str(CACHE_DIR)
        }
        
    except Exception as e:
        print(f"❌ Failed to get cache stats: {e}")
        return {"cache_files": 0, "total_size_mb": 0, "cache_dir": str(CACHE_DIR)}
