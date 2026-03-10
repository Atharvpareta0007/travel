"""
Fix 1 — Final Deduplication Layer

Ensures a list of POIs contains no duplicate names (case-insensitive).
"""

from typing import List, Dict

def remove_duplicates(pois: List[Dict]) -> List[Dict]:
    """
    Remove POIs with duplicate names (case-insensitive).
    """
    seen = set()
    unique = []

    for poi in pois:
        name = (poi.get("name") or "").lower().strip()
        if not name:
            continue

        if name not in seen:
            unique.append(poi)
            seen.add(name)

    return unique
