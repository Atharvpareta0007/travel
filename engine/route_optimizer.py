import math
from typing import List, Dict, Any

def optimize_route(cities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Nearest neighbor heuristic to minimize travel distance between cities.
    Starts from the city with the highest tourism_score.
    """
    if not cities:
        return []
    
    if len(cities) <= 1:
        return cities

    # Start with the highest tourism score city
    sorted_by_score = sorted(cities, key=lambda x: x['tourism_score'], reverse=True)
    unvisited = cities[:]
    start_node = sorted_by_score[0]
    unvisited.remove(start_node)
    
    ordered_route = [start_node]
    current = start_node

    while unvisited:
        # Find nearest neighbor
        nearest = None
        min_dist = float('inf')
        
        for candidate in unvisited:
            dist = _haversine(
                current['lat'], current['lon'],
                candidate['lat'], candidate['lon']
            )
            if dist < min_dist:
                min_dist = dist
                nearest = candidate
        
        ordered_route.append(nearest)
        unvisited.remove(nearest)
        current = nearest

    return ordered_route

def _haversine(lat1, lon1, lat2, lon2):
    """
    Calculate the great circle distance in kilometers.
    """
    # Radius of earth in kilometers
    R = 6371.0
    
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    
    a = (math.sin(dlat / 2)**2 + 
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2)**2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c
