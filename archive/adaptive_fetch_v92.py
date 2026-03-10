"""
V9.2 Adaptive OSM Fetch Strategy
Dynamic POI fetching based on geographic scale and density
"""

from typing import List, Dict, Tuple, Optional
import time
import math
from services.geo_normalizer_v92 import normalize_geographic_input_cached
from services.geo_scaler_v92 import determine_geo_mode, get_fetch_strategy
from services.resilience_layer_v921 import get_resilient_overpass

_region_grid_penalty = 0

def adaptive_osm_fetch(query_string: str, max_pois: int = 5000) -> List[Dict]:
    """
    Adaptive OSM POI fetching based on geographic scale with cached geo normalization.
    
    Args:
        query_string: Geographic query
        max_pois: Maximum POIs to fetch (prevents memory issues)
        
    Returns:
        List of POI dictionaries
    """
    try:
        # Step 1: Geographic Normalization (with caching)
        geo_meta = normalize_geographic_input_cached(query_string)
        geo_mode = determine_geo_mode(geo_meta)
        
        # Step 2: Get optimized strategy
        from services.geo_scaler_v92 import get_fetch_strategy
        strategy = get_fetch_strategy(geo_mode, 2)  # Default 2 days for fetch optimization
        
        print(f"=== V9.2 ADAPTIVE FETCH ===")
        print(f"Query: {query_string}")
        print(f"Mode: {geo_mode}")
        print(f"Strategy: {strategy}")
        print(f"========================")
        
        # Step 2: Choose fetch method based on mode
        if geo_mode == "micro_city":
            pois = fetch_micro_city(geo_meta, strategy, max_pois)
        elif geo_mode == "city":
            pois = fetch_city(geo_meta, strategy, max_pois)
        elif geo_mode == "region":
            pois = fetch_region(geo_meta, strategy, max_pois)
        elif geo_mode == "country":
            pois = fetch_country(geo_meta, strategy, max_pois)
        else:
            pois = fetch_city(geo_meta, strategy, max_pois)
        
        print(f"🎯 Fetch complete: {len(pois)} POIs found")
        return pois
        
    except ImportError as e:
        raise RuntimeError(f"Geo normalizer import failed — check function name: {e}")
    except Exception as e:
        print(f"❌ Adaptive fetch failed: {e}")
        return []

def retry_with_doubled_radius(geo_meta: Dict, strategy: Dict, max_pois: int) -> List[Dict]:
    """Retry fetch with doubled radius."""
    
    center = geo_meta["center"]
    original_radius = strategy["radius_km"]
    doubled_radius = min(original_radius * 2, strategy["max_radius_km"])
    
    print(f"🔄 Retrying with radius: {original_radius}km → {doubled_radius}km")
    
    return fetch_osm_radius(center[0], center[1], doubled_radius, max_pois)

def fetch_micro_city(geo_meta: Dict, strategy: Dict, max_pois: int) -> List[Dict]:
    """Fetch POIs for micro city (small radius)."""
    center = geo_meta["center"]
    radius = strategy["radius_km"]
    
    # Simple radius fetch
    pois = fetch_osm_radius(center[0], center[1], radius, max_pois)
    return pois

def fetch_city(geo_meta: Dict, strategy: Dict, max_pois: int) -> List[Dict]:
    """Fetch POIs for city with adaptive radius."""
    center = geo_meta["center"]
    base_radius = strategy["radius_km"]
    max_radius = strategy["max_radius_km"]
    
    # Try base radius first
    pois = fetch_osm_radius(center[0], center[1], base_radius, max_pois)
    
    # Expand if density is low
    if len(pois) < strategy["density_threshold"] and base_radius < max_radius:
        print(f"🔄 Expanding radius from {base_radius}km to {max_radius}km")
        pois = fetch_osm_radius(center[0], center[1], max_radius, max_pois)
    
    return pois

