"""
V14 City Resolver — Geocode any city via geo_cache.json + Nominatim fallback.

Pipeline stage 1: CITY_RESOLVED
"""

import os
import json
import logging
import aiohttp
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

GEO_CACHE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "geo_cache.json")
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "TravelMindAI/14.0 (itinerary engine)"


class CityNotFoundError(Exception):
    """Raised when a city cannot be geocoded."""
    pass


def _load_geo_cache() -> Dict:
    """Load the local geo_cache.json file."""
    if os.path.exists(GEO_CACHE_PATH):
        try:
            with open(GEO_CACHE_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load geo_cache.json: {e}")
    return {}


def _save_geo_cache(cache: Dict):
    """Persist geo_cache.json."""
    try:
        with open(GEO_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(cache, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logger.warning(f"Failed to save geo_cache.json: {e}")


def _search_local_cache(city_name: str) -> Optional[Dict]:
    """
    Search geo_cache.json for an existing entry matching city_name.
    The cache keys are hashed, so we search by the 'name' field inside data.
    """
    cache = _load_geo_cache()
    city_lower = city_name.lower().strip()

    for _key, entry in cache.items():
        data = entry.get("data", {})
        cached_name = data.get("name", "").lower().strip()
        if cached_name == city_lower:
            lat = float(data.get("lat", 0))
            lon = float(data.get("lon", 0))
            if lat == 0 and lon == 0:
                continue

            # Extract country from address
            address = data.get("address", {})
            country = address.get("country", None)
            state = address.get("state", None)

            return {
                "name": data.get("name", city_name),
                "lat": lat,
                "lon": lon,
                "country": country,
                "state": state,
            }
    return None


async def resolve_city(city_name: str) -> Dict[str, Any]:
    """
    Resolve a city name to coordinates.

    Pipeline: local geo_cache → Nominatim API

    Returns:
        {
            "name": "Indore",
            "lat": 22.7196,
            "lon": 75.8577,
            "country": "India",
            "state": "Madhya Pradesh"
        }

    Raises:
        CityNotFoundError if city cannot be resolved.
    """
    city_clean = city_name.strip()
    logger.info(f"[CITY_RESOLVER] Resolving: '{city_clean}'")

    # Step 1: Check local geo_cache.json
    cached = _search_local_cache(city_clean)
    if cached:
        logger.info(f"[CITY_RESOLVED] '{city_clean}' from local cache → ({cached['lat']}, {cached['lon']})")
        return cached

    # Step 2: Query Nominatim
    logger.info(f"[CITY_RESOLVER] Cache miss for '{city_clean}', querying Nominatim...")
    try:
        params = {
            "q": city_clean,
            "format": "json",
            "limit": 1,
            "addressdetails": 1,
        }
        headers = {"User-Agent": USER_AGENT}

        async with aiohttp.ClientSession() as session:
            async with session.get(
                NOMINATIM_URL,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                if resp.status != 200:
                    raise CityNotFoundError(
                        f"Nominatim returned status {resp.status} for '{city_clean}'"
                    )
                results = await resp.json()

        if not results:
            raise CityNotFoundError(f"No results from Nominatim for '{city_clean}'")

        top = results[0]
        lat = float(top.get("lat", 0))
        lon = float(top.get("lon", 0))

        if lat == 0 and lon == 0:
            raise CityNotFoundError(f"Invalid coordinates for '{city_clean}'")

        address = top.get("address", {})
        country = address.get("country", None)
        state = address.get("state", None)
        resolved_name = top.get("name", city_clean)

        # Save to local cache for future use
        import hashlib
        import time as _time

        cache = _load_geo_cache()
        cache_key = f"nominatim_{hashlib.md5(city_clean.lower().encode()).hexdigest()}"
        cache[cache_key] = {"data": top, "timestamp": _time.time()}
        _save_geo_cache(cache)

        result = {
            "name": resolved_name,
            "lat": lat,
            "lon": lon,
            "country": country,
            "state": state,
        }

        logger.info(f"[CITY_RESOLVED] '{city_clean}' → {result['name']} ({lat}, {lon}), {country}")
        return result

    except CityNotFoundError:
        raise
    except Exception as e:
        logger.error(f"[CITY_RESOLVER] Failed for '{city_clean}': {e}")
        raise CityNotFoundError(f"Could not resolve city '{city_clean}': {e}")
