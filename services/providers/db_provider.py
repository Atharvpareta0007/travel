"""
DB Provider — Database retrieval with confidence-based filtering.

Returns only entries where confidence_score >= threshold (default 70).
Acts as the first layer in the provider abstraction: if the DB has enough
high-quality data, no external API calls are needed.
"""

import sqlite3
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"


class DBProvider:
    """Provider for retrieving high-confidence POIs and restaurants from the local DB."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ── POIs ────────────────────────────────────────────────────

    def get_pois(
        self,
        city: str,
        min_confidence: int = 70,
        limit: int = 50,
        category_filter: Optional[List[str]] = None,
    ) -> List[Dict[str, Any]]:
        """Retrieve POIs by city with confidence filtering."""
        conn = self._connect()
        query = """
            SELECT rowid AS id, name, category, lat, lon, tags,
                   confidence_score, source, last_verified,
                   wikipedia_verified, wikipedia_summary, wikipedia_pageviews,
                   serp_verified, landmark_score, city_name
            FROM pois
            WHERE city_name = ? COLLATE NOCASE
              AND confidence_score >= ?
              AND lat IS NOT NULL AND lon IS NOT NULL
        """
        params: list = [city, min_confidence]

        if category_filter:
            placeholders = ",".join("?" * len(category_filter))
            query += f" AND LOWER(category) IN ({placeholders})"
            params.extend([c.lower() for c in category_filter])

        query += " ORDER BY confidence_score DESC, landmark_score DESC LIMIT ?"
        params.append(limit)

        rows = conn.execute(query, params).fetchall()
        conn.close()

        return [dict(r) for r in rows]

    def get_poi_count(self, city: str, min_confidence: int = 70) -> int:
        """Count high-confidence POIs for a city."""
        conn = self._connect()
        row = conn.execute("""
            SELECT COUNT(*) as cnt FROM pois
            WHERE city_name = ? COLLATE NOCASE
              AND confidence_score >= ?
              AND lat IS NOT NULL AND lon IS NOT NULL
        """, (city, min_confidence)).fetchone()
        conn.close()
        return row["cnt"] if row else 0

    def get_avg_confidence(self, city: str) -> float:
        """Average confidence score for a city's POIs."""
        conn = self._connect()
        row = conn.execute("""
            SELECT AVG(confidence_score) as avg_score FROM pois
            WHERE city_name = ? COLLATE NOCASE
              AND lat IS NOT NULL AND lon IS NOT NULL
        """, (city,)).fetchone()
        conn.close()
        return float(row["avg_score"]) if row and row["avg_score"] else 0.0

    # ── Restaurants ─────────────────────────────────────────────

    def get_restaurants(
        self, city: str, min_confidence: int = 70, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Retrieve restaurants by city with confidence filtering."""
        conn = self._connect()
        rows = conn.execute("""
            SELECT rowid AS id, name, category, cuisine, lat, lon,
                   confidence_score, source, last_verified, city_name
            FROM restaurants
            WHERE city_name = ? COLLATE NOCASE
              AND confidence_score >= ?
              AND lat IS NOT NULL AND lon IS NOT NULL
            ORDER BY confidence_score DESC
            LIMIT ?
        """, (city, min_confidence, limit)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    # ── Hotels ──────────────────────────────────────────────────

    def get_hotels(self, city: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve hotels by city (no confidence filter — best effort)."""
        conn = self._connect()
        rows = conn.execute("""
            SELECT rowid AS id, name, category, lat, lon, city_name
            FROM hotels
            WHERE city_name = ? COLLATE NOCASE
            LIMIT ?
        """, (city, limit)).fetchall()
        conn.close()
        return [dict(r) for r in rows]

    # ── Upsert (used by enrichment service) ─────────────────────

    def upsert_poi(self, poi: Dict[str, Any]) -> bool:
        """
        Insert a POI or update if a similar name+city already exists.
        Returns True if inserted, False if duplicate skipped/updated.
        """
        conn = self._connect()
        name = poi.get("name", "").strip()
        city = poi.get("city_name", "").strip()

        if not name or not city:
            conn.close()
            return False

        # Check for existing similar entry (case-insensitive fuzzy)
        existing = conn.execute("""
            SELECT rowid AS id, confidence_score FROM pois
            WHERE city_name = ? COLLATE NOCASE
              AND name = ? COLLATE NOCASE
            LIMIT 1
        """, (city, name)).fetchone()

        now = datetime.utcnow().isoformat()

        if existing:
            # Update if new data has higher confidence
            old_score = existing["confidence_score"] or 0
            new_score = poi.get("confidence_score", 70)
            if new_score > old_score:
                conn.execute("""
                    UPDATE pois SET
                        lat = COALESCE(?, lat),
                        lon = COALESCE(?, lon),
                        category = COALESCE(?, category),
                        confidence_score = ?,
                        source = ?,
                        last_verified = ?
                    WHERE rowid = ?
                """, (
                    poi.get("lat"), poi.get("lon"), poi.get("category"),
                    new_score, poi.get("source", "serp_osm"), now,
                    existing["id"],
                ))
                conn.commit()
            conn.close()
            return False  # duplicate
        else:
            conn.execute("""
                INSERT INTO pois (name, city_name, category, lat, lon, tags,
                                  confidence_score, source, last_verified)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                name, city,
                poi.get("category", "attraction"),
                poi.get("lat"), poi.get("lon"),
                poi.get("tags", ""),
                poi.get("confidence_score", 75),
                poi.get("source", "serp_osm"),
                now,
            ))
            conn.commit()
            conn.close()
            return True  # inserted

    def upsert_restaurant(self, rest: Dict[str, Any]) -> bool:
        """Insert a restaurant or skip if duplicate."""
        conn = self._connect()
        name = rest.get("name", "").strip()
        city = rest.get("city_name", "").strip()

        if not name or not city:
            conn.close()
            return False

        existing = conn.execute("""
            SELECT rowid FROM restaurants
            WHERE city_name = ? COLLATE NOCASE
              AND name = ? COLLATE NOCASE
            LIMIT 1
        """, (city, name)).fetchone()

        if existing:
            conn.close()
            return False

        now = datetime.utcnow().isoformat()
        conn.execute("""
            INSERT INTO restaurants (name, city_name, category, cuisine, lat, lon,
                                     confidence_score, source, last_verified)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name, city,
            rest.get("category", "restaurant"),
            rest.get("cuisine", ""),
            rest.get("lat"), rest.get("lon"),
            rest.get("confidence_score", 75),
            rest.get("source", "serp_osm"),
            now,
        ))
        conn.commit()
        conn.close()
        return True