def build_osm_query(min_lat: float, min_lon: float, max_lat: float, max_lon: float, limit: int = 500) -> str:
    """Build aggressive performance-optimized Overpass query with reduced output size."""
    
    return f"""
    [out:json][timeout:30];
    (
      node["tourism"~"attraction|museum|viewpoint"]({min_lat},{min_lon},{max_lat},{max_lon});
      way["tourism"~"attraction|museum|viewpoint"]({min_lat},{min_lon},{max_lat},{max_lon});
      relation["tourism"~"attraction|museum|viewpoint"]({min_lat},{min_lon},{max_lat},{max_lon});
      
      node["historic"~"monument|castle|archaeological_site"]({min_lat},{min_lon},{max_lat},{max_lon});
      way["historic"~"monument|castle|archaeological_site"]({min_lat},{min_lon},{max_lat},{max_lon});
      relation["historic"~"monument|castle|archaeological_site"]({min_lat},{min_lon},{max_lat},{max_lon});
      
      node["leisure"="park"]({min_lat},{min_lon},{max_lat},{max_lon});
      way["leisure"="park"]({min_lat},{min_lon},{max_lat},{max_lon});
      relation["leisure"="park"]({min_lat},{min_lon},{max_lat},{max_lon});
      
      node["amenity"="place_of_worship"]({min_lat},{min_lon},{max_lat},{max_lon});
      way["amenity"="place_of_worship"]({min_lat},{min_lon},{max_lat},{max_lon});
    );
    out center;
    """

def apply_rough_scoring(pois: List[Dict]) -> List[Dict]:
    """Apply rough scoring for pre-trimming large POI sets."""
    
    def rough_score(poi):
        score = 0
        tags = poi.get("tags", {})
        
        # Tourism priority
        tourism = tags.get("tourism", "")
        if tourism in ["attraction", "museum"]:
            score += 100
        elif tourism in ["theme_park", "zoo", "aquarium"]:
            score += 80
        elif tourism:
            score += 50
            
        # Historic priority
        historic = tags.get("historic", "")
        if historic in ["monument", "castle", "archaeological_site"]:
            score += 90
        elif historic in ["ruins", "fort"]:
            score += 70
        elif historic:
            score += 40
            
        # Worship priority
        if tags.get("amenity") == "place_of_worship":
            score += 60
            
        # Leisure priority
        leisure = tags.get("leisure", "")
        if leisure in ["park", "garden"]:
            score += 50
        elif leisure:
            score += 30
            
        # Natural priority
        natural = tags.get("natural", "")
        if natural:
            score += 40
            
        # Name bonus (longer names might be more significant)
        name = tags.get("name", "")
        if len(name) > 10:
            score += 10
            
        return score
    
    # Score and sort
    scored_pois = []
    for poi in pois:
        poi["rough_score"] = rough_score(poi)
        scored_pois.append(poi)
    
    # Sort by rough score descending
    scored_pois.sort(key=lambda x: -x.get("rough_score", 0))
    
    return scored_pois

