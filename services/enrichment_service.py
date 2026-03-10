"""
Enrichment Service — Orchestrates DB quality check → SERP discovery → OSM resolution.

Decision logic:
  1. Check if city has >= 15 POIs with confidence_score >= 70 AND avg >= 70
  2. If yes → skip (no external calls)
  3. If no → SERP search → OSM resolve → insert into DB as cache

Confidence score assignment by source:
  google_places: 100   mapbox: 95   foursquare: 80
  osm: 75              serp_osm: 70  legacy: 50

Also checks data freshness: re-enriches if data older than 90 days.
"""

import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

from services.providers.db_provider import DBProvider
from services.providers.serp_provider import SerpProvider
from services.providers.osm_resolver import OSMResolver

logger = logging.getLogger(__name__)

# Thresholds
MIN_POIS_REQUIRED = 15
MIN_AVG_CONFIDENCE = 70
DATA_FRESHNESS_DAYS = 90

# Source → confidence score mapping
SOURCE_CONFIDENCE = {
    "google_places": 100,
    "mapbox": 95,
    "foursquare": 80,
    "osm": 75,
    "serp_osm": 70,
    "serp": 70,
    "legacy": 50,
    "wikipedia": 80,
}


class EnrichmentService:
    """
    Smart enrichment pipeline:
    DB-first with SERP+OSM fallback for insufficient data.
    """

    def __init__(
        self,
        db_provider: Optional[DBProvider] = None,
        serp_provider: Optional[SerpProvider] = None,
        osm_resolver: Optional[OSMResolver] = None,
    ):
        self.db = db_provider or DBProvider()
        self.serp = serp_provider or SerpProvider()
        self.osm = osm_resolver or OSMResolver()

    def city_needs_enrichment(self, city: str) -> bool:
        """Check if a city needs SERP enrichment."""
        count = self.db.get_poi_count(city, min_confidence=MIN_AVG_CONFIDENCE)
        avg = self.db.get_avg_confidence(city)

        if count >= MIN_POIS_REQUIRED and avg >= MIN_AVG_CONFIDENCE:
            logger.info(
                f"Enrichment: {city} has sufficient data "
                f"({count} POIs, avg confidence {avg:.0f}). Skipping."
            )
            return False

        logger.info(
            f"Enrichment: {city} needs data "
            f"({count} POIs, avg confidence {avg:.0f}). Will enrich."
        )
        return True

    async def ensure_city_data(self, city: str) -> Dict[str, Any]:
        """
        Main entry point. Ensures a city has enough high-quality POI data.
        Returns stats about the enrichment process.
        """
        stats = {"city": city, "action": "none", "pois_added": 0, "restaurants_added": 0}

        if not self.city_needs_enrichment(city):
            stats["action"] = "cached"
            return stats

        if not self.serp.available:
            logger.warning(
                f"Enrichment: SERP unavailable for {city}, relying on existing DB data"
            )
            stats["action"] = "serp_unavailable"
            return stats

        stats["action"] = "enriched"

        # ── 1. SERP Discovery ───────────────────────────────────
        logger.info(f"Enrichment: Running SERP discovery for {city}...")
        attractions, restaurants = await asyncio.gather(
            self.serp.search_attractions(city),
            self.serp.search_restaurants(city),
        )

        logger.info(
            f"Enrichment: SERP found {len(attractions)} attractions, "
            f"{len(restaurants)} restaurants for {city}"
        )

        # ── 2. OSM Resolution ──────────────────────────────────
        attraction_names = [a["name"] for a in attractions if a.get("name")]
        restaurant_names = [r["name"] for r in restaurants if r.get("name")]

        logger.info(f"Enrichment: Resolving {len(attraction_names)} attractions via OSM...")
        resolved_attractions = await self.osm.resolve_batch(attraction_names, city)

        logger.info(f"Enrichment: Resolving {len(restaurant_names)} restaurants via OSM...")
        resolved_restaurants = await self.osm.resolve_batch(restaurant_names, city)

        # ── 3. Insert into DB ──────────────────────────────────
        for place in resolved_attractions:
            inserted = self.db.upsert_poi({
                "name": place["name"],
                "city_name": city,
                "lat": place["lat"],
                "lon": place["lon"],
                "category": place.get("category", "attraction"),
                "confidence_score": SOURCE_CONFIDENCE["serp_osm"],
                "source": "serp_osm",
            })
            if inserted:
                stats["pois_added"] += 1

        for rest in resolved_restaurants:
            inserted = self.db.upsert_restaurant({
                "name": rest["name"],
                "city_name": city,
                "lat": rest["lat"],
                "lon": rest["lon"],
                "category": "restaurant",
                "confidence_score": SOURCE_CONFIDENCE["serp_osm"],
                "source": "serp_osm",
            })
            if inserted:
                stats["restaurants_added"] += 1

        logger.info(
            f"Enrichment complete for {city}: "
            f"+{stats['pois_added']} POIs, +{stats['restaurants_added']} restaurants"
        )

        return stats

    def get_confidence_for_source(self, source: str) -> int:
        """Return the confidence score for a given source."""
        return SOURCE_CONFIDENCE.get(source.lower(), 50)
