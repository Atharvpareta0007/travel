"""
V9.7 Geographic Clustering - Groups POIs by distance before scheduling.
"""

from typing import List, Dict, Tuple
import numpy as np
from sklearn.cluster import KMeans
from collections import defaultdict

def cluster_pois_geographically(pois: List[Dict], num_clusters: int = 3) -> List[List[Dict]]:
    """
    Group POIs by geographic proximity before scheduling.
    
    Args:
        pois: List of POIs with lat/lon coordinates
        num_clusters: Number of geographic clusters to create
        
    Returns:
        List of POI clusters
    """
    if not pois or len(pois) <= num_clusters:
        # If too few POIs, return as single cluster
        return [pois]
    
    print(f"🗺️ GEOGRAPHIC CLUSTERING: {len(pois)} POIs → {num_clusters} clusters")
    
    # Extract coordinates
    coords = []
    valid_pois = []
    
    for poi in pois:
        lat = poi.get('lat')
        lon = poi.get('lon')
        
        if lat is not None and lon is not None:
            try:
                coords.append([float(lat), float(lon)])
                valid_pois.append(poi)
            except (ValueError, TypeError):
                print(f"⚠️ Invalid coordinates for {poi.get('name', 'Unknown')}: {lat}, {lon}")
                continue
    
    if len(valid_pois) <= num_clusters:
        return [valid_pois]
    
    coords = np.array(coords)
    
    # Perform K-means clustering
    kmeans = KMeans(n_clusters=num_clusters, random_state=42, n_init=10)
    cluster_labels = kmeans.fit_predict(coords)
    
    # Group POIs by cluster
    clusters = [[] for _ in range(num_clusters)]
    
    for i, poi in enumerate(valid_pois):
        cluster_id = cluster_labels[i]
        clusters[cluster_id].append(poi)
    
    # Report cluster sizes
    for i, cluster in enumerate(clusters):
        print(f"  Cluster {i+1}: {len(cluster)} POIs")
    
    return clusters

def optimize_cluster_order(clusters: List[List[Dict]], start_lat: float, start_lon: float) -> List[List[Dict]]:
    """
    Optimize the order of clusters based on distance from starting point.
    
    Args:
        clusters: List of POI clusters
        start_lat: Starting latitude
        start_lon: Starting longitude
        
    Returns:
        Optimized cluster order
    """
    if not clusters:
        return clusters
    
    print(f"📍 OPTIMIZING CLUSTER ORDER from ({start_lat}, {start_lon})")
    
    # Calculate center point of each cluster
    cluster_centers = []
    for cluster in clusters:
        if not cluster:
            cluster_centers.append((start_lat, start_lon))
            continue
            
        avg_lat = sum(poi.get('lat', 0) for poi in cluster) / len(cluster)
        avg_lon = sum(poi.get('lon', 0) for poi in cluster) / len(cluster)
        cluster_centers.append((avg_lat, avg_lon))
    
    # Calculate distances from start point
    distances = []
    for i, (center_lat, center_lon) in enumerate(cluster_centers):
        # Simple Euclidean distance (good enough for clustering)
        dist = ((center_lat - start_lat) ** 2 + (center_lon - start_lon) ** 2) ** 0.5
        distances.append((dist, i))
    
    # Sort by distance
    distances.sort()
    
    # Reorder clusters
    optimized_clusters = []
    for dist, cluster_idx in distances:
        optimized_clusters.append(clusters[cluster_idx])
        print(f"  Cluster {cluster_idx+1}: distance {dist:.3f}")
    
    return optimized_clusters

