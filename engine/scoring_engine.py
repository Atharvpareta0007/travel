from __future__ import annotations

import math
from typing import Dict, Any, List, Iterable


def _normalize_pageviews(pageviews: int | float | None) -> float:
    """
    Log-based normalization of Wikipedia pageviews to [0, 1],
    capped at 1,000,000.
    """
    if pageviews is None:
        return 0.0
    try:
        pv = int(pageviews)
    except (TypeError, ValueError):
        return 0.0
    pv = max(0, min(pv, 1_000_000))
    if pv == 0:
        return 0.0
    return math.log10(1 + pv) / math.log10(1 + 1_000_000)


def _has_heritage_focus(interest: Iterable[str]) -> bool:
    for tag in interest:
        if isinstance(tag, str) and "heritage" in tag.strip().lower():
            return True
    return False


def compute_score(poi: Dict[str, Any], interest: Iterable[str], semantic_similarity: float) -> float:
    """
    Spec-compliant tourism scoring function.
    """
    heritage_focus = _has_heritage_focus(interest)

    wpv = _normalize_pageviews(poi.get("wikipedia_pageviews"))
    sim = float(semantic_similarity or 0.0)
    lm = float(poi.get("landmark_score") or 0.0)
    pop = float(poi.get("popularity") or 0.0)

    if heritage_focus:
        score = (
            wpv * 0.5
            + sim * 0.25
            + lm  * 0.15
            + pop * 0.1
        )
    else:
        score = (
            wpv * 0.35
            + sim * 0.35
            + lm  * 0.2
            + pop * 0.1
        )

    if not poi.get("wikipedia_verified"):
        score -= 50.0

    return score


def rank_pois(pois: List[Dict[str, Any]], interests: Iterable[str]) -> List[Dict[str, Any]]:
    """
    Rank POIs deterministically using compute_score, given a list of
    interests and per-POI semantic_similarity field.
    """
    for p in pois:
        sem = float(p.get("semantic_similarity") or 0.0)
        p["_score"] = compute_score(p, interests, sem)

    pois.sort(
        key=lambda p: (
            -p["_score"],
            -(p.get("wikipedia_pageviews") or 0),
            -(p.get("landmark_score") or 0.0),
            -(p.get("popularity") or 0.0),
            p.get("id") or 0,
        )
    )
    return pois

