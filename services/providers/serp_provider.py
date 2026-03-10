"""
SERP Provider — Serper.dev integration for real-time place discovery.

Queries Serper.dev (Google Search) for tourist attractions and restaurants
in a given city. Returns structured lists of place names with metadata.

Falls back gracefully when API key is missing.
"""

import os
import logging
import aiohttp
import asyncio
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

SERPER_API_KEY = os.getenv("SERPER_API_KEY", "")
SERPER_URL = "https://google.serper.dev/search"


class SerpProvider:
    """Discover places via Serper.dev (Google SERP)."""

    def __init__(self, api_key: str = ""):
        self.api_key = api_key or SERPER_API_KEY

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    async def search_attractions(
        self, city: str, limit: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Search for top tourist attractions in a city.
        Returns: [{name, address, type, snippet}]
        """
        if not self.available:
            logger.warning("SerpProvider: No SERPER_API_KEY set — skipping attraction search")
            return []

        query = f"top tourist attractions in {city}"
        results = await self._search(query)
        return self._parse_places(results, limit)

    async def search_restaurants(
        self, city: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for best restaurants in a city.
        Returns: [{name, address, type, snippet}]
        """
        if not self.available:
            logger.warning("SerpProvider: No SERPER_API_KEY set — skipping restaurant search")
            return []

        query = f"best restaurants in {city}"
        results = await self._search(query)
        return self._parse_places(results, limit)

    async def _search(self, query: str) -> Dict[str, Any]:
        """Execute a Serper.dev search request."""
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json",
        }
        payload = {
            "q": query,
            "num": 20,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    SERPER_URL,
                    json=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=15),
                ) as resp:
                    if resp.status == 200:
                        return await resp.json()
                    else:
                        body = await resp.text()
                        logger.warning(f"Serper API error {resp.status}: {body[:200]}")
                        return {}
        except Exception as e:
            logger.error(f"Serper API request failed: {e}")
            return {}

    def _parse_places(
        self, data: Dict[str, Any], limit: int
    ) -> List[Dict[str, Any]]:
        """
        Parse Serper.dev response into structured place list.
        Extracts from 'knowledgeGraph', 'places', and 'organic' results.
        """
        places: List[Dict[str, Any]] = []
        seen_names: set = set()

        # 1. Knowledge Graph places (if available)
        kg = data.get("knowledgeGraph", {})
        if kg.get("title"):
            name = kg["title"].strip()
            if name.lower() not in seen_names:
                seen_names.add(name.lower())
                places.append({
                    "name": name,
                    "address": kg.get("address", ""),
                    "type": kg.get("type", "attraction"),
                    "snippet": kg.get("description", ""),
                })

        # 2. Places pack (Google Maps results embedded in SERP)
        for item in data.get("places", []):
            name = (item.get("title") or "").strip()
            if not name or name.lower() in seen_names:
                continue
            seen_names.add(name.lower())
            places.append({
                "name": name,
                "address": item.get("address", ""),
                "type": item.get("category", "attraction"),
                "snippet": item.get("description", ""),
                "rating": item.get("rating"),
            })

        # 3. Organic results — extract place names from titles
        for item in data.get("organic", []):
            title = (item.get("title") or "").strip()
            snippet = (item.get("snippet") or "").strip()
            # Skip listicle titles like "10 Best Places..."
            if any(w in title.lower() for w in ["best", "top", "guide", "things to do"]):
                # Try to extract individual place names from snippet
                # Simple heuristic: look for proper-cased phrases
                continue
            name = title.split(" - ")[0].split(" | ")[0].strip()
            if name and name.lower() not in seen_names and len(name) < 80:
                seen_names.add(name.lower())
                places.append({
                    "name": name,
                    "address": "",
                    "type": "attraction",
                    "snippet": snippet[:200] if snippet else "",
                })

        return places[:limit]
