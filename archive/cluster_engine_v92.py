"""
V9.2 Cluster Engine
Spatial clustering for regions and countries with per-cluster V9 pipeline
"""

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from typing import List, Dict, Tuple, Optional
import math

def cluster_pois_for_region(pois: List[Dict], days: int, geo_mode: str, max_clusters: int = None) -> List[List[Dict]]:
    """
    Cluster POIs for regions/countries and assign clusters to days.
    
    Args:
        pois: List of POI dictionaries
        days: Number of days for itinerary
        geo_mode: Geographic mode (region/country)
        
    Returns:
        List of POI clusters (one cluster per day)
    """
    try:
        if len(pois) < days * 3:
            print(f"⚠️ Too few POIs ({len(pois)}) for clustering, using simple split")
            return simple_day_split(pois, days)
        
        print(f"=== V9.2 CLUSTER ENGINE ===")
        print(f"POIs: {len(pois)}")
        print(f"Days: {days}")
        print(f"Mode: {geo_mode}")
        print(f"==========================")
        
        # Extract coordinates
        coords = np.array([[poi["lat"], poi["lon"]] for poi in pois])
        
        # Determine optimal number of clusters with strategy limits
        if max_clusters:
            n_clusters = min(days, max_clusters, determine_optimal_clusters(coords, days))
        else:
            n_clusters = min(days, determine_optimal_clusters(coords, days))
        
        # Perform clustering
        if n_clusters <= 1:
            return [pois]
        
        # Use KMeans for spatial clustering
        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        cluster_labels = kmeans.fit_predict(coords)
        
        # Create clusters
        clusters = [[] for _ in range(n_clusters)]
        
        for i, poi in enumerate(pois):
            cluster_idx = cluster_labels[i]
            clusters[cluster_idx].append(poi)
        
        # Sort clusters by size (largest first)
        clusters.sort(key=len, reverse=True)
        
        # Ensure we have exactly days clusters
        while len(clusters) < days:
            # Split largest cluster
            largest_idx = 0
            largest_cluster = clusters[largest_idx]
            
            if len(largest_cluster) <= 3:
                break
            
            # Split cluster geographically
            split_clusters = split_cluster_geographically(largest_cluster)
            clusters.pop(largest_idx)
            clusters.extend(split_clusters)
        
        # Limit to days clusters
        clusters = clusters[:days]
        
        # Log cluster information
        for i, cluster in enumerate(clusters):
            print(f"Cluster {i+1}: {len(cluster)} POIs")
        
        print(f"✅ Created {len(clusters)} clusters")
        return clusters
        
    except Exception as e:
        print(f"❌ Clustering failed: {e}")
        return simple_day_split(pois, days)

