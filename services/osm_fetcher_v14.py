"""
V14 OSM POI Fetcher — Raw POI fetching from Overpass API.

Pipeline stage 2: OSM_FETCH_COMPLETE

Returns raw normalized POIs. Filtering is handled by poi_filter_v14.py.
"""

import logging
import aiohttp
import asyncio
from typing import List, Dict, Any, Set

logger = logging.getLogger(__name__)

OVERPASS_ENDPOINTS = [
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://z.overpass-api.de/api/interpreter",
]

# ── OSM tag -> normalized category ──
_CATEGORY_MAP = {
    ("tourism", "attraction"): "attraction",
    ("tourism", "museum"): "museum",
    ("tourism", "gallery"): "art_gallery",
    ("tourism", "viewpoint"): "viewpoint",
    ("tourism", "zoo"): "zoo",
    ("tourism", "theme_park"): "theme_park",
    ("historic", "monument"): "monument",
    ("historic", "castle"): "castle",
    ("historic", "ruins"): "ruins",
    ("historic", "fort"): "fort",
    ("historic", "palace"): "palace",
    ("historic", "archaeological_site"): "archaeological_site",
    ("leisure", "park"): "park",
    ("leisure", "garden"): "garden",
    ("leisure", "nature_reserve"): "nature_reserve",
    ("amenity", "restaurant"): "restaurant",
    ("amenity", "cafe"): "restaurant",
    ("amenity", "food_court"): "restaurant",
    ("amenity", "marketplace"): "market",
    ("amenity", "place_of_worship"): "temple",
    ("shop", "mall"): "market",
    ("natural", "waterfall"): "waterfall",
}


def _normalize_element(el: Dict) -> Dict[str, Any] | None:
    """Convert raw Overpass element to normalized POI dict."""
    tags = el.get("tags", {})
    name = tags.get("name", tags.get("name:en", ""))

    if not name or not name.strip():
        return None

    # Coordinates
    lat = el.get("lat")
    lon = el.get("lon")
    if lat is None and "center" in el:
        lat = el["center"].get("lat")
        lon = el["center"].get("lon")
    if lat is None and "bounds" in el:
        bounds = el["bounds"]
        lat = (bounds.get("minlat", 0) + bounds.get("maxlat", 0)) / 2
        lon = (bounds.get("minlon", 0) + bounds.get("maxlon", 0)) / 2
    if lat is None or lon is None:
        return None

    # Category from tags - prioritize amenity (dining) over tourism/historic for better pool separation
    category = "attraction"
    for key in ["amenity", "tourism", "historic", "leisure", "shop", "natural"]:
        val = tags.get(key)
        if val:
            mapped = _CATEGORY_MAP.get((key, val))
            if mapped:
                category = mapped
            break

    return {
        "name": name.strip(),
        "category": category,
        "lat": float(lat),
        "lon": float(lon),
        "osm_tags": {k: v for k, v in tags.items() if k in [
            "tourism", "historic", "amenity", "leisure", "natural", "shop",
            "cuisine", "opening_hours", "wikipedia", "wikidata",
            "website", "url", "phone",
        ]},
    }


def _build_query(lat: float, lon: float, radius_km: float = 10) -> str:
    """Build Overpass QL query for POI + landmark fetching."""
    radius_m = int(radius_km * 1000)
    return f"""
[out:json][timeout:12];
(
  node["tourism"~"attraction|museum|gallery|viewpoint|zoo|theme_park"](around:{radius_m},{lat},{lon});
  node["historic"~"monument|castle|ruins|fort|palace|archaeological_site"](around:{radius_m},{lat},{lon});
  node["leisure"~"park|garden|nature_reserve"](around:{radius_m},{lat},{lon});
  node["amenity"~"restaurant|cafe|food_court|marketplace|place_of_worship"](around:{radius_m},{lat},{lon});
  node["shop"="mall"](around:{radius_m},{lat},{lon});
  
  way["tourism"~"attraction|museum|gallery|zoo|theme_park"](around:{radius_m},{lat},{lon});
  way["historic"~"monument|castle|ruins|fort|palace|archaeological_site"](around:{radius_m},{lat},{lon});
  way["leisure"~"park|garden"](around:{radius_m},{lat},{lon});
  way["amenity"~"place_of_worship"](around:{radius_m},{lat},{lon});
  way["shop"="mall"](around:{radius_m},{lat},{lon});
  
  relation["tourism"~"attraction|museum|zoo|theme_park"](around:{radius_m},{lat},{lon});
  relation["historic"~"monument|castle|fort|palace"](around:{radius_m},{lat},{lon});
);
out center;
"""


