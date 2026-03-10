# ═══════════════════════════════════════════════════════════════
# Geo Clustering — Spatial grouping using haversine
# (SQLite fallback for PostGIS ST_ClusterDBSCAN)
# ═══════════════════════════════════════════════════════════════

import math
from typing import List, Dict, Any
from collections import defaultdict

from engine.config import CLUSTER_RADIUS_KM, MIN_CLUSTER_SIZE


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def cluster_pois(
    pois: List[Dict[str, Any]],
    radius_km: float = CLUSTER_RADIUS_KM,
    num_clusters: int = 3,
) -> List[List[Dict[str, Any]]]:
    """
    Cluster POIs by geographic proximity using greedy assignment.
    Returns a list of clusters (each cluster is a list of POI dicts).
    Each cluster represents one day's worth of geographically close POIs.

    Algorithm:
    1. Pick the highest-scored unassigned POI as a cluster seed
    2. Assign all unassigned POIs within radius_km to that cluster
    3. Repeat until num_clusters reached or no POIs left
    """
    if not pois:
        return []

    # Ensure POIs have lat/lon
    valid_pois = [p for p in pois if p.get("lat") is not None and p.get("lon") is not None]
    if not valid_pois:
        # No geo data — distribute evenly by score
        return _split_evenly(pois, num_clusters)

    # Sort by score descending (highest priority first)
    sorted_pois = sorted(valid_pois, key=lambda p: p.get("score", 0), reverse=True)
    assigned = set()
    clusters = []

    for _ in range(num_clusters):
        if len(assigned) >= len(sorted_pois):
            break

        # Find seed: highest-scored unassigned POI
        seed = None
        for p in sorted_pois:
            if p["id"] not in assigned:
                seed = p
                break
        if seed is None:
            break

        # Build cluster around seed
        cluster = [seed]
        assigned.add(seed["id"])

        for p in sorted_pois:
            if p["id"] in assigned:
                continue
            dist = haversine_km(seed["lat"], seed["lon"], p["lat"], p["lon"])
            if dist <= radius_km:
                cluster.append(p)
                assigned.add(p["id"])

        clusters.append(cluster)

    # Assign remaining unassigned POIs to nearest cluster
    for p in sorted_pois:
        if p["id"] in assigned:
            continue
        best_cluster = 0
        best_dist = float("inf")
        for ci, cl in enumerate(clusters):
            clat = sum(pp["lat"] for pp in cl) / len(cl)
            clon = sum(pp["lon"] for pp in cl) / len(cl)
            d = haversine_km(p["lat"], p["lon"], clat, clon)
            if d < best_dist:
                best_dist = d
                best_cluster = ci
        clusters[best_cluster].append(p)
        assigned.add(p["id"])

    return clusters


def _split_evenly(pois: List[Dict], n: int) -> List[List[Dict]]:
    """Split POIs evenly into n groups."""
    result = [[] for _ in range(n)]
    for i, p in enumerate(pois):
        result[i % n].append(p)
    return [c for c in result if c]


def sort_cluster_by_proximity(cluster: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Sort POIs within a cluster to minimize total travel distance.
    Uses nearest-neighbor heuristic (greedy TSP).
    """
    if len(cluster) <= 1:
        return cluster

    valid = [p for p in cluster if p.get("lat") and p.get("lon")]
    if not valid:
        return cluster

    # Start from highest-scored POI
    sorted_pois = sorted(valid, key=lambda p: p.get("score", 0), reverse=True)
    route = [sorted_pois[0]]
    remaining = set(range(1, len(sorted_pois)))

    while remaining:
        last = route[-1]
        nearest_idx = None
        nearest_dist = float("inf")
        for idx in remaining:
            d = haversine_km(last["lat"], last["lon"],
                             sorted_pois[idx]["lat"], sorted_pois[idx]["lon"])
            if d < nearest_dist:
                nearest_dist = d
                nearest_idx = idx
        if nearest_idx is not None:
            route.append(sorted_pois[nearest_idx])
            remaining.discard(nearest_idx)

    return route