def determine_optimal_clusters(coords: np.ndarray, max_clusters: int) -> int:
    """Determine optimal number of clusters using silhouette analysis."""
    
    if len(coords) < 10:
        return 1
    
    # Test different cluster numbers
    cluster_range = range(2, min(max_clusters + 1, len(coords) // 3))
    
    if len(cluster_range) == 0:
        return 1
    
    best_score = -1
    best_n = 1
    
    for n_clusters in cluster_range:
        try:
            kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
            labels = kmeans.fit_predict(coords)
            
            if len(set(labels)) > 1:  # Need at least 2 clusters for silhouette
                score = silhouette_score(coords, labels)
                if score > best_score:
                    best_score = score
                    best_n = n_clusters
        except:
            continue
    
    return best_n

def split_cluster_geographically(cluster: List[Dict]) -> List[List[Dict]]:
    """Split a cluster geographically into two sub-clusters."""
    
    if len(cluster) <= 2:
        return [cluster]
    
    # Find geographic center
    center_lat = sum(poi["lat"] for poi in cluster) / len(cluster)
    center_lon = sum(poi["lon"] for poi in cluster) / len(cluster)
    
    # Split by latitude or longitude (whichever has greater spread)
    lats = [poi["lat"] for poi in cluster]
    lons = [poi["lon"] for poi in cluster]
    
    lat_spread = max(lats) - min(lats)
    lon_spread = max(lons) - min(lons)
    
    if lat_spread > lon_spread:
        # Split by latitude
        cluster.sort(key=lambda x: x["lat"])
        split_point = len(cluster) // 2
        return [cluster[:split_point], cluster[split_point:]]
    else:
        # Split by longitude
        cluster.sort(key=lambda x: x["lon"])
        split_point = len(cluster) // 2
        return [cluster[:split_point], cluster[split_point:]]

def simple_day_split(pois: List[Dict], days: int) -> List[List[Dict]]:
    """Simple day split when clustering fails or isn't needed."""
    
    # Sort by score for better distribution
    pois.sort(key=lambda x: x.get("authority_score", 0), reverse=True)
    
    # Round-robin distribution
    clusters = [[] for _ in range(days)]
    
    for i, poi in enumerate(pois):
        cluster_idx = i % days
        clusters[cluster_idx].append(poi)
    
    return clusters

def calculate_cluster_metrics(clusters: List[List[Dict]]) -> Dict:
    """Calculate metrics for cluster quality assessment."""
    
    total_pois = sum(len(cluster) for cluster in clusters)
    
    metrics = {
        "total_clusters": len(clusters),
        "total_pois": total_pois,
        "avg_pois_per_cluster": total_pois / len(clusters) if clusters else 0,
        "cluster_sizes": [len(cluster) for cluster in clusters],
        "balance_score": calculate_balance_score(clusters)
    }
    
    # Calculate geographic spread for each cluster
    cluster_spreads = []
    for cluster in clusters:
        if len(cluster) >= 2:
            spread = calculate_geographic_spread(cluster)
            cluster_spreads.append(spread)
    
    if cluster_spreads:
        metrics["avg_spread_km"] = sum(cluster_spreads) / len(cluster_spreads)
        metrics["max_spread_km"] = max(cluster_spreads)
    
    return metrics

def calculate_balance_score(clusters: List[List[Dict]]) -> float:
    """Calculate how balanced the clusters are (0-1, higher is better)."""
    
    if not clusters:
        return 0
    
    sizes = [len(cluster) for cluster in clusters]
    
    if not sizes:
        return 0
    
    # Calculate coefficient of variation (lower is better)
    mean_size = sum(sizes) / len(sizes)
    if mean_size == 0:
        return 0
    
    variance = sum((size - mean_size) ** 2 for size in sizes) / len(sizes)
    std_dev = math.sqrt(variance)
    
    # Convert to balance score (1 - coefficient of variation)
    cv = std_dev / mean_size if mean_size > 0 else 0
    balance_score = max(0, 1 - cv)
    
    return balance_score

def calculate_geographic_spread(cluster: List[Dict]) -> float:
    """Calculate geographic spread of a cluster in km."""
    
    if len(cluster) < 2:
        return 0
    
    # Calculate pairwise distances
    max_distance = 0
    
    for i in range(len(cluster)):
        for j in range(i + 1, len(cluster)):
            poi1 = cluster[i]
            poi2 = cluster[j]
            
            distance = calculate_distance_km(
                poi1["lat"], poi1["lon"],
                poi2["lat"], poi2["lon"]
            )
            
            max_distance = max(max_distance, distance)
    
    return max_distance

def calculate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in km using Haversine formula."""
    
    R = 6371  # Earth's radius in km
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_lat / 2) ** 2 +
         math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    
    return R * c

def validate_clusters(clusters: List[List[Dict]], days: int) -> bool:
    """Validate that clusters meet basic requirements."""
    
    # Check number of clusters
    if len(clusters) != days:
        return False
    
    # Check minimum POIs per cluster
    for i, cluster in enumerate(clusters):
        if len(cluster) < 2:  # Minimum 2 POIs per day
            print(f"⚠️ Cluster {i+1} has too few POIs: {len(cluster)}")
            return False
    
    # Check total POI preservation
    total_clustered = sum(len(cluster) for cluster in clusters)
    # Note: We don't check against original count here as filtering may have occurred
    
    return True

# Test function
def test_cluster_engine():
    """Test cluster engine with sample data."""
    
    # Create sample POIs spread across different areas
    sample_pois = []
    
    # Paris area
    for i in range(20):
        sample_pois.append({
            "id": f"paris_{i}",
            "name": f"Paris POI {i}",
            "lat": 48.8566 + (i % 5) * 0.01,
            "lon": 2.3522 + (i % 4) * 0.01,
            "authority_score": 80 + i
        })
    
    # Lyon area  
    for i in range(15):
        sample_pois.append({
            "id": f"lyon_{i}",
            "name": f"Lyon POI {i}",
            "lat": 45.7640 + (i % 3) * 0.01,
            "lon": 4.8357 + (i % 3) * 0.01,
            "authority_score": 70 + i
        })
    
    # Marseille area
    for i in range(10):
        sample_pois.append({
            "id": f"marseille_{i}",
            "name": f"Marseille POI {i}",
            "lat": 43.2965 + (i % 2) * 0.01,
            "lon": 5.3698 + (i % 2) * 0.01,
            "authority_score": 60 + i
        })
    
    print("🧪 Testing V9.2 Cluster Engine")
    print("=" * 50)
    
    # Test clustering for 3 days
    clusters = cluster_pois_for_region(sample_pois, 3, "region")
    
    print(f"\n📊 Results:")
    for i, cluster in enumerate(clusters):
        print(f"Day {i+1}: {len(cluster)} POIs")
        # Show sample locations
        if cluster:
            avg_lat = sum(poi["lat"] for poi in cluster) / len(cluster)
            avg_lon = sum(poi["lon"] for poi in cluster) / len(cluster)
            print(f"   Center: ({avg_lat:.3f}, {avg_lon:.3f})")
    
    # Calculate metrics
    metrics = calculate_cluster_metrics(clusters)
    print(f"\n📈 Metrics:")
    print(f"Balance Score: {metrics['balance_score']:.2f}")
    print(f"Avg POIs per cluster: {metrics['avg_pois_per_cluster']:.1f}")
    if 'avg_spread_km' in metrics:
        print(f"Avg spread: {metrics['avg_spread_km']:.1f} km")

if __name__ == "__main__":
    test_cluster_engine()
