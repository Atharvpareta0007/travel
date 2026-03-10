"""
V13.0 POI ID Stabilizer
Ensures stable POI IDs across system runs.
"""

import hashlib
from typing import Dict, List, Any
import json

def generate_poi_id(poi: Dict[str, Any]) -> str:
    """
    Generate stable POI ID with fallback logic.
    
    Priority:
    1. OSM ID (if available)
    2. Hash-based ID from name + location
    3. Hash-based ID from name only
    
    Args:
        poi: POI dictionary
        
    Returns:
        Stable POI ID string
    """
    # Priority 1: Use OSM ID if available
    if poi.get("osm_id"):
        return f"osm_{poi['osm_id']}"
    
    # Priority 2: Use name + location for better uniqueness
    name = poi.get("name", "").strip()
    lat = poi.get("lat", poi.get("latitude", ""))
    lon = poi.get("lon", poi.get("longitude", ""))
    
    if name and lat and lon:
        # Create location-based hash for geographic uniqueness
        location_text = f"{name}_{lat}_{lon}"
        hash_id = hashlib.md5(location_text.encode()).hexdigest()[:10]
        return f"poi_{hash_id}"
    
    # Priority 3: Use name only as fallback
    if name:
        hash_id = hashlib.md5(name.encode()).hexdigest()[:10]
        return f"poi_{hash_id}"
    
    # Priority 4: Use tags or category as last resort
    tags = poi.get("tags", {})
    category = poi.get("category", "")
    
    if tags:
        tags_text = json.dumps(tags, sort_keys=True)
        hash_id = hashlib.md5(tags_text.encode()).hexdigest()[:10]
        return f"poi_{hash_id}"
    
    if category:
        hash_id = hashlib.md5(category.encode()).hexdigest()[:10]
        return f"poi_{hash_id}"
    
    # Priority 5: Generate random ID (should never happen)
    import random
    return f"poi_{random.randint(100000, 999999)}"

def stabilize_pois_ids(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Apply stable IDs to all POIs in a batch.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        List of POIs with stable IDs
    """
    print(f"🔧 Stabilizing IDs for {len(pois)} POIs...")
    
    stabilized_pois = []
    id_counts = {}
    
    for poi in pois:
        poi_copy = poi.copy()
        
        # Generate stable ID
        stable_id = generate_poi_id(poi_copy)
        
        # Track ID collisions
        id_counts[stable_id] = id_counts.get(stable_id, 0) + 1
        
        if id_counts[stable_id] > 1:
            # Add suffix for collisions
            stable_id = f"{stable_id}_{id_counts[stable_id] - 1}"
        
        # Apply ID to all relevant fields
        poi_copy["poi_id"] = stable_id
        poi_copy["id"] = stable_id
        
        # Ensure backward compatibility
        if "osm_id" not in poi_copy and "osm_id" in poi:
            poi_copy["osm_id"] = poi["osm_id"]
        
        stabilized_pois.append(poi_copy)
    
    # Report statistics
    unique_ids = len(set(poi["poi_id"] for poi in stabilized_pois))
    collisions = sum(1 for count in id_counts.values() if count > 1)
    
    print(f"✅ POI ID stabilization complete:")
    print(f"  Total POIs: {len(stabilized_pois)}")
    print(f"  Unique IDs: {unique_ids}")
    print(f"  Collisions resolved: {collisions}")
    
    return stabilized_pois

def validate_poi_ids(pois: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Validate POI ID stability and completeness.
    
    Args:
        pois: List of POI dictionaries
        
    Returns:
        Validation results
    """
    if not pois:
        return {"valid": False, "error": "No POIs to validate"}
    
    total_pois = len(pois)
    valid_ids = 0
    missing_ids = 0
    duplicate_ids = 0
    id_list = []
    
    for poi in pois:
        poi_id = poi.get("poi_id") or poi.get("id")
        
        if poi_id:
            valid_ids += 1
            id_list.append(poi_id)
        else:
            missing_ids += 1
    
    # Check for duplicates
    if id_list:
        unique_ids = len(set(id_list))
        duplicate_ids = len(id_list) - unique_ids
    
    validity_rate = valid_ids / total_pois if total_pois > 0 else 0
    
    result = {
        "valid": validity_rate == 1.0 and duplicate_ids == 0,
        "total_pois": total_pois,
        "valid_ids": valid_ids,
        "missing_ids": missing_ids,
        "duplicate_ids": duplicate_ids,
        "validity_rate": validity_rate,
        "issues": []
    }
    
    if missing_ids > 0:
        result["issues"].append(f"{missing_ids} POIs missing IDs")
    
    if duplicate_ids > 0:
        result["issues"].append(f"{duplicate_ids} duplicate IDs found")
    
    return result

# Global functions for easy import
def apply_poi_id_stability(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Apply POI ID stability to a batch of POIs."""
    return stabilize_pois_ids(pois)

def check_poi_id_stability(pois: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Check POI ID stability."""
    return validate_poi_ids(pois)