def fetch_region(geo_meta: Dict, strategy: Dict, max_pois: int) -> List[Dict]:
    """Fetch POIs for region using grid approach with early filtering."""
    global _region_grid_penalty
    bbox = geo_meta["bbox"]
    
    # Adjust grid cells based on previous runtime penalties
    grid_cells = max(1, strategy["grid_cells"] - _region_grid_penalty)
    
    # Create grid cells
    grid_size = max(1, int(math.sqrt(grid_cells)))
    lat_step = (bbox[1] - bbox[0]) / grid_size
    lon_step = (bbox[3] - bbox[2]) / grid_size
    
    all_pois = []
    pois_per_cell = max_pois // grid_cells
    fail_fast_threshold = 800  # Stop fetching if first cell is too dense
    
    start_time = time.time()
    
    for i in range(grid_size):
        for j in range(grid_size):
            # Calculate cell bbox
            min_lat = bbox[0] + i * lat_step
            max_lat = bbox[0] + (i + 1) * lat_step
            min_lon = bbox[2] + j * lon_step
            max_lon = bbox[2] + (j + 1) * lon_step
            
            cell_num = i*grid_size + j + 1
            print(f"🔍 Fetching grid cell {cell_num}/{grid_cells}")
            
            # Delay to reduce burst pressure
            time.sleep(1.5)
            
            # Fetch POIs for this cell with hard cap
            cell_pois = fetch_osm_bbox(min_lat, min_lon, max_lat, max_lon, pois_per_cell)
            
            # Fail-fast: if first cell has >800 POIs, stop additional cells
            if cell_num == 1 and len(cell_pois) > fail_fast_threshold:
                print(f"⚡ FAIL-FAST: Cell {cell_num} has {len(cell_pois)} POIs > {fail_fast_threshold}, stopping additional fetches")
                print(f"🎯 Region sampling sufficient with {len(cell_pois)} POIs")
                all_pois.extend(cell_pois[:1200])  # Limit first cell
                break  # Exit grid loop
            
            # Hard cap: abort cell if too many elements
            if len(cell_pois) > 20000:
                print(f"⚠️ Grid cell {cell_num} exceeded 20,000 POIs ({len(cell_pois)}), shrinking bbox")
                # Shrink bbox and retry with smaller area
                shrink_factor = 0.5
                min_lat = min_lat + (max_lat - min_lat) * (1 - shrink_factor) / 2
                max_lat = max_lat - (max_lat - min_lat) * (1 - shrink_factor) / 2
                min_lon = min_lon + (max_lon - min_lon) * (1 - shrink_factor) / 2
                max_lon = max_lon - (max_lon - min_lon) * (1 - shrink_factor) / 2
                cell_pois = fetch_osm_bbox(min_lat, min_lon, max_lat, max_lon, pois_per_cell)
            
            print(f"  Cell {cell_num}: {len(cell_pois)} POIs")
            all_pois.extend(cell_pois)
            
            # Fail-fast break condition
            if cell_num == 1 and len(cell_pois) > fail_fast_threshold:
                break
    
    # Remove duplicates
    unique_pois = remove_duplicate_pois(all_pois)
    print(f"🧹 After deduplication: {len(unique_pois)} POIs")
    
    # Early density management for regions with aggressive pre-scoring trim
    if len(unique_pois) > 1000:
        print(f"⚡ PRE-SCORING TRIM: {len(unique_pois)} POIs > 1000, applying heuristic filter")
        # Apply enhanced basic scoring for aggressive pre-trimming
        unique_pois = apply_rough_scoring(unique_pois)
        # Keep top 800 for regions (more aggressive than 1200)
        unique_pois = unique_pois[:800]
        print(f"  Pre-trimmed to {len(unique_pois)} POIs before wiki scoring")
    elif len(unique_pois) > 4000:
        print(f"🏙️ Region mode: {len(unique_pois)} POIs > 4000, applying mega_city density management")
        # Apply rough scoring for pre-trimming
        unique_pois = apply_rough_scoring(unique_pois)
        # Keep top 1200 for regions
        unique_pois = unique_pois[:1200]
        print(f"  Pre-trimmed to {len(unique_pois)} POIs")
    
    # Limit to max_pois
    if len(unique_pois) > max_pois:
        unique_pois = unique_pois[:max_pois]
        
    runtime = time.time() - start_time
    print(f"⏱️ Total Region Fetch Time: {runtime:.2f}s")
    if runtime > 15.0:
        _region_grid_penalty += 1
        print(f"⚠️ Region fetching took >15s. Increased grid cell penalty to {_region_grid_penalty} for next calls.")
    
    return unique_pois

