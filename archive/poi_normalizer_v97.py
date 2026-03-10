"""
V9.7 POI Normalization Layer
Ensures all POIs have required fields before clustering and routing.
"""

from typing import Dict, List, Tuple
import re

def normalize_poi(poi: Dict, city_center: Tuple[float, float]) -> Dict:
    """
    Normalize POI to ensure all required fields exist.
    
    Args:
        poi: POI dictionary
        city_center: (lat, lon) tuple for fallback coordinates
        
    Returns:
        Normalized POI dictionary
    """
    # Create a copy to avoid modifying original
    normalized = poi.copy()
    
    # Normalize coordinates
    if "lat" not in normalized or normalized["lat"] is None:
        normalized["lat"] = city_center[0]
        print(f"  🔧 Added missing lat: {city_center[0]}")
    
    if "lon" not in normalized or normalized["lon"] is None:
        normalized["lon"] = city_center[1]
        print(f"  🔧 Added missing lon: {city_center[1]}")
    
    # Ensure coordinates are floats
    try:
        normalized["lat"] = float(normalized["lat"])
        normalized["lon"] = float(normalized["lon"])
    except (ValueError, TypeError):
        print(f"  ⚠️ Invalid coordinates, using city center")
        normalized["lat"] = city_center[0]
        normalized["lon"] = city_center[1]
    
    # Normalize category
    if "category" not in normalized or not normalized["category"]:
        normalized["category"] = "landmark"
        print(f"  🔧 Added default category: landmark")
    
    # Normalize authority score
    if "authority_score" not in normalized or normalized["authority_score"] is None:
        # Default score based on category
        category_scores = {
            "landmark": 75,
            "museum": 70,
            "heritage": 65,
            "culture": 60,
            "attraction": 55,
            "viewpoint": 50,
            "nature": 45,
            "experience": 40
        }
        normalized["authority_score"] = category_scores.get(normalized["category"], 50)
        print(f"  🔧 Added default authority_score: {normalized['authority_score']}")
    
    # Ensure score is numeric
    try:
        normalized["authority_score"] = float(normalized["authority_score"])
    except (ValueError, TypeError):
        normalized["authority_score"] = 50
    
    # Normalize name
    if "name" not in normalized or not normalized["name"]:
        normalized["name"] = f"Unnamed {normalized['category'].title()}"
        print(f"  🔧 Added default name: {normalized['name']}")
    
    # Normalize normalized_name
    if "normalized_name" not in normalized or not normalized["normalized_name"]:
        # Create normalized name from name
        name = normalized.get("name", "")
        normalized_name = re.sub(r'[^\w\s-]', '', name.lower())
        normalized_name = re.sub(r'[-\s]+', '-', normalized_name)
        normalized_name = normalized_name.strip('-')
        normalized["normalized_name"] = normalized_name
        print(f"  🔧 Added normalized_name: {normalized_name}")
    
    # Ensure poi_id exists
    if "poi_id" not in normalized or not normalized["poi_id"]:
        if "id" in normalized and normalized["id"]:
            normalized["poi_id"] = str(normalized["id"])
        else:
            # Generate synthetic ID from normalized name
            normalized["poi_id"] = f"synthetic_{normalized['normalized_name']}"
        print(f"  🔧 Added poi_id: {normalized['poi_id']}")
    
    # Remove any 'id' field to ensure consistency
    if "id" in normalized:
        del normalized["id"]
    
    return normalized

def normalize_pois_batch(pois: List[Dict], city_center: Tuple[float, float]) -> List[Dict]:
    """
    Normalize a batch of POIs.
    
    Args:
        pois: List of POI dictionaries
        city_center: (lat, lon) tuple for fallback coordinates
        
    Returns:
        List of normalized POI dictionaries
    """
    print(f"🔧 NORMALIZING {len(pois)} POIs")
    
    normalized_pois = []
    missing_fields = {
        'lat': 0,
        'lon': 0,
        'category': 0,
        'authority_score': 0,
        'name': 0,
        'normalized_name': 0,
        'poi_id': 0
    }
    
    for poi in pois:
        # Track missing fields before normalization
        if "lat" not in poi or poi["lat"] is None:
            missing_fields['lat'] += 1
        if "lon" not in poi or poi["lon"] is None:
            missing_fields['lon'] += 1
        if "category" not in poi or not poi["category"]:
            missing_fields['category'] += 1
        if "authority_score" not in poi or poi["authority_score"] is None:
            missing_fields['authority_score'] += 1
        if "name" not in poi or not poi["name"]:
            missing_fields['name'] += 1
        if "normalized_name" not in poi or not poi["normalized_name"]:
            missing_fields['normalized_name'] += 1
        if "poi_id" not in poi or not poi["poi_id"]:
            missing_fields['poi_id'] += 1
        
        # Normalize the POI
        normalized = normalize_poi(poi, city_center)
        normalized_pois.append(normalized)
    
    # Report missing fields
    print(f"📊 Missing fields summary:")
    for field, count in missing_fields.items():
        if count > 0:
            print(f"  {field}: {count} POIs")
    
    print(f"✅ Normalized {len(normalized_pois)} POIs")
    
    # Final validation
    final_validation = True
    for poi in normalized_pois:
        if not poi.get("poi_id") or not poi.get("name") or not poi.get("category") or poi.get("lat") is None or poi.get("lon") is None:
            print(f"❌ POI still missing required fields: {poi.get('name', 'Unknown')}")
            final_validation = False
    
    if final_validation:
        print(f"✅ All POIs have required fields: poi_id, name, category, lat, lon, authority_score")
    else:
        print(f"❌ Some POIs still missing required fields")
    
    return normalized_pois
