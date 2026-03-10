"""
V9 Region Mode Support
Handles multi-cluster regions like Goa, Rajasthan, Himachal, Kerala circuits

Detects region mode and performs spatial clustering for multi-day itineraries.
"""

from typing import List, Dict, Tuple, Optional
import math
from sklearn.cluster import KMeans
import numpy as np

def detect_region_mode(city_metadata: Dict) -> bool:
    """
    Detect if input should trigger region mode.
    
    Triggers if:
    - bounding box diagonal > 50km
    - area name matches state-level entity
    - more than 3 spatial clusters detected
    """
    
    # Check for state-level keywords
    state_keywords = {
        'goa', 'rajasthan', 'himachal', 'kerala', 'tamil nadu', 'karnataka',
        'uttarakhand', 'madhya pradesh', 'uttar pradesh', 'maharashtra',
        'gujarat', 'west bengal', 'punjab', 'haryana'
    }
    
    area_name = city_metadata.get('name', '').lower()
    is_state_entity = any(keyword in area_name for keyword in state_keywords)
    
    # Check bounding box size (if available)
    bbox = city_metadata.get('bounding_box')
    large_area = False
    if bbox and len(bbox) >= 4:
        # Calculate diagonal distance
        lat1, lon1, lat2, lon2 = bbox[:4]
        diagonal_km = calculate_distance(lat1, lon1, lat2, lon2)
        large_area = diagonal_km > 50  # 50km threshold
    
    return is_state_entity or large_area

def cluster_region_pois(pois: List[Dict], num_days: int) -> List[List[Dict]]:
    """
    Perform spatial clustering for region mode.
    
    Each cluster becomes one day's focus area.
    """
    if not pois or num_days <= 0:
        return [[] for _ in range(max(1, num_days))]
    
    # Extract coordinates
    coords = []
    valid_pois = []
    
    for poi in pois:
        lat = poi.get('lat')
        lon = poi.get('lon')
        if lat is not None and lon is not None:
            coords.append([lat, lon])
            valid_pois.append(poi)
    
    if not coords:
        return [[] for _ in range(num_days)]
    
    coords = np.array(coords)
    
    # Determine optimal number of clusters
    n_clusters = min(num_days, len(valid_pois))
    
    if n_clusters == 1:
        return [valid_pois]
    
    # Perform K-means clustering
    try:
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        cluster_labels = kmeans.fit_predict(coords)
    except Exception as e:
        print(f"❌ Clustering failed: {e}")
        # Fallback: simple geographic split
        return simple_geographic_split(valid_pois, num_days)
    
    # Group POIs by cluster
    clusters = [[] for _ in range(n_clusters)]
    
    for i, label in enumerate(cluster_labels):
        clusters[label].append(valid_pois[i])
    
    # Sort clusters by size (largest first) for better day planning
    clusters.sort(key=len, reverse=True)
    
    # If we have more clusters than days, merge smallest
    while len(clusters) > num_days:
        # Find two closest clusters to merge
        merged = False
        for i in range(len(clusters) - 1):
            for j in range(i + 1, len(clusters)):
                if clusters[i] and clusters[j]:
                    # Calculate distance between cluster centers
                    center1 = calculate_cluster_center(clusters[i])
                    center2 = calculate_cluster_center(clusters[j])
                    distance = calculate_distance(center1[0], center1[1], center2[0], center2[1])
                    
                    if distance < 30:  # 30km threshold for merging
                        clusters[i].extend(clusters[j])
                        clusters.pop(j)
                        merged = True
                        break
            if merged:
                break
        
        if not merged:
            # Force merge smallest with largest
            clusters[0].extend(clusters[-1])
            clusters.pop()
    
    print(f"=== V9 REGION MODE ===")
    print(f"Detected: {len(clusters)} clusters for {num_days} days")
    for i, cluster in enumerate(clusters):
        print(f"Cluster {i+1}: {len(cluster)} POIs")
    print(f"=====================")
    
    return clusters

def simple_geographic_split(pois: List[Dict], num_days: int) -> List[List[Dict]]:
    """Fallback geographic split when clustering fails."""
    if not pois:
        return [[] for _ in range(num_days)]
    
    # Sort by longitude (west to east)
    sorted_pois = sorted(pois, key=lambda x: x.get('lon', 0))
    
    # Split evenly
    chunk_size = max(1, len(sorted_pois) // num_days)
    clusters = []
    
    for i in range(num_days):
        start_idx = i * chunk_size
        end_idx = start_idx + chunk_size if i < num_days - 1 else len(sorted_pois)
        clusters.append(sorted_pois[start_idx:end_idx])
    
    return clusters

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

def calculate_cluster_center(cluster: List[Dict]) -> Tuple[float, float]:
    """Calculate geographic center of a cluster."""
    if not cluster:
        return (0, 0)
    
    lats = [poi.get('lat', 0) for poi in cluster if poi.get('lat') is not None]
    lons = [poi.get('lon', 0) for poi in cluster if poi.get('lon') is not None]
    
    if not lats or not lons:
        return (0, 0)
    
    return (sum(lats) / len(lats), sum(lons) / len(lons))

def get_cluster_characteristics(cluster: List[Dict]) -> Dict:
    """Analyze cluster characteristics for archetype detection."""
    if not cluster:
        return {'type': 'empty', 'dominant_categories': []}
    
    categories = {}
    for poi in cluster:
        cat = (poi.get('category') or 'unknown').lower()
        categories[cat] = categories.get(cat, 0) + 1
    
    # Sort by frequency
    sorted_cats = sorted(categories.items(), key=lambda x: x[1], reverse=True)
    
    return {
        'size': len(cluster),
        'dominant_categories': [cat for cat, count in sorted_cats[:3]],
        'category_distribution': dict(sorted_cats)
    }