def ensure_poi_completeness(pois: List[Dict]) -> List[Dict]:
    """
    Ensure all POIs contain required fields before scheduling.
    
    Args:
        pois: List of POIs to validate
        
    Returns:
        Validated POIs with required fields
    """
    print(f"🔍 ENSURING POI COMPLETENESS for {len(pois)} POIs")
    
    validated_pois = []
    missing_fields = defaultdict(int)
    
    for poi in pois:
        # Check required fields
        poi_id = poi.get('poi_id') or poi.get('id')
        name = poi.get('name')
        category = poi.get('category')
        lat = poi.get('lat')
        lon = poi.get('lon')
        
        # Track missing fields
        if not poi_id:
            missing_fields['poi_id'] += 1
        if not name:
            missing_fields['name'] += 1
        if not category:
            missing_fields['category'] += 1
        if lat is None:
            missing_fields['lat'] += 1
        if lon is None:
            missing_fields['lon'] += 1
        
        # Skip POIs with critical missing fields
        if not name or lat is None or lon is None:
            print(f"⚠️ Skipping POI with missing critical fields: {name}")
            continue
        
        # Ensure required fields exist
        validated_poi = poi.copy()
        
        if not poi_id:
            # Generate synthetic ID from name
            import re
            slug = re.sub(r'[^\w\s-]', '', name.lower())
            slug = re.sub(r'[-\s]+', '-', slug)
            validated_poi['poi_id'] = f"synthetic_{slug}"
            print(f"  🔧 Generated synthetic ID for {name}: {validated_poi['poi_id']}")
        
        if not category:
            validated_poi['category'] = 'landmark'  # Default category
            print(f"  🔧 Assigned default category for {name}: landmark")
        
        # Ensure coordinates are floats
        try:
            validated_poi['lat'] = float(lat)
            validated_poi['lon'] = float(lon)
        except (ValueError, TypeError):
            print(f"⚠️ Invalid coordinates for {name}: {lat}, {lon}")
            continue
        
        # Remove any 'id' field to ensure only 'poi_id' is used
        if 'id' in validated_poi:
            del validated_poi['id']
        
        validated_pois.append(validated_poi)
    
    # Report missing fields
    if missing_fields:
        print(f"📊 Missing fields summary:")
        for field, count in missing_fields.items():
            if count > 0:
                print(f"  {field}: {count} POIs")
    
    print(f"✅ Validated {len(validated_pois)}/{len(pois)} POIs")
    
    # Final validation check
    final_validation = True
    for poi in validated_pois:
        if not poi.get('poi_id') or not poi.get('name') or not poi.get('category') or poi.get('lat') is None or poi.get('lon') is None:
            print(f"❌ POI still missing required fields: {poi.get('name', 'Unknown')}")
            final_validation = False
    
    if final_validation:
        print(f"✅ All POIs have required fields: poi_id, name, category, lat, lon")
    else:
        print(f"❌ Some POIs still missing required fields")
    
    return validated_pois

def apply_geographic_clustering(pois: List[Dict], city: str, days: int = 1) -> List[List[Dict]]:
    """
    Apply geographic clustering to POIs before scheduling.
    
    Args:
        pois: List of POIs to cluster
        city: City name (for getting city center)
        days: Number of days (affects clustering strategy)
        
    Returns:
        Clustered POIs ready for scheduling
    """
    print(f"🗺️ APPLYING GEOGRAPHIC CLUSTERING for {city}")
    
    # Ensure POI completeness first
    validated_pois = ensure_poi_completeness(pois)
    
    if not validated_pois:
        return [[] for _ in range(days)]
    
    # Determine clustering strategy
    if days == 1:
        # Single day - create 2-3 clusters for better routing
        num_clusters = min(3, len(validated_pois))
    else:
        # Multi-day - create clusters for each day
        num_clusters = days
    
    # Get city center as starting point
    city_center_lat = sum(poi['lat'] for poi in validated_pois) / len(validated_pois)
    city_center_lon = sum(poi['lon'] for poi in validated_pois) / len(validated_pois)
    
    # Cluster POIs
    clusters = cluster_pois_geographically(validated_pois, num_clusters)
    
    # Optimize cluster order
    optimized_clusters = optimize_cluster_order(clusters, city_center_lat, city_center_lon)
    
    # Ensure we have the right number of clusters for days
    if len(optimized_clusters) < days:
        # Split large clusters
        final_clusters = []
        for cluster in optimized_clusters:
            if len(cluster) > 2 and len(final_clusters) < days:
                # Split cluster in half
                mid = len(cluster) // 2
                final_clusters.append(cluster[:mid])
                final_clusters.append(cluster[mid:])
            else:
                final_clusters.append(cluster)
        
        # Pad with empty clusters if needed
        while len(final_clusters) < days:
            final_clusters.append([])
        
        optimized_clusters = final_clusters[:days]
    
    elif len(optimized_clusters) > days:
        # Merge small clusters
        final_clusters = [[] for _ in range(days)]
        
        # Distribute POIs evenly
        for i, cluster in enumerate(optimized_clusters):
            day_idx = i % days
            final_clusters[day_idx].extend(cluster)
        
        optimized_clusters = final_clusters
    
    print(f"🗺️ Final clustering: {len(optimized_clusters)} clusters for {days} days")
    
    return optimized_clusters
