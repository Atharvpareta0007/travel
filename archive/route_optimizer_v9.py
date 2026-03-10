"""
V9 Route Optimizer
Replaces naive nearest neighbor with weighted routing

Improvements:
- Weighted nearest neighbor
- Penalize backtracking > 2km
- Keep anchor first
- Time-aware meal clustering
"""

from typing import List, Dict, Tuple, Optional
import math

def check_distance_guard(route: List[Dict], geo_mode: str = "city") -> List[Dict]:
    """
    Feature 3 — Route Distance Guard
    Rules:
    - City mode: max_distance = 25 km
    - Region mode: max_distance = 40 km
    - Country mode: max_distance = 80 km
    
    If exceeded: remove geographic outlier POI and re-optimize.
    """
    if not route or len(route) < 3:
        return route
        
    thresholds = {
        "city": 25,
        "region": 40,
        "country": 80,
        "micro_city": 15
    }
    
    max_allowed = thresholds.get(geo_mode, 40)
    total_dist = calculate_total_distance(route)
    
    if total_dist <= max_allowed:
        return route
        
    print(f"⚠️ DISTANCE GUARD TRIGGERED: {total_dist:.1f}km > {max_allowed}km for {geo_mode} mode")
    
    # Find the POI whose removal reduces the total distance the most
    # (excluding landmarks/anchors where possible)
    best_removal_idx = -1
    max_reduction = 0
    
    for i in range(len(route)):
        # Calculate current local distance: (i-1 -> i) + (i -> i+1)
        # Calculate new local distance: (i-1 -> i+1)
        
        # Don't remove index 0 (usually the anchor) or landmarks
        if i == 0 or route[i].get("landmark_boost", False):
            continue
            
        p_prev = route[i-1]
        p_curr = route[i]
        p_next = route[i+1] if i < len(route)-1 else None
        
        d1 = calculate_distance(p_prev.get('lat'), p_prev.get('lon'), p_curr.get('lat'), p_curr.get('lon'))
        d2 = calculate_distance(p_curr.get('lat'), p_curr.get('lon'), p_next.get('lat'), p_next.get('lon')) if p_next else 0
        
        d_combined = d1 + d2
        
        # If we remove i, the new distance is between i-1 and i+1
        d_new = calculate_distance(p_prev.get('lat'), p_prev.get('lon'), p_next.get('lat'), p_next.get('lon')) if p_next else 0
        
        reduction = d_combined - d_new
        if reduction > max_reduction:
            max_reduction = reduction
            best_removal_idx = i
            
    if best_removal_idx != -1:
        outlier = route.pop(best_removal_idx)
        print(f"✂️ Removed outlier to satisfy Distance Guard: {outlier.get('name')} (Reduction: {max_reduction:.1f}km)")
        # Recursive check to ensure it's now under limit
        return check_distance_guard(route, geo_mode)
        
    return route

def optimized_route(pois: List[Dict]) -> List[Dict]:
    """
    Optimize route with weighted nearest neighbor algorithm.
    
    Args:
        pois: List of POI dictionaries with lat/lon
        
    Returns:
        Reordered POI list for optimal routing
    """
    if not pois or len(pois) <= 1:
        return pois
    
    try:
        # Keep anchor first if present
        anchor = find_anchor(pois)
        remaining_pois = pois.copy()
        
        if anchor:
            remaining_pois.remove(anchor)
            optimized = [anchor]
        else:
            optimized = []
        
        current_location = anchor if anchor else remaining_pois[0]
        remaining_pois.remove(current_location) if not anchor else None
        
        # Build route using weighted nearest neighbor
        while remaining_pois:
            next_poi = find_best_next_poi(current_location, remaining_pois)
            optimized.append(next_poi)
            remaining_pois.remove(next_poi)
            current_location = next_poi
        
        print(f"=== V9 ROUTE OPTIMIZER ===")
        print(f"Route optimized for {len(optimized)} POIs")
        print(f"Total distance: {calculate_total_distance(optimized):.2f} km")
        print(f"=========================")
        
        return optimized
        
    except Exception as e:
        print(f"❌ Route optimization failed: {e}")
        return pois  # Fallback to original order

def find_anchor(pois: List[Dict]) -> Optional[Dict]:
    """Find the anchor POI (highest score)."""
    if not pois:
        return None
    
    # Anchor is the POI with highest v8_final_score
    return max(pois, key=lambda x: x.get('v8_final_score', 0) or 0)

def find_best_next_poi(current_poi: Dict, candidates: List[Dict]) -> Dict:
    """
    Find the best next POI using weighted scoring.
    
    Factors:
    - Distance (primary)
    - Score (secondary)
    - Backtracking penalty
    """
    if not candidates:
        return None
    
    best_poi = None
    best_score = -float('inf')
    
    current_lat = current_poi.get('lat', 0)
    current_lon = current_poi.get('lon', 0)
    
    for candidate in candidates:
        candidate_lat = candidate.get('lat', 0)
        candidate_lon = candidate.get('lon', 0)
        
        # Calculate distance
        distance = calculate_distance(current_lat, current_lon, candidate_lat, candidate_lon)
        
        # Calculate weighted score
        candidate_score = candidate.get('v8_final_score', 0) or 0
        
        # Apply backtracking penalty
        backtracking_penalty = calculate_backtracking_penalty(current_poi, candidate, distance)
        
        # Final weighted score (lower distance is better, higher score is better)
        # Normalize distance (closer = higher score)
        distance_score = max(0, 100 - distance)  # 100 points max for 0km distance
        
        weighted_score = (distance_score * 0.6) + (candidate_score * 0.3) - backtracking_penalty
        
        if weighted_score > best_score:
            best_score = weighted_score
            best_poi = candidate
    
    return best_poi

