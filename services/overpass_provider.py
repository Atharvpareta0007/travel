"""
OpenStreetMap Overpass API Provider

Fetches structured tourism and historic POIs directly from OSM.
Replaces unstructured Google SERP scraping.
Caches results locally for 30 days to ensure offline capability
and respect Overpass API rate limits.
"""

import json
import time
import sqlite3
import logging
import asyncio
import aiohttp
from typing import List, Dict, Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
DB_PATH = "hospitality_dataset.db"
CACHE_TTL_DAYS = 30

def _ensure_overpass_cache(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS overpass_cache (
            city TEXT PRIMARY KEY,
            results_json TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def _get_cached_overpass(city: str, db_path: str = DB_PATH) -> Optional[List[Dict]]:
    _ensure_overpass_cache(db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT results_json, last_updated FROM overpass_cache WHERE city = ? COLLATE NOCASE", (city,)).fetchone()
    conn.close()
    
    if not row:
        return None
        
    try:
        updated = datetime.fromisoformat(row["last_updated"])
        if datetime.utcnow() - updated > timedelta(days=CACHE_TTL_DAYS):
            return None # Stale
        return json.loads(row["results_json"])
    except Exception:
        return None

def _save_overpass_cache(city: str, results: List[Dict], db_path: str = DB_PATH):
    _ensure_overpass_cache(db_path)
    conn = sqlite3.connect(db_path)
    now = datetime.utcnow().isoformat()
    conn.execute("""
        INSERT OR REPLACE INTO overpass_cache (city, results_json, last_updated)
        VALUES (?, ?, ?)
    """, (city, json.dumps(results, ensure_ascii=False), now))
    conn.commit()
    conn.close()


def build_overpass_query(city: str) -> str:
    # Legacy fallback query
    return f"""
    [out:json][timeout:25];
    area[name="{city}"]->.searchArea;
    (
      node["tourism"](area.searchArea);
      way["tourism"](area.searchArea);
      relation["tourism"](area.searchArea);
      node["historic"](area.searchArea);
      way["historic"](area.searchArea);
      relation["historic"](area.searchArea);
      node["amenity"="place_of_worship"](area.searchArea);
      way["amenity"="place_of_worship"](area.searchArea);
      node["leisure"~"park|garden|nature_reserve|zoo|aquarium"](area.searchArea);
      way["leisure"~"park|garden|nature_reserve|zoo|aquarium"](area.searchArea);
    );
    out center;
    """

def build_overpass_query_by_area(area_id: int) -> str:
    return f"""
    [out:json][timeout:25];
    area({area_id})->.searchArea;
    (
      node["tourism"](area.searchArea);
      way["tourism"](area.searchArea);
      relation["tourism"](area.searchArea);
      node["historic"](area.searchArea);
      way["historic"](area.searchArea);
      relation["historic"](area.searchArea);
      node["amenity"="place_of_worship"](area.searchArea);
      way["amenity"="place_of_worship"](area.searchArea);
      node["leisure"~"park|garden|nature_reserve|zoo|aquarium"](area.searchArea);
      way["leisure"~"park|garden|nature_reserve|zoo|aquarium"](area.searchArea);
    );
    out center;
    """

def build_overpass_query_by_bbox(s: float, n: float, w: float, e: float) -> str:
    return f"""
    [out:json][timeout:25][bbox:{s},{w},{n},{e}];
    (
      node["tourism"];
      way["tourism"];
      relation["tourism"];
      node["historic"];
      way["historic"];
      relation["historic"];
      node["amenity"="place_of_worship"];
      way["amenity"="place_of_worship"];
      node["leisure"~"park|garden|nature_reserve|zoo|aquarium"];
      way["leisure"~"park|garden|nature_reserve|zoo|aquarium"];
    );
    out center;
    """

async def _resolve_city_area(city: str) -> Optional[Dict]:
    url = "https://nominatim.openstreetmap.org/search"
    params = {"q": city, "format": "json", "limit": 1}
    headers = {"User-Agent": "TourismIntelligenceEngine/4.0"}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, headers=headers) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    if data:
                        return data[0]
    except Exception as e:
        logger.warning(f"Nominatim resolution failed for {city}: {e}")
    return None


async def fetch_osm_pois(city: str, db_path: str = DB_PATH) -> List[Dict]:
    """
    Fetch raw OSM POIs for a city using Overpass API.
    Returns structured list of dictionaries with name, lat, lon, tags.
    Checks a local 30-day cache first.
    """
    cached = _get_cached_overpass(city, db_path)
    if cached is not None:
        logger.info(f"Overpass Cache HIT for {city}")
        return cached
        
    logger.info(f"Overpass Cache MISS for {city} - Querying external API")
    
    # Try resolving city via Nominatim
    resolved = await _resolve_city_area(city)
    query = ""
    if resolved:
        osm_type = resolved.get("osm_type")
        osm_id = resolved.get("osm_id")
        
        if osm_type == "relation" and osm_id:
            query = build_overpass_query_by_area(3600000000 + int(osm_id))
        elif osm_type == "way" and osm_id:
            query = build_overpass_query_by_area(2400000000 + int(osm_id))
        elif "boundingbox" in resolved:
            bbox = resolved["boundingbox"] # [south, north, west, east]
            query = build_overpass_query_by_bbox(float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3]))
            
    if not query:
        logger.info(f"Using fallback string-match Overpass query for {city}")
        query = build_overpass_query(city)
        
    headers = {
        "User-Agent": "TourismIntelligenceEngine/4.0",
        "Accept": "application/json"
    }
    
    max_retries = 3
    base_delay = 2.0
    
    data = {}
    for attempt in range(max_retries):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    OVERPASS_URL, data={"data": query}, headers=headers,
                    timeout=aiohttp.ClientTimeout(total=30)
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        break
                    elif resp.status == 429:
                        delay = base_delay * (2 ** attempt)
                        logger.warning(f"Overpass 429 Rate Limit. Retrying {attempt+1}/{max_retries} in {delay}s...")
                        await asyncio.sleep(delay)
                    else:
                        logger.error(f"Overpass API returned {resp.status}")
                        return []
        except Exception as e:
            delay = base_delay * (2 ** attempt)
            logger.warning(f"Overpass request failed: {e}. Retrying {attempt+1}/{max_retries} in {delay}s...")
            if attempt == max_retries - 1:
                return []
            await asyncio.sleep(delay)
    else:
        logger.error("Overpass API max retries exhausted.")
        return []

    import hashlib
    
    elements = data.get("elements", [])
    valid_pois = []
    
    from utils.normalization import normalize_name

    for el in elements:
        tags = el.get("tags", {})
        name = tags.get("name") or tags.get("name:en")
        if not name:
            continue
            
        # Coordinates. "out center" provides center for ways/relations.
        lat = el.get("lat") or el.get("center", {}).get("lat")
        lon = el.get("lon") or el.get("center", {}).get("lon")
        
        if lat and lon:
            raw_name = name.strip()
            
            # Deterministic V4.6 ID Generation
            osm_id = el.get("id")
            osm_type = el.get("type", "node")
            if osm_id:
                poi_id = f"osm_{osm_type}_{osm_id}"
            else:
                # Fallback for manually injected or missing-ID nodes
                hash_input = f"{lat}_{lon}_{raw_name}".encode('utf-8')
                poi_id = hashlib.sha1(hash_input).hexdigest()[:12]

            valid_pois.append({
                "id": poi_id,
                "name": raw_name,
                "raw_name": raw_name,
                "normalized_name": normalize_name(raw_name),
                "lat": lat,
                "lon": lon,
                "tags": tags
            })
            
    # Save to cache
    _save_overpass_cache(city, valid_pois, db_path)
    return valid_pois
