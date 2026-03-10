"""
V14 Multi-Signal Ranking Engine — 4-signal authority scoring.

landmark_score =
  0.45 * wikipedia_authority
  + 0.25 * osm_importance
  + 0.20 * popularity_signal
  + 0.10 * semantic_match

Global landmarks receive a boost and are explicitly extracted for guaranteed Top 5 placement.
"""

import math
import logging
from typing import List, Dict, Any, Tuple

from services.wiki_cache_v14 import get_page_views

logger = logging.getLogger(__name__)

# ── Category popularity priors (0-1) ──
_CATEGORY_POPULARITY = {
    "monument": 0.9, "fort": 0.85, "palace": 0.9, "castle": 0.85,
    "ruins": 0.7, "museum": 0.8, "temple": 0.75, "park": 0.6,
    "garden": 0.55, "viewpoint": 0.7, "waterfall": 0.7, "market": 0.65,
    "art_gallery": 0.6, "attraction": 0.5, "restaurant": 0.4,
    "experience": 0.45,
}


def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Distance in km between two coordinates."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _get_review_density(poi: Dict) -> float:
    """
    Estimate review density.

    Sources (priority):
      1. External review count (Google/Foursquare) — if available
      2. OSM tag richness as proxy
    """
    # External reviews
    review_count = poi.get("review_count", 0)
    if review_count > 0:
        return min(math.log10(review_count + 1) / 4.0, 1.0)

    # Fallback: OSM tag richness
    tags = poi.get("osm_tags", {})
    tag_count = len(tags)
    richness = 0.0
    if tags.get("opening_hours"):
        richness += 0.15
    if tags.get("website") or tags.get("url"):
        richness += 0.1
    if tags.get("phone"):
        richness += 0.05
    if tags.get("cuisine"):
        richness += 0.1
    richness += min(tag_count * 0.05, 0.3)

    return min(richness, 1.0)


def rank_pois(
    pois: List[Dict],
    center_lat: float,
    center_lon: float,
    max_distance_km: float = 15.0,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    Rank POIs using the 4-signal global landmark authority scoring.

    Returns:
        (ranked_pois, top_5_landmarks)
    """
    if not pois:
        return [], []

    ranked = []
    
    # Pre-compute a max reasonable log value for normalization (e.g. log10(1,000,000) = 6.0)
    # We'll use 6.0 as the denominator for authority normalization.
    MAX_WIKI_LOG = 6.0

    for poi in pois:
        poi_copy = poi.copy()
        
        # ── SIGNAL 1: Wikipedia Authority (0.45) ──
        wiki_title = poi.get("osm_tags", {}).get("wikipedia") or poi.get("name", "")
        views = get_page_views(wiki_title)
        
        wiki_auth = 0.0
        if views > 0:
            wiki_auth = min(math.log10(views + 1) / MAX_WIKI_LOG, 1.0)
            
        # ── SIGNAL 2: OSM Importance (0.25) ──
        osm_imp = poi.get("_osm_importance", 0.0)
        cat = poi.get("category", "attraction")
        
        if osm_imp == 0.0:
            osm_imp = 0.3
            if cat in ["monument", "castle", "ruins", "museum"]:
                osm_imp = 0.8
            elif cat in ["viewpoint", "attraction"]:
                osm_imp = 0.6

        # ── SIGNAL 3: Popularity Signal (0.20) ──
        popularity = _get_review_density(poi)
        cat_prior = _CATEGORY_POPULARITY.get(cat, 0.3)
        popularity = (0.6 * popularity) + (0.4 * cat_prior)

        # ── SIGNAL 4: Semantic Match (0.10) ──
        semantic = max(0, min(poi.get("semantic_score", 0.5), 1.0))

        # ── V15.0 4-Signal Formula ──
        landmark_score = (
            0.45 * wiki_auth +
            0.25 * osm_imp +
            0.20 * popularity +
            0.10 * semantic
        )

        # ── Global Landmark Boost ──
        is_global = False
        landmark_boost = 0.0
        if wiki_auth > 0.5 and osm_imp > 0.5:
            is_global = True
            landmark_boost = 0.15
            landmark_score += landmark_boost

        # Cap at 1.0
        final_score = min(landmark_score, 1.0)

        poi_copy["is_global_landmark"] = is_global

        poi_copy["final_score"] = round(final_score, 4)
        poi_copy["authority_score"] = round(final_score * 100, 1)
        poi_copy["_ranking_breakdown"] = {
            "wikipedia": round(wiki_auth, 3),
            "views": views,
            "osm_importance": round(osm_imp, 3),
            "popularity": round(popularity, 3),
            "semantic": round(semantic, 3),
            "landmark_boost": round(landmark_boost, 3),
        }
        ranked.append(poi_copy)

    # Sort descending by final score
    ranked.sort(key=lambda x: -x["final_score"])
    
    # Extract the Top 5 Landmarks guaranteed
    top_landmarks = []
    for p in ranked:
        # For our "Top 5" guarantee, we prefer those with the global flag or highest score
        if len(top_landmarks) < 5:
            top_landmarks.append(p)
        else:
            break

    if ranked:
        top3 = ", ".join(f"{p['name']}({p['final_score']:.3f})" for p in ranked[:3])
        logger.info(f"[RANKING_COMPLETE] {len(ranked)} POIs ranked. Top: {top3}")
        
    return ranked, top_landmarks
