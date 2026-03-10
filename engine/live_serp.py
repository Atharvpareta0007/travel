"""
Live SERP — Real-time place & food fetcher.

Fetches live data from SerpAPI (Google) or falls back to a curated mock
built from our enriched database. Returns structured context that the
LLM enhancement layer uses for grounded, real-time descriptions.
"""

import os
import json
import sqlite3
import logging
import aiohttp
import asyncio
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"
SERP_API_KEY = os.getenv("SERPAPI_KEY", "")


async def fetch_live_places(destination: str, session: Optional[aiohttp.ClientSession] = None) -> List[Dict]:
    """Fetch top-rated places for a destination from Google via SerpAPI."""
    if not SERP_API_KEY:
        logger.info(f"No SERP key — using DB-enriched fallback for {destination}")
        return _db_fallback_places(destination)

    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_maps",
        "q": f"Top tourist attractions in {destination}",
        "type": "search",
        "api_key": SERP_API_KEY,
    }

    try:
        own_session = session is None
        if own_session:
            session = aiohttp.ClientSession()
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                data = await resp.json()
                places = []
                for item in data.get("local_results", [])[:15]:
                    places.append({
                        "name": item.get("title", ""),
                        "rating": item.get("rating", 0),
                        "reviews": item.get("reviews", 0),
                        "address": item.get("address", ""),
                        "type": item.get("type", ""),
                        "thumbnail": item.get("thumbnail", ""),
                    })
                if own_session:
                    await session.close()
                return places
            else:
                logger.warning(f"SERP API error {resp.status} for places in {destination}")
        if own_session:
            await session.close()
    except Exception as e:
        logger.warning(f"SERP places fetch failed: {e}")

    return _db_fallback_places(destination)


async def fetch_live_food(destination: str, session: Optional[aiohttp.ClientSession] = None) -> List[Dict]:
    """Fetch top-rated restaurants/food spots from Google via SerpAPI."""
    if not SERP_API_KEY:
        logger.info(f"No SERP key — using DB food fallback for {destination}")
        return _db_fallback_food(destination)

    url = "https://serpapi.com/search.json"
    params = {
        "engine": "google_maps",
        "q": f"Best restaurants and street food in {destination}",
        "type": "search",
        "api_key": SERP_API_KEY,
    }

    try:
        own_session = session is None
        if own_session:
            session = aiohttp.ClientSession()
        async with session.get(url, params=params, timeout=aiohttp.ClientTimeout(total=10)) as resp:
            if resp.status == 200:
                data = await resp.json()
                food = []
                for item in data.get("local_results", [])[:10]:
                    food.append({
                        "name": item.get("title", ""),
                        "rating": item.get("rating", 0),
                        "reviews": item.get("reviews", 0),
                        "price": item.get("price", ""),
                        "cuisine": item.get("type", ""),
                        "address": item.get("address", ""),
                    })
                if own_session:
                    await session.close()
                return food
            else:
                logger.warning(f"SERP API error {resp.status} for food in {destination}")
        if own_session:
            await session.close()
    except Exception as e:
        logger.warning(f"SERP food fetch failed: {e}")

    return _db_fallback_food(destination)


async def build_serp_context(destination: str) -> Dict:
    """
    Build a full SERP context for the LLM enhancement layer.
    Returns places, food, and derived tips.
    """
    async with aiohttp.ClientSession() as session:
        places, food = await asyncio.gather(
            fetch_live_places(destination, session),
            fetch_live_food(destination, session),
        )

    # Build tips map from live data
    tips_map = {}
    for p in places:
        if p.get("rating") and p["rating"] >= 4.0:
            tips_map[p["name"].lower()] = f"Rated {p['rating']}⭐ by {p.get('reviews', 0):,} visitors on Google."

    # Build travel tips from food data
    travel_tips = []
    top_food = sorted(food, key=lambda f: f.get("rating", 0), reverse=True)[:3]
    if top_food:
        names = ", ".join(f["name"] for f in top_food[:2])
        travel_tips.append({
            "icon": "🍽️",
            "tip": f"Don't miss {names} — among the highest-rated dining spots in {destination}."
        })
    travel_tips.append({
        "icon": "💡",
        "tip": f"Book major attractions in {destination} in advance to avoid queues."
    })
    travel_tips.append({
        "icon": "🌤️",
        "tip": f"Check the weather before planning outdoor activities."
    })
    travel_tips.append({
        "icon": "💳",
        "tip": f"Carry cash for local markets and street food vendors."
    })

    return {
        "places": places,
        "food": food,
        "tips": tips_map,
        "travel_tips": travel_tips,
    }


def _db_fallback_places(destination: str) -> List[Dict]:
    """Pull top verified POIs from our enriched database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT name, category, landmark_score, wikipedia_summary, lat, lon, city_name
        FROM pois
        WHERE city_name = ? COLLATE NOCASE
          AND wikipedia_verified = 1
        ORDER BY landmark_score DESC
        LIMIT 15
    """, (destination,)).fetchall()
    conn.close()

    return [{
        "name": r["name"],
        "rating": round(min((r["landmark_score"] or 0) * 5, 5.0), 1),
        "reviews": 0,
        "address": r["city_name"] or destination,
        "type": r["category"] or "attraction",
        "description": (r["wikipedia_summary"] or "")[:150],
    } for r in rows]


def _db_fallback_food(destination: str) -> List[Dict]:
    """Pull restaurants from our curated + enriched database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    rows = conn.execute("""
        SELECT name, category, city_name, tags
        FROM pois
        WHERE city_name = ? COLLATE NOCASE
          AND (category LIKE '%restaurant%' OR category LIKE '%food%' OR category LIKE '%cafe%')
        ORDER BY landmark_score DESC
        LIMIT 10
    """, (destination,)).fetchall()
    conn.close()

    return [{
        "name": r["name"],
        "rating": 4.2,
        "reviews": 0,
        "price": "$$",
        "cuisine": r["category"] or "Local",
        "address": r["city_name"] or destination,
    } for r in rows]