def fetch_country(geo_meta: Dict, strategy: Dict, max_pois: int) -> List[Dict]:
    """Fetch POIs for country using major cities approach."""
    
    # Step 1: Get major cities in country
    major_cities = get_major_cities(geo_meta["name"], strategy["max_clusters"])
    
    if not major_cities:
        print("⚠️ No major cities found, using center point")
        return fetch_city(geo_meta, strategy, max_pois)
    
    print(f"🏙️ Found {len(major_cities)} major cities")
    
    all_pois = []
    pois_per_city = max_pois // len(major_cities)
    
    # Step 2: Fetch POIs around each major city
    for city in major_cities:
        city_pois = fetch_osm_radius(
            city["lat"], city["lon"], 
            strategy["radius_km"], 
            pois_per_city
        )
        all_pois.extend(city_pois)
    
    # Step 3: Remove duplicates and limit
    unique_pois = remove_duplicate_pois(all_pois)
    
    if len(unique_pois) > max_pois:
        unique_pois = unique_pois[:max_pois]
    
    return unique_pois

def fetch_osm_radius(lat: float, lon: float, radius_km: float, limit: int) -> List[Dict]:
    """Fetch POIs within radius of a point."""
    
    # Convert radius to bounding box
    lat_offset = radius_km / 111.0
    lon_offset = radius_km / (111.0 * math.cos(math.radians(lat)))
    
    min_lat = lat - lat_offset
    max_lat = lat + lat_offset
    min_lon = lon - lon_offset
    max_lon = lon + lon_offset
    
    return fetch_osm_bbox(min_lat, min_lon, max_lat, max_lon, limit)

