"""
Discovery Engine — SERP-based attraction discovery with OSM resolution and caching.
Uses FREE Google scraping (no paid APIs).

Pipeline:
  1. Check DB Cache (serp_cache) for city (7-day TTL).
  2. If miss/stale → Query Google Search for 6 queries, extract names.
  3. Resolve names via OSM Nominatim.
  4. Apply strict category whitelist/blocklist.
  5. Compute new authority score (serp_frequency^2 * 20 + priority + interest)
  6. Filter score < 60
  7. Return sorted attractions.
"""

import os
import json
import math
import time
import sqlite3
import logging
import asyncio
import aiohttp
from typing import List, Dict, Any, Optional, Set, Tuple
from datetime import datetime, timedelta
from collections import Counter

from services.free_serp_scraper import fetch_google_results

logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "TravelMindAIPro/2.0"

# Cache expiry: 7 days
CACHE_TTL_DAYS = 7


# ════════════════════════════════════════════════════════════════
# CATEGORY WHITELIST / BLOCKLIST
# ════════════════════════════════════════════════════════════════

CATEGORY_WHITELIST = {
    "attraction", "monument", "museum", "temple", "fort", "palace",
    "park", "garden", "market", "bazaar", "shopping_mall", "art_gallery",
    "viewpoint", "nightlife", "waterfall"
}

# Name-level blocklist — reject if place name contains any of these
NAME_BLOCKLIST = {
    "bank", "atm", "sbi", "icici", "hdfc", "pvt ltd", "hospital",
    "school", "college", "factory", "warehouse", "export", "finance"
}

# Category priority scores for authority scoring
CATEGORY_PRIORITY = {
    "monument": 10, "fort": 10, "palace": 10, "museum": 9,
    "temple": 8, "park": 7, "garden": 7, "viewpoint": 7, "waterfall": 7,
    "market": 6, "bazaar": 6, "shopping_mall": 6,
    "art_gallery": 6, "nightlife": 5, "attraction": 5
}

SERP_QUERIES = [
    "Top tourist attractions in {city}",
    "Best heritage sites in {city}",
    "Most famous places in {city}",
    "Must visit places in {city}",
    "Best shopping places in {city}",
    "Best nightlife in {city}"
]

INTEREST_BOOST = {
    "heritage": {"monument", "fort", "palace", "temple"},
    "culture": {"museum", "art_gallery", "monument", "temple"},
    "nature": {"park", "garden", "viewpoint", "waterfall"},
    "food": {"market", "bazaar"},
    "shopping": {"market", "bazaar", "shopping_mall"},
    "nightlife": {"nightlife"},
    "adventure": {"viewpoint", "waterfall", "fort", "park"},
}

# ════════════════════════════════════════════════════════════════
# OSM CATEGORY INFERENCE
# ════════════════════════════════════════════════════════════════

_OSM_MAP = {
    ("tourism", "museum"): "museum",
    ("tourism", "attraction"): "attraction",
    ("tourism", "viewpoint"): "viewpoint",
    ("tourism", "gallery"): "art_gallery",
    ("historic", "monument"): "monument",
    ("historic", "castle"): "fort",
    ("historic", "fort"): "fort",
    ("historic", "temple"): "temple",
    ("amenity", "place_of_worship"): "temple",
    ("amenity", "marketplace"): "market",
    ("leisure", "park"): "park",
    ("leisure", "garden"): "garden",
    ("natural", "waterfall"): "waterfall",
    ("natural", "peak"): "viewpoint",
    ("shop", "mall"): "shopping_mall",
    ("shop", "department_store"): "shopping_mall",
}

def _infer_category(osm_class: str, osm_type: str) -> str:
    cat = _OSM_MAP.get((osm_class, osm_type))
    if cat:
        return cat
    defaults = {
        "tourism": "attraction", "historic": "monument",
        "leisure": "park", "natural": "viewpoint",
    }
    return defaults.get(osm_class, "attraction")

def _is_blocked_name(name: str) -> bool:
    name_lower = name.lower()
    return any(term in name_lower for term in NAME_BLOCKLIST)

