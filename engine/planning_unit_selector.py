import sqlite3
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"

def select_planning_units(location_id: int, destination_type: str, trip_days: int) -> List[Dict[str, Any]]:
    """
    Selects top cities (planning units) based on tourism_score and days.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if destination_type == 'city':
        if location_id:
            cur.execute("SELECT id, name, lat, lon, tourism_score FROM locations WHERE id = ?", (location_id,))
            row = cur.fetchone()
            if row: 
                conn.close()
                return [dict(row)]
        
        # Fallback to name match in locations table if ID was None (from resolver backup)
        # We need this to get lat/lon for cities resolved via backup cities table
        return []

    # Determine number of cities to select
    if trip_days <= 3:
        limit = 1
    elif trip_days <= 7:
        limit = 2 # User requested 2-3 for 4-7 days
    else:
        limit = 3 # User requested 3-4 for 8+ days

    cities = []

    if destination_type == 'state':
        cur.execute("""
            SELECT id, name, lat, lon, tourism_score 
            FROM locations 
            WHERE parent_id = ? AND type = 'city'
            ORDER BY tourism_score DESC 
            LIMIT ?
        """, (location_id, limit))
        cities = [dict(r) for r in cur.fetchall()]

    elif destination_type == 'country':
        cur.execute("""
            SELECT id, name, lat, lon, tourism_score 
            FROM locations 
            WHERE type = 'city' AND (
                parent_id = ? 
                OR parent_id IN (SELECT id FROM locations WHERE parent_id = ? AND type = 'state')
            )
            ORDER BY tourism_score DESC 
            LIMIT ?
        """, (location_id, location_id, limit))
        cities = [dict(r) for r in cur.fetchall()]

    elif destination_type == 'region':
        cur.execute("""
            SELECT id, name, lat, lon, tourism_score 
            FROM locations 
            WHERE type = 'city' AND (
                parent_id IN (SELECT id FROM locations WHERE parent_id = ? AND type = 'country')
                OR parent_id IN (
                    SELECT id FROM locations WHERE parent_id IN (
                        SELECT id FROM locations WHERE parent_id = ? AND type = 'country'
                    ) AND type = 'state'
                )
            )
            ORDER BY tourism_score DESC 
            LIMIT ?
        """, (location_id, location_id, limit))
        cities = [dict(r) for r in cur.fetchall()]

    conn.close()
    return cities
