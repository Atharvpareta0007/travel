"""
V14 Route Optimizer — KMeans geographic clustering for day-wise grouping.

Pipeline stage 5: ROUTE_OPTIMIZED

Groups POIs into num_days clusters, then sorts within each cluster
by nearest-neighbor for optimal walking route.
"""

import math
import logging
from typing import List, Dict, Any

import numpy as np
from sklearn.cluster import KMeans

logger = logging.getLogger(__name__)


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance in km between two points."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _nearest_neighbor_sort(pois: List[Dict]) -> List[Dict]:
    """Sort POIs within a cluster by nearest-neighbor traversal."""
    if len(pois) <= 2:
        return pois

    remaining = list(pois)
    # Start from the highest-scored POI
    remaining.sort(key=lambda p: -p.get("final_score", 0))
    ordered = [remaining.pop(0)]

    while remaining:
        current = ordered[-1]
        c_lat = current.get("lat", 0)
        c_lon = current.get("lon", 0)

        # Find nearest unvisited
        best_idx = 0
        best_dist = float("inf")
        for i, poi in enumerate(remaining):
            d = _haversine(c_lat, c_lon, poi.get("lat", 0), poi.get("lon", 0))
            if d < best_dist:
                best_dist = d
                best_idx = i

        ordered.append(remaining.pop(best_idx))

    return ordered


def optimize_route(
    pois: List[Dict],
    num_days: int,
    activities_per_day: int = 5,
) -> List[List[Dict[str, Any]]]:
    """
    Group POIs into day clusters using KMeans.

    Args:
        pois: Ranked list of POIs
        num_days: Number of days
        activities_per_day: Target activities per day

    Returns:
        List of lists: [[Day1 POIs], [Day2 POIs], ...]
    """
    if not pois:
        logger.warning("[ROUTE_OPTIMIZER] No POIs to cluster")
        return [[] for _ in range(num_days)]

    # Limit total POIs to what we need
    max_pois = num_days * activities_per_day
    selected = pois[:max_pois]

    if len(selected) <= num_days:
        # Too few POIs — one per day
        clusters = [[p] for p in selected]
        while len(clusters) < num_days:
            clusters.append([])
        logger.info(f"[ROUTE_OPTIMIZED] {len(selected)} POIs → {num_days} days (1 per day fallback)")
        return clusters

    # Extract coordinates for clustering
    coords = np.array([
        [p.get("lat", 0), p.get("lon", 0)]
        for p in selected
    ])

    # KMeans clustering
    n_clusters = min(num_days, len(selected))
    try:
        kmeans = KMeans(
            n_clusters=n_clusters,
            random_state=42,
            n_init=10,
            max_iter=300,
        )
        labels = kmeans.fit_predict(coords)
    except Exception as e:
        logger.warning(f"[ROUTE_OPTIMIZER] KMeans failed: {e}, using round-robin")
        clusters = [[] for _ in range(num_days)]
        for i, poi in enumerate(selected):
            clusters[i % num_days].append(poi)
        return [_nearest_neighbor_sort(c) for c in clusters]

    # Group POIs by cluster label
    clusters = [[] for _ in range(n_clusters)]
    for poi, label in zip(selected, labels):
        clusters[label].append(poi)

    # Pad to num_days if needed
    while len(clusters) < num_days:
        clusters.append([])

    # Rebalance: if any cluster is too large, move excess to smallest cluster
    for _ in range(3):  # Max 3 rebalance passes
        sizes = [len(c) for c in clusters]
        max_idx = sizes.index(max(sizes))
        min_idx = sizes.index(min(sizes))

        if sizes[max_idx] - sizes[min_idx] <= 2:
            break

        # Move lowest-scored POI from biggest cluster to smallest
        clusters[max_idx].sort(key=lambda p: -p.get("final_score", 0))
        moved = clusters[max_idx].pop()
        clusters[min_idx].append(moved)

    # Sort within each cluster by nearest-neighbor route
    clusters = [_nearest_neighbor_sort(c) for c in clusters]

    # Sort clusters by average latitude (north→south traversal)
    def cluster_center_lat(cluster):
        if not cluster:
            return 0
        return sum(p.get("lat", 0) for p in cluster) / len(cluster)

    clusters.sort(key=cluster_center_lat, reverse=True)

    sizes_str = ", ".join(str(len(c)) for c in clusters)
    logger.info(f"[ROUTE_OPTIMIZED] {len(selected)} POIs → {num_days} days ({sizes_str})")
    return clusters