def _is_valid_category(category: str) -> bool:
    return category.lower().strip() in CATEGORY_WHITELIST

# ════════════════════════════════════════════════════════════════
# SERP CACHE (DB-backed)
# ════════════════════════════════════════════════════════════════

def _ensure_cache_table(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    # The new spec: city_name TEXT PRIMARY KEY, raw_results JSON, last_updated TIMESTAMP
    conn.execute("""
        CREATE TABLE IF NOT EXISTS serp_cache (
            city_name TEXT PRIMARY KEY,
            raw_results TEXT,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

def _get_cached_results(city: str, db_path: str = DB_PATH) -> Optional[List[str]]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute("""
            SELECT raw_results, last_updated FROM serp_cache
            WHERE city_name = ? COLLATE NOCASE
        """, (city,)).fetchone()
    except sqlite3.OperationalError:
        conn.close()
        return None
        
    conn.close()

    if not row:
        return None

    try:
        cached_at = datetime.fromisoformat(row["last_updated"])
        if datetime.utcnow() - cached_at > timedelta(days=CACHE_TTL_DAYS):
            return None  # stale
    except Exception:
        pass

    try:
        return json.loads(row["raw_results"])
    except Exception:
        return None

def _save_cache(city: str, results: List[str], db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    now = datetime.utcnow().isoformat()
    # Handle schema migration if `serp_cache` already existed with different schema
    try:
        conn.execute("""
            INSERT OR REPLACE INTO serp_cache (city_name, raw_results, last_updated)
            VALUES (?, ?, ?)
        """, (city, json.dumps(results, ensure_ascii=False), now))
        conn.commit()
    except sqlite3.OperationalError as e:
        logger.warning(f"Failed to use new serp_cache schema: {e}")
        # Drop and recreate if schema mismatch
        conn.execute("DROP TABLE IF EXISTS serp_cache")
        conn.commit()
        _ensure_cache_table(db_path)
        conn.execute("""
            INSERT OR REPLACE INTO serp_cache (city_name, raw_results, last_updated)
            VALUES (?, ?, ?)
        """, (city, json.dumps(results, ensure_ascii=False), now))
        conn.commit()
    finally:
        conn.close()

# ════════════════════════════════════════════════════════════════
# OSM RESOLUTION
# ════════════════════════════════════════════════════════════════

async def _resolve_osm(name: str, city: str) -> Optional[Dict]:
    query = f"{name}, {city}"
    headers = {"User-Agent": USER_AGENT}
    params = {"q": query, "format": "json", "limit": 1}
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                NOMINATIM_URL, params=params, headers=headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    return None
                results = await resp.json()
                
        if not results:
            return None
            
        top = results[0]
        lat = float(top.get("lat", 0))
        lon = float(top.get("lon", 0))
        if lat == 0 and lon == 0:
            return None
            
        osm_class = top.get("class", "")
        osm_type = top.get("type", "")
        category = _infer_category(osm_class, osm_type)
        return {
            "name": name, "lat": lat, "lon": lon,
            "category": category, "osm_class": osm_class, "osm_type": osm_type,
        }
    except Exception as e:
        logger.debug(f"OSM resolve failed for '{name}': {e}")
        return None

# ════════════════════════════════════════════════════════════════
# AUTHORITY SCORING
# ════════════════════════════════════════════════════════════════

def compute_authority_scores(
    attractions: List[Dict],
    interests: List[str],
) -> List[Dict]:
    """
    Score = (serp_frequency^2) * 20 + category_priority + interest_match
    Filter out scores < 60
    """
    if not attractions:
        return []

    interest_cats: Set[str] = set()
    for interest in interests:
        interest_cats.update(INTEREST_BOOST.get(interest.lower(), set()))

    valid_attractions = []

    for a in attractions:
        freq = a.get("serp_frequency", 1)
        cat = a.get("category", "attraction")

        cat_prio = CATEGORY_PRIORITY.get(cat, 0)
        interest_match = 10 if cat in interest_cats else 0

        score = (math.pow(freq, 2) * 20) + cat_prio + interest_match
        a["authority_score"] = round(score, 1)

        if score >= 60:
            valid_attractions.append(a)

    valid_attractions.sort(key=lambda x: -x["authority_score"])
    return valid_attractions

# ════════════════════════════════════════════════════════════════
# MAIN DISCOVERY PIPELINE
# ════════════════════════════════════════════════════════════════

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


async def discover_attractions(
    city: str,
    interests: List[str] = None,
    db_path: str = DB_PATH,
) -> List[Dict[str, Any]]:
    """
    Full discovery pipeline (Free SERP Offline Mode):
    1. Check cache for city.
    2. If miss, run 6 Google scraped queries. Accumulate names.
    3. Resolve OSM. Valid categories only.
    4. Compute authority. Filter < 60.
    """
    _ensure_cache_table(db_path)
    interests = interests or []
    
    # ── Step 1: Check Cache or Scrape ──────────────────────────
    cached_names = _get_cached_results(city, db_path)
    
    if cached_names is not None:
        logger.info(f"Discovery: Cache HIT for '{city}'")
        raw_names = cached_names
    else:
        logger.info(f"Discovery: Cache MISS for '{city}' — Free scraping initiated")
        raw_names = []
        for query_template in SERP_QUERIES:
            query = query_template.format(city=city)
            results = fetch_google_results(query)
            raw_names.extend(results)
        
        # Cache raw names for this city to prevent re-scraping
        _save_cache(city, raw_names, db_path)

    # ── Step 2: Frequency Count & Dedup ────────────────────────
    name_counter = Counter()
    for n in raw_names:
        name_counter[n.lower().strip()] += 1

    seen_names = set()
    unique_names = []
    for name in raw_names:
        key = name.lower().strip()
        if key not in seen_names and not _is_blocked_name(name):
            seen_names.add(key)
            unique_names.append(name)

    logger.info(f"Discovery: {len(unique_names)} unique valid names extracted.")

    # ── Step 3: OSM Resolution ─────────────────────────────────
    resolved: List[Dict] = []
    
    # Process sequentially to respect OSM rate limits
    for name in unique_names:
        result = await _resolve_osm(name, city)
        if result:
            cat = result["category"]
            if _is_valid_category(cat) and not _is_blocked_name(result["name"]):
                result["serp_frequency"] = name_counter.get(name.lower().strip(), 1)
                resolved.append(result)
            else:
                logger.debug(f"Discovery: Rejected '{name}' (category: {cat})")
        
        # Nominatim rate limit (1 req/sec)
        await asyncio.sleep(1.1)

    logger.info(f"Discovery: {len(resolved)} attractions resolved from OSM.")

    # ── Step 4: Authority scoring & Filtering ──────────────────
    scored = compute_authority_scores(resolved, interests)
    logger.info(f"Discovery: {len(scored)} attractions passed score >= 60 threshold.")

    return scored

# ════════════════════════════════════════════════════════════════
# DB-ONLY: RESTAURANTS
# ════════════════════════════════════════════════════════════════

def get_restaurants_near(
    city: str,
    center_lat: float,
    center_lon: float,
    radius_km: float = 3.0,
    exclude_ids: Set[int] = None,
    limit: int = 5,
    db_path: str = DB_PATH,
) -> List[Dict]:
    exclude_ids = exclude_ids or set()
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT rowid AS id, name, cuisine, category, lat, lon, city_name
        FROM restaurants
        WHERE city_name = ? COLLATE NOCASE
          AND lat IS NOT NULL AND lon IS NOT NULL
    """, (city,)).fetchall()
    conn.close()

    candidates = []
    for r in rows:
        rid = r["id"]
        if rid in exclude_ids:
            continue
        dist = _haversine(center_lat, center_lon, r["lat"], r["lon"])
        if dist <= radius_km:
            candidates.append({**dict(r), "_dist": dist})

    candidates.sort(key=lambda x: x["_dist"])
    return candidates[:limit]

def get_all_restaurants(city: str, db_path: str = DB_PATH) -> List[Dict]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT rowid AS id, name, cuisine, category, lat, lon, city_name
        FROM restaurants
        WHERE city_name = ? COLLATE NOCASE
          AND lat IS NOT NULL AND lon IS NOT NULL
    """, (city,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]
