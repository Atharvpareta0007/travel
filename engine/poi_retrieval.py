from __future__ import annotations

from typing import List, Dict, Any


# Global tourism whitelist (spec-compliant)
TOURISM_WHITELIST = {
    "monument",
    "heritage",
    "fort",
    "palace",
    "museum",
    "temple",
    "mosque",
    "church",
    "archaeological_site",
    "memorial",
    "park",
    "garden",
    "viewpoint",
    "market",
    "gallery",
    "restaurant",
}

# Permanently blocked categories (cinema, theatre, multiplex, etc.)
BLOCKED_CATEGORIES = {
    "cinema",
    "movie_theater",
    "movie_theatre",
    "movie theater",
    "movie theatre",
    "multiplex",
    "theatre",
    "theater",
}


def _norm_cat(raw: Any) -> str:
    return (str(raw or "")).strip().lower().replace("-", "_").replace(" ", "_")


def filter_pois(
    pois: List[Dict[str, Any]],
    landmark_threshold: float = 0.5,
) -> List[Dict[str, Any]]:
    """
    Apply POI retrieval rules on an already-fetched candidate list:

    - is_blocked == False (if present)
    - category in TOURISM_WHITELIST
    - wikipedia_verified == True OR landmark_score >= threshold
    - category NOT in BLOCKED_CATEGORIES
    """
    allowed: List[Dict[str, Any]] = []

    for p in pois:
        cat = _norm_cat(p.get("category", ""))
        if cat in BLOCKED_CATEGORIES:
            continue
        if cat not in TOURISM_WHITELIST:
            continue

        if bool(p.get("is_blocked", False)):
            continue

        if not (p.get("wikipedia_verified") or (p.get("landmark_score") or 0.0) >= landmark_threshold):
            continue

        allowed.append(p)

    return allowed

