from __future__ import annotations

"""
Tourism Scoring Engine — Wikipedia‑first, authority‑backed.

Implements the spec formula:

if interest includes "heritage":
    final_score =
        wikipedia_pageviews_weighted(0.5)
        + semantic_similarity(0.25)
        + landmark_score(0.15)
        + popularity(0.1)

else:
    final_score =
        wikipedia_pageviews_weighted(0.35)
        + semantic_similarity(0.35)
        + landmark_score(0.2)
        + popularity(0.1)

POIs without wikipedia_verified:
    apply -0.50 penalty to the composite score.

All inputs are scalar features attached to the POI dict; this module is
pure and deterministic.
"""

import math
from typing import Dict, Any, Iterable


def wikipedia_pageviews_weighted(pageviews: int | float | None) -> float:
    """
    Log‑scaled normalization of Wikipedia pageviews into [0, 1].
    Caps at 1,000,000 annual pageviews to avoid outliers.
    """
    if pageviews is None:
        return 0.0
    try:
        raw = int(pageviews)
    except (TypeError, ValueError):
        return 0.0

    capped = max(0, min(raw, 1_000_000))
    if capped == 0:
        return 0.0

    return math.log10(1 + capped) / math.log10(1 + 1_000_000)


def semantic_similarity(poi: Dict[str, Any], intent_profile: Dict[str, Any]) -> float:
    """
    Semantic similarity feature.

    In this deterministic engine, we expect the retrieval layer to have
    already attached a scalar in poi["semantic_similarity"] ∈ [0, 1].
    If missing, we fall back to 0.0.
    """
    val = poi.get("semantic_similarity")
    try:
        f = float(val)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(f, 1.0))


def _clamp01(x: float | int | None) -> float:
    if x is None:
        return 0.0
    try:
        f = float(x)
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(f, 1.0))


def _has_heritage_focus(interest_tags: Iterable[str]) -> bool:
    for tag in interest_tags:
        if isinstance(tag, str) and tag.strip().lower() == "heritage":
            return True
    return False


def tourism_score(poi: Dict[str, Any], intent_profile: Dict[str, Any]) -> float:
    """
    Compute the composite tourism score for a POI, given an intent profile.

    intent_profile:
        {
          "interest_tags": List[str],
          "low_wiki_coverage": bool (optional)
        }
    """
    interest_tags = intent_profile.get("interest_tags") or []
    heritage_focus = _has_heritage_focus(interest_tags)

    wpv = wikipedia_pageviews_weighted(poi.get("wikipedia_pageviews"))
    sim = semantic_similarity(poi, intent_profile)
    lm = _clamp01(poi.get("landmark_score"))
    pop = _clamp01(poi.get("popularity"))

    if heritage_focus:
        base = (
            0.50 * wpv
            + 0.25 * sim
            + 0.15 * lm
            + 0.10 * pop
        )
    else:
        base = (
            0.35 * wpv
            + 0.35 * sim
            + 0.20 * lm
            + 0.10 * pop
        )

    # Penalty for non‑verified POIs.
    if not poi.get("wikipedia_verified"):
        # Spec: "If wikipedia_verified == false: subtract 50 from score."
        base -= 50.0

    # SERP Boost (Max 5% influence)
    if poi.get("serp_verified"):
        base += 0.05

    return base


def rank_pois_for_tourism(
    pois: list[Dict[str, Any]],
    intent_profile: Dict[str, Any],
) -> list[Dict[str, Any]]:
    """
    Deterministically rank POIs by tourism_score with a well‑defined tie‑break.
    """
    for p in pois:
        p["_tourism_score"] = tourism_score(p, intent_profile)

    pois.sort(
        key=lambda p: (
            -p["_tourism_score"],
            -(p.get("wikipedia_pageviews") or 0),
            -(p.get("landmark_score") or 0.0),
            -(p.get("popularity") or 0.0),
            p.get("id") or 0,
        )
    )
    return pois

