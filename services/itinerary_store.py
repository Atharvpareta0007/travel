"""
Itinerary Store — CRUD for stored itineraries (day-wise editing support).
Uses the existing itineraries table schema (city_name column).
"""

import sqlite3
import json
import logging
from datetime import datetime
from typing import Dict, Any, Optional, List

logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"


class ItineraryStore:
    """CRUD operations for stored itineraries."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._ensure_columns()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _ensure_columns(self):
        """Ensure the itineraries table has the columns we need."""
        conn = self._connect()
        cur = conn.cursor()

        # Check existing columns
        cur.execute("PRAGMA table_info(itineraries)")
        cols = {r[1] for r in cur.fetchall()}

        # Add raw_schedule_json if missing
        if "raw_schedule_json" not in cols:
            try:
                conn.execute("ALTER TABLE itineraries ADD COLUMN raw_schedule_json TEXT")
            except Exception:
                pass

        # Add formatted_json if missing
        if "formatted_json" not in cols:
            try:
                conn.execute("ALTER TABLE itineraries ADD COLUMN formatted_json TEXT")
            except Exception:
                pass

        conn.commit()
        conn.close()

    def save_itinerary(self, city: str, raw_schedule: Dict, formatted: Dict) -> int:
        conn = self._connect()
        cur = conn.execute("""
            INSERT INTO itineraries (city_name, raw_schedule_json, formatted_json)
            VALUES (?, ?, ?)
        """, (city, json.dumps(raw_schedule, ensure_ascii=False), json.dumps(formatted, ensure_ascii=False)))
        conn.commit()
        itin_id = cur.lastrowid
        conn.close()
        return itin_id

    def get_itinerary(self, itinerary_id: int) -> Optional[Dict]:
        conn = self._connect()
        row = conn.execute("SELECT * FROM itineraries WHERE id = ?", (itinerary_id,)).fetchone()
        conn.close()
        if not row:
            return None
        return {
            "id": row["id"],
            "city": row["city_name"],
            "raw_schedule": json.loads(row["raw_schedule_json"]) if row["raw_schedule_json"] else {},
            "formatted": json.loads(row["formatted_json"]) if row["formatted_json"] else {},
            "created_at": row["created_at"],
        }

    def update_day(self, itinerary_id: int, day_number: int, new_day_raw: Dict, new_day_formatted: Dict) -> bool:
        record = self.get_itinerary(itinerary_id)
        if not record:
            return False
        raw = record["raw_schedule"]
        for i, d in enumerate(raw.get("days", [])):
            if d.get("day") == day_number:
                raw["days"][i] = new_day_raw
                break
        formatted = record["formatted"]
        for i, d in enumerate(formatted.get("days", [])):
            if d.get("day") == day_number:
                formatted["days"][i] = new_day_formatted
                break
        conn = self._connect()
        conn.execute("UPDATE itineraries SET raw_schedule_json = ?, formatted_json = ? WHERE id = ?",
                      (json.dumps(raw, ensure_ascii=False), json.dumps(formatted, ensure_ascii=False), itinerary_id))
        conn.commit()
        conn.close()
        return True
