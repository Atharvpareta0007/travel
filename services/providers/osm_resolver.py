"""
OSM Resolver — OpenStreetMap Nominatim coordinate resolution.

Resolves place names into lat/lon coordinates using the free Nominatim API.
Infers category when missing. Rejects unresolved entries.
Respects Nominatim rate limits (1 request/second).
"""

import logging
import asyncio
import aiohttp
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
USER_AGENT = "TravelMindAIPro/1.0 (travel-itinerary-generator)"

# Map OSM class/type to our internal categories
_OSM_CATEGORY_MAP = {
    "tourism": {
        "museum": "museum",
        "attraction": "monument",
        "viewpoint": "viewpoint",
        "gallery": "gallery",
        "artwork": "monument",
        "zoo": "park",
        "theme_park": "park",
        "information": "monument",
    },
    "historic": {
        "monument": "monument",
        "memorial": "memorial",
        "castle": "fort",
        "fort": "fort",
        "ruins": "archaeological_site",
        "archaeological_site": "archaeological_site",
        "church": "church",
        "mosque": "mosque",
        "temple": "temple",
    },
    "amenity": {
        "place_of_worship": "temple",
        "restaurant": "restaurant",
        "cafe": "restaurant",
        "fast_food": "restaurant",
        "bar": "restaurant",
        "pub": "restaurant",
    },
    "leisure": {
        "park": "park",
        "garden": "garden",
        "nature_reserve": "park",
    },
    "shop": {
        "mall": "market",
        "department_store": "market",
        "marketplace": "market",
    },
}


def _infer_category(osm_class: str, osm_type: str) -> str:
    """Map OSM class/type to internal category."""
    class_map = _OSM_CATEGORY_MAP.get(osm_class, {})
    cat = class_map.get(osm_type)
    if cat:
        return cat
    # Fallback based on class alone
    class_defaults = {
        "tourism": "monument",
        "historic": "heritage",
        "amenity": "attraction",
        "leisure": "park",
        "shop": "market",
    }
    return class_defaults.get(osm_class, "attraction")


class OSMResolver:
    """Resolve place names to lat/lon via OpenStreetMap Nominatim."""

    def __init__(self, user_agent: str = USER_AGENT):
        self.user_agent = user_agent
        self._rate_limit_delay = 1.1  # seconds between requests (Nominatim policy)

    async def resolve_place(
        self, name: str, city: str
    ) -> Optional[Dict[str, Any]]:
        """
        Resolve a single place name within a city.
        Returns {name, lat, lon, category} or None if unresolved.
        """
        query = f"{name}, {city}"
        headers = {"User-Agent": self.user_agent}
        params = {
            "q": query,
            "format": "json",
            "limit": 1,
            "addressdetails": 1,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    NOMINATIM_URL,
                    params=params,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status != 200:
                        logger.warning(f"Nominatim error {resp.status} for '{query}'")
                        return None
                    results = await resp.json()

            if not results:
                logger.debug(f"Nominatim: no results for '{query}'")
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
                "name": name,
                "lat": lat,
                "lon": lon,
                "category": category,
                "osm_class": osm_class,
                "osm_type": osm_type,
                "display_name": top.get("display_name", ""),
            }

        except Exception as e:
            logger.error(f"Nominatim resolve failed for '{query}': {e}")
            return None

    async def resolve_batch(
        self, names: List[str], city: str
    ) -> List[Dict[str, Any]]:
        """
        Resolve a list of place names. Filters out unresolved entries.
        Respects Nominatim rate limits.
        """
        resolved: List[Dict[str, Any]] = []

        for name in names:
            result = await self.resolve_place(name, city)
            if result:
                resolved.append(result)
            else:
                logger.info(f"OSM: Dropped unresolved place '{name}' in {city}")
            # Rate limit: Nominatim requires max 1 req/sec
            await asyncio.sleep(self._rate_limit_delay)

        logger.info(f"OSM: Resolved {len(resolved)}/{len(names)} places in {city}")
        return resolved
