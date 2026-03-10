"""
V10.0 POI ID Preservation Layer
Ensures POI IDs are preserved across all pipeline layers.
"""

from typing import Dict, Optional, Any
import re

def extract_poi_id(poi):
    """Extract POI ID with multiple fallback strategies."""
    poi_id = (
        poi.get("poi_id") or
        poi.get("id") or
        poi.get("osm_id") or
        poi.get("way_id") or
        poi.get("node_id") or
        poi.get("relation_id")
    )
    
    if poi_id:
        return str(poi_id)
    
    name = poi.get("name", "")
    if name:
        normalized = re.sub(r'[^\w\s-]', '', name.lower())
        normalized = re.sub(r'[-\s]+', '-', normalized)
        synthetic_id = f"synthetic_{normalized}"
        poi["synthetic_id"] = synthetic_id
        return synthetic_id
    
    return None

def preserve_poi_ids_batch(pois):
    """Ensure all POIs have valid IDs preserved."""
    print(f"Preserving POI IDs for {len(pois)} POIs")
    
    preserved_pois = []
    missing_ids = 0
    
    for poi in pois:
        poi_copy = poi.copy()
        original_id = extract_poi_id(poi_copy)
        
        if original_id:
            poi_copy["poi_id"] = original_id
        else:
            missing_ids += 1
            poi_copy["poi_id"] = f"emergency_{len(preserved_pois)}"
        
        for field in ["id", "osm_id", "way_id", "node_id", "relation_id"]:
            if field in poi_copy and field != "poi_id":
                del poi_copy[field]
        
        preserved_pois.append(poi_copy)
    
    print(f"POI ID preservation summary:")
    print(f"  Total POIs: {len(preserved_pois)}")
    print(f"  Missing IDs: {missing_ids}")
    print(f"  Preserved IDs: {len(preserved_pois) - missing_ids}")
    
    return preserved_pois

def validate_poi_ids(pois):
    """Validate that all POIs have valid IDs."""
    total_pois = len(pois)
    valid_pois = 0
    
    for poi in pois:
        poi_id = poi.get("poi_id")
        if poi_id and str(poi_id).strip():
            valid_pois += 1
    
    return {
        "total": total_pois,
        "valid": valid_pois,
        "validity_rate": valid_pois / total_pois if total_pois > 0 else 0
    }