def fetch_osm_bbox(min_lat: float, min_lon: float, max_lat: float, max_lon: float, max_pois: int = 1200) -> List[Dict]:
    """Fetch POIs from Overpass API with bbox and immediate pre-filtering."""
    
    # Build optimized query
    query = build_osm_query(min_lat, min_lon, max_lat, max_lon, limit=500)
    
    print(f"🌐 Fetching OSM data for bbox ({min_lat:.3f},{min_lon:.3f}) to ({max_lat:.3f},{max_lon:.3f})")
    
    try:
        response = requests.post(
            "https://overpass-api.de/api/interpreter",
            data=query,
            headers={'User-Agent': 'TravelIntelligence/1.0 (OSM data access)'},
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        raw_elements = data.get("elements", [])
        
        print(f"📊 Raw OSM response: {len(raw_elements)} elements")
        
        # Convert to POI format
        pois = []
        for element in raw_elements:
            if element.get("type") == "node":
                poi = {
                    "id": f"node_{element['id']}",
                    "lat": element["lat"],
                    "lon": element["lon"],
                    "tags": element.get("tags", {}),
                    "type": "node"
                }
                
                # Add name from tags
                name = element["tags"].get("name", "")
                if name:
                    poi["name"] = name
                
                pois.append(poi)
        
        # ⚡ IMMEDIATE PRE-FILTERING - Reduce from 3000+ to 120 POIs
        if len(pois) > max_pois:
            print(f"⚡ IMMEDIATE PRE-FILTER: {len(pois)} → {max_pois} POIs")
            
            # Apply importance scoring
            for poi in pois:
                score = 0
                tags = poi.get("tags", {})
                
                # Tourism priority
                tourism = tags.get("tourism", "")
                if tourism in ["attraction", "museum"]:
                    score += 100
                elif tourism in ["theme_park", "zoo"]:
                    score += 80
                elif tourism:
                    score += 50
                
                # Historic priority
                if tags.get("historic"):
                    score += 80
                
                # Name presence
                if poi.get("name"):
                    score += 20
                
                # Wikipedia presence
                if tags.get("wikipedia"):
                    score += 30
                
                poi["_importance_score"] = score
            
            # Sort by importance and take top N
            pois.sort(key=lambda x: x.get("_importance_score", 0), reverse=True)
            pois = pois[:max_pois]
            
            # Clean up temporary scores
            for poi in pois:
                poi.pop("_importance_score", None)
            
            print(f"⚡ Pre-filtered to {len(pois)} high-importance POIs")
        
        return pois
        
    except requests.exceptions.Timeout:
        print(f"⏱️ Overpass timeout for bbox query")
        return []
    except Exception as e:
        print(f"❌ Overpass error: {e}")
        return []

def convert_osm_element(element: Dict) -> Optional[Dict]:
    """Convert OSM element to standard POI format."""
    
    tags = element.get("tags", {})
    
    # Skip if missing essential data
    if not tags.get("name"):
        return None
    
    # Extract coordinates
    if element["type"] == "node":
        lat = element.get("lat")
        lon = element.get("lon")
    else:
        # For ways/relations, use center if available
        center = element.get("center", {})
        lat = center.get("lat")
        lon = center.get("lon")
    
    if not lat or not lon:
        return None
    
    # Create POI
    poi = {
        "id": str(element.get("id", "")),
        "name": tags.get("name", ""),
        "lat": lat,
        "lon": lon,
        "category": determine_category(tags),
        "tags": tags,
        "osm_type": element.get("type", ""),
        "osm_id": element.get("id", "")
    }
    
    return poi

def determine_category(tags: Dict) -> str:
    """Determine POI category from OSM tags."""
    
    tourism = tags.get("tourism", "")
    historic = tags.get("historic", "")
    amenity = tags.get("amenity", "")
    leisure = tags.get("leisure", "")
    
    if tourism:
        return tourism
    elif historic:
        return historic
    elif amenity:
        return amenity
    elif leisure:
        return leisure
    else:
        return "attraction"

def get_major_cities(country_name: str, max_cities: int) -> List[Dict]:
    """Get major cities for a country with importance filter."""
    
    try:
        from services.resilience_layer_v921 import get_resilient_nominatim
        
        # Use structured search for better city detection
        # https://nominatim.openstreetmap.org/search?q=city&country=France&limit=10
        params = {
            "q": "city",
            "country": country_name,
            "limit": 10,
            "format": "json"
        }
        
        # Assuming get_resilient_nominatim can handle params or we construct query string
        query = f"city&country={country_name}&limit=10"
        results = get_resilient_nominatim(query)
        
        if not results:
            return []
            
        # Ensure result is a list
        if isinstance(results, dict):
            results = [results]
            
        cities = []
        for res in results:
            # Fix 3: Filter type = city and importance > 0.5
            res_type = res.get("type", "")
            importance = float(res.get("importance", 0))
            
            if res_type == "city" and importance > 0.5:
                cities.append({
                    "name": res.get("display_name", "").split(",")[0],
                    "lat": float(res.get("lat", 0)),
                    "lon": float(res.get("lon", 0)),
                    "importance": importance
                })
        
        # Sort and limit
        cities.sort(key=lambda x: x["importance"], reverse=True)
        return cities[:max_cities]
        
    except Exception as e:
        print(f"❌ Failed to get major cities: {e}")
        return []

def remove_duplicate_pois(pois: List[Dict]) -> List[Dict]:
    """Remove duplicate POIs based on name and location."""
    
    seen = set()
    unique_pois = []
    
    for poi in pois:
        # Create key from name and approximate location
        name = poi.get("name", "").lower()
        lat = round(poi.get("lat", 0), 4)
        lon = round(poi.get("lon", 0), 4)
        
        key = f"{name}_{lat}_{lon}"
        
        if key not in seen:
            seen.add(key)
            unique_pois.append(poi)
    
    return unique_pois

# Test function
def test_adaptive_fetch():
    """Test adaptive fetch with various locations."""
    
    test_cases = [
        "Paris",
        "Rajasthan",
        "France",
        "Varanasi"
    ]
    
    print("🧪 Testing V9.2 Adaptive Fetch")
    print("=" * 50)
    
    for query in test_cases:
        try:
            pois = adaptive_osm_fetch(query, max_pois=1000)
            print(f"✅ {query}: {len(pois)} POIs")
        except Exception as e:
            print(f"❌ {query}: {e}")
        print()

if __name__ == "__main__":
    test_adaptive_fetch()