async def fetch_pois(
    lat: float,
    lon: float,
    radius_km: float = 10,
) -> List[Dict[str, Any]]:
    """
    Fetch raw POIs from Overpass API.

    Returns raw normalized POIs (no filtering — use poi_filter_v14 after).
    """
    query = _build_query(lat, lon, radius_km)
    logger.info(f"[OSM_FETCHER] Querying at ({lat}, {lon}), radius={radius_km}km")

    for i, endpoint in enumerate(OVERPASS_ENDPOINTS):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    endpoint,
                    data={"data": query},
                    headers={
                        "User-Agent": "TravelMindAI/14.1",
                        "Content-Type": "application/x-www-form-urlencoded",
                    },
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        elements = data.get("elements", [])
                        pois = []
                        for el in elements:
                            poi = _normalize_element(el)
                            if poi:
                                pois.append(poi)

                        logger.info(
                            f"[OSM_FETCH_COMPLETE] {len(pois)} POIs from "
                            f"{len(elements)} raw (endpoint {i+1})"
                        )
                        return pois

                    elif resp.status == 429:
                        logger.warning(f"[OSM_FETCHER] Rate limited on endpoint {i+1}")
                        await asyncio.sleep(2)
                        continue
                    else:
                        logger.warning(f"[OSM_FETCHER] Endpoint {i+1} returned {resp.status}")
                        continue

        except asyncio.TimeoutError:
            logger.warning(f"[OSM_FETCHER] Timeout on endpoint {i+1}")
            continue
        except Exception as e:
            logger.warning(f"[OSM_FETCHER] Error on endpoint {i+1}: {e}")
            continue

    logger.error("[OSM_FETCHER] All Overpass endpoints failed")
    return []


async def fetch_restaurants_osm(
    lat: float,
    lon: float,
    radius_km: float = 5,
) -> List[Dict[str, Any]]:
    """Fetch restaurants from OSM."""
    radius_m = int(radius_km * 1000)
    query = f"""
[out:json][timeout:15];
(
  node["amenity"~"restaurant|cafe|food_court"](around:{radius_m},{lat},{lon});
  way["amenity"~"restaurant|cafe|food_court"](around:{radius_m},{lat},{lon});
);
out center;
"""
    for endpoint in OVERPASS_ENDPOINTS:
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    endpoint,
                    data={"data": query},
                    headers={"User-Agent": "TravelMindAI/14.1"},
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        restaurants = []
                        seen: Set[str] = set()
                        for el in data.get("elements", []):
                            tags = el.get("tags", {})
                            name = tags.get("name", tags.get("name:en", ""))
                            
                            # Intelligence Layer Rules
                            amenity = tags.get("amenity", "")
                            cuisine = tags.get("cuisine", "")
                            
                            # 1. Reject fast_food chains
                            if amenity == "fast_food":
                                continue
                                
                            # 2. Reject short names
                            if not name or len(name) < 3:
                                continue

                            # 3. Normalized check
                            nlower = name.lower().strip()
                            if nlower in seen:
                                continue

                            # Coordinates
                            lat_r = el.get("lat")
                            lon_r = el.get("lon")
                            if lat_r is None and "center" in el:
                                lat_r = el["center"].get("lat")
                                lon_r = el["center"].get("lon")
                            if lat_r is None:
                                continue

                            restaurants.append({
                                "name": name.strip(),
                                "category": "restaurant",
                                "lat": float(lat_r),
                                "lon": float(lon_r),
                                "cuisine": cuisine,
                                "tag_count": len(tags),
                                "osm_tags": {k: v for k, v in tags.items()
                                             if k in ["cuisine", "opening_hours", "amenity", "website", "phone", "stars", "diet:vengatarian"]},
                            })
                            seen.add(nlower)
                        logger.info(f"[OSM_FETCHER] {len(restaurants)} high-quality restaurants found")
                        return restaurants
        except Exception:
            continue

    return []