def calculate_backtracking_penalty(from_poi: Dict, to_poi: Dict, distance: float) -> float:
    """
    Calculate penalty for backtracking or inefficient routing.
    """
    penalty = 0
    
    # Large distance penalty (> 2km)
    if distance > 2:
        penalty += (distance - 2) * 5  # 5 points per km over 2km
    
    # Cross-city penalty (> 5km)
    if distance > 5:
        penalty += (distance - 5) * 10  # Additional penalty for long jumps
    
    # Direction change penalty (simplified)
    # This would require tracking previous direction for full implementation
    if distance > 3:
        penalty += 2  # Small penalty for significant direction changes
    
    return penalty

def calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two coordinates in kilometers."""
    if None in (lat1, lon1, lat2, lon2):
        return 0
    
    # Haversine formula
    R = 6371  # Earth's radius in kilometers
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat/2)**2 + 
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

def calculate_total_distance(pois: List[Dict]) -> float:
    """Calculate total distance of a route."""
    if not pois or len(pois) < 2:
        return 0
    
    total_distance = 0
    
    for i in range(len(pois) - 1):
        current = pois[i]
        next_poi = pois[i + 1]
        
        distance = calculate_distance(
            current.get('lat', 0), current.get('lon', 0),
            next_poi.get('lat', 0), next_poi.get('lon', 0)
        )
        total_distance += distance
    
    return total_distance

def optimize_meal_timing(pois: List[Dict], meal_times: List[Dict]) -> List[Dict]:
    """
    Optimize meal timing within the route.
    
    Args:
        pois: List of POIs
        meal_times: List of meal POIs with preferred times
        
    Returns:
        Optimized route with meals properly placed
    """
    if not pois or not meal_times:
        return pois
    
    optimized_route = pois.copy()
    
    # Simple implementation: insert meals at logical positions
    # Lunch around middle, dinner at end
    
    for meal in meal_times:
        meal_type = meal.get('meal_type', 'lunch')
        
        if meal_type == 'lunch':
            # Insert lunch around 40-60% through the route
            insert_position = max(1, int(len(optimized_route) * 0.5))
        elif meal_type == 'dinner':
            # Insert dinner near the end
            insert_position = max(len(optimized_route) - 1, 1)
        else:
            continue
        
        # Find best nearby POI for meal clustering
        best_position = find_best_meal_position(optimized_route, meal, insert_position)
        
        if best_position is not None:
            optimized_route.insert(best_position, meal)
    
    return optimized_route

def find_best_meal_position(route: List[Dict], meal: Dict, target_position: int) -> Optional[int]:
    """Find the best position to insert a meal POI."""
    
    if not route:
        return 0
    
    meal_lat = meal.get('lat', 0)
    meal_lon = meal.get('lon', 0)
    
    best_position = target_position
    best_distance = float('inf')
    
    # Check positions around target
    search_range = max(1, len(route) // 4)
    start_pos = max(0, target_position - search_range)
    end_pos = min(len(route), target_position + search_range)
    
    for pos in range(start_pos, end_pos + 1):
        # Calculate distance to nearest POI
        if pos < len(route):
            nearby_poi = route[pos]
            distance = calculate_distance(
                meal_lat, meal_lon,
                nearby_poi.get('lat', 0), nearby_poi.get('lon', 0)
            )
            
            if distance < best_distance:
                best_distance = distance
                best_position = pos
    
    return best_position

def validate_route_quality(route: List[Dict]) -> Dict:
    """Validate route quality and return metrics."""
    
    if not route:
        return {'valid': False, 'error': 'Empty route'}
    
    total_distance = calculate_total_distance(route)
    avg_distance = total_distance / max(1, len(route) - 1)
    
    # Count long jumps (> 3km)
    long_jumps = 0
    for i in range(len(route) - 1):
        current = route[i]
        next_poi = route[i + 1]
        distance = calculate_distance(
            current.get('lat', 0), current.get('lon', 0),
            next_poi.get('lat', 0), next_poi.get('lon', 0)
        )
        if distance > 3:
            long_jumps += 1
    
    # Calculate route efficiency (lower is better)
    max_possible_distance = len(route) * 10  # Assume 10km max per leg
    efficiency = 1 - (total_distance / max_possible_distance)
    
    return {
        'valid': True,
        'total_distance': total_distance,
        'avg_distance': avg_distance,
        'long_jumps': long_jumps,
        'efficiency': max(0, efficiency),
        'pois': len(route)
    }

# Test function
def test_route_optimizer():
    """Test route optimizer with sample POIs."""
    
    # Sample POIs in a city (simplified coordinates)
    sample_pois = [
        {'name': 'Anchor Point', 'lat': 28.6139, 'lon': 77.2090, 'v8_final_score': 95},
        {'name': 'Far Point', 'lat': 28.6500, 'lon': 77.2500, 'v8_final_score': 80},
        {'name': 'Medium Point', 'lat': 28.6200, 'lon': 77.2200, 'v8_final_score': 85},
        {'name': 'Close Point', 'lat': 28.6150, 'lon': 77.2120, 'v8_final_score': 75},
        {'name': 'Another Point', 'lat': 28.6300, 'lon': 77.2300, 'v8_final_score': 70},
    ]
    
    print("🧪 Testing route optimizer")
    optimized = optimized_route(sample_pois)
    
    print("Optimized route:")
    for i, poi in enumerate(optimized):
        print(f"  {i+1}. {poi['name']}")
    
    metrics = validate_route_quality(optimized)
    print(f"Route metrics: {metrics}")

if __name__ == "__main__":
    test_route_optimizer()
