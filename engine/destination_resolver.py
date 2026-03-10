import sqlite3
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"

class DestinationNotFoundError(Exception):
    pass

def resolve_destination(user_input: str) -> Dict[str, Any]:
    """
    1. Normalize input (lowercase, trim).
    2. Match against locations table.
    3. Detect destination_type: city, state, country, region.
    """
    name_clean = user_input.strip()
    # print(f"DEBUG: Resolving '{name_clean}'")
    
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    
    # Try exact match first
    cur.execute("""
        SELECT id, name, type, parent_id, country_code 
        FROM locations 
        WHERE name = ? COLLATE NOCASE
    """, (name_clean,))
    row = cur.fetchone()
    
    if not row:
        # Try partial match or fallback to cities table if not in locations
        cur.execute("""
            SELECT name, 'city' as type 
            FROM cities 
            WHERE name = ? COLLATE NOCASE
        """, (name_clean,))
        backup = cur.fetchone()
        if backup:
             conn.close()
             return {
                "destination_type": "city",
                "normalized_name": backup["name"],
                "location_id": None,
                "country": None,
                "state": None,
            }
        
        conn.close()
        raise DestinationNotFoundError(f"Destination '{user_input}' not found in locations database.")

    res = {
        "destination_type": row["type"],
        "normalized_name": row["name"],
        "location_id": row["id"],
        "country": None,
        "state": None,
    }
    
    # Resolve parent names for context
    if row["type"] == "city" and row["parent_id"]:
        cur.execute("SELECT name, type, parent_id FROM locations WHERE id = ?", (row["parent_id"],))
        parent = cur.fetchone()
        if parent:
            if parent["type"] == "state":
                res["state"] = parent["name"]
                if parent["parent_id"]:
                    cur.execute("SELECT name FROM locations WHERE id = ?", (parent["parent_id"],))
                    g_parent = cur.fetchone()
                    if g_parent: res["country"] = g_parent["name"]
            elif parent["type"] == "country":
                res["country"] = parent["name"]

    elif row["type"] == "state" and row["parent_id"]:
        cur.execute("SELECT name FROM locations WHERE id = ?", (row["parent_id"],))
        parent = cur.fetchone()
        if parent: res["country"] = parent["name"]

    elif row["type"] == "country":
        res["country"] = row["name"]

    conn.close()
    return res
