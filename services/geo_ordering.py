"""
V8 Geo Ordering — Layer 6: Nearest-Neighbor Geographic Sorting

Applied AFTER authority-based selection.
POIs are re-ordered by geographic proximity while:
- Preserving the anchor at the top (first position)
- Using nearest-neighbor routing for remaining POIs
"""

import math
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance in km."""
    R = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    a = (math.sin(d_lat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
         math.sin(d_lon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def order_by_proximity(pois: List[Dict]) -> List[Dict]:
    """
    Nearest-neighbor routing for a day's POIs.
    
    - Anchor (first POI) stays fixed at position 0.
    - Remaining POIs are ordered by nearest-neighbor from the anchor.
    
    Returns the re-ordered list.
    """
    if len(pois) <= 2:
        return pois
    
    # Anchor stays first
    anchor = pois[0]
    remaining = list(pois[1:])
    
    ordered = [anchor]
    current = anchor
    
    while remaining:
        c_lat = current.get("lat", 0)
        c_lon = current.get("lon", 0)
        
        # Find nearest
        nearest = None
        nearest_dist = float("inf")
        nearest_idx = -1
        
        for i, poi in enumerate(remaining):
            p_lat = poi.get("lat", 0)
            p_lon = poi.get("lon", 0)
            dist = _haversine(c_lat, c_lon, p_lat, p_lon)
            if dist < nearest_dist:
                nearest_dist = dist
                nearest = poi
                nearest_idx = i
        
        if nearest is not None:
            ordered.append(nearest)
            remaining.pop(nearest_idx)
            current = nearest
    
    # Debug
    total_dist = 0
    for i in range(1, len(ordered)):
        total_dist += _haversine(
            ordered[i-1].get("lat", 0), ordered[i-1].get("lon", 0),
            ordered[i].get("lat", 0), ordered[i].get("lon", 0)
        )
    
    print(f"=== V8 GEO ORDERING ===")
    print(f"POIs: {len(ordered)}")
    print(f"Total route distance: {total_dist:.2f} km")
    print(f"Route: {' → '.join(p.get('name', '?')[:20] for p in ordered)}")
    print(f"========================")
    
    return ordered
