# ═══════════════════════════════════════════════════════════════
# POI Scorer — Production composite scoring
# formula:
#   final_score = (semantic  * 0.40)
#               + (wiki_norm * 0.30)
#               + (fsq_pop   * 0.20)
#               + (type_boost* 0.10)
#   penalty: wikipedia_verified=False → score × 0.70
# ═══════════════════════════════════════════════════════════════

import math
from typing import List, Dict, Any, Optional

from engine.config import TRAVELER_CATEGORY_BOOSTS, normalize_category

# ── Weight constants (must sum to 1.0) ────────────────────────────
W_SEMANTIC  = 0.40
W_WIKI      = 0.30
W_FSQ       = 0.20
W_TYPE      = 0.10
UNVERIFIED_PENALTY = 0.70   # multiply if not Wikipedia-verified
MAX_PAGEVIEWS      = 5_000_000  # annual cap for normalization


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371.0
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _traveler_boost(category: str, traveler_type: str) -> float:
    boosted = TRAVELER_CATEGORY_BOOSTS.get(traveler_type, [])
    cat     = normalize_category(category)
    return 1.0 if any(b in cat or cat in b for b in boosted) else 0.0


def score_pois(
    pois: List[Dict[str, Any]],
    traveler_type: str,
    center_lat: Optional[float] = None,
    center_lon: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """
    Compute composite legitimacy score for each POI.
    POIs with is_anchor_landmark=True receive a score floor of 0.75
    to guarantee they appear in the ranked list.
    """
    if not pois:
        return []

    # Auto-center from mean of all coordinates
    if center_lat is None or center_lon is None:
        lats = [p["lat"] for p in pois if p.get("lat")]
        lons = [p["lon"] for p in pois if p.get("lon")]
        center_lat = sum(lats) / len(lats) if lats else 0.0
        center_lon = sum(lons) / len(lons) if lons else 0.0

    for p in pois:
        # 1. Semantic similarity (from vector_retrieval cosine score)
        semantic = float(p.get("semantic_similarity") or 0.5)

        # 2. Wikipedia pageviews normalized
        pv       = int(p.get("wikipedia_pageviews") or 0)
        wiki_norm = min(pv / MAX_PAGEVIEWS, 1.0)

        # 3. Foursquare popularity (0–10 scale → 0–1)
        fsq_raw  = float(p.get("fsq_popularity") or p.get("popularity") or 0)
        fsq_norm = min(fsq_raw / 10.0, 1.0)

        # 4. Traveler type boost
        cat   = p.get("category", "general")
        boost = _traveler_boost(cat, traveler_type)

        # Composite
        score = (
            W_SEMANTIC * semantic
            + W_WIKI   * wiki_norm
            + W_FSQ    * fsq_norm
            + W_TYPE   * boost
        )

        # Penalty: unverified POIs score reduced
        if not p.get("wikipedia_verified"):
            score *= UNVERIFIED_PENALTY

        # Anchor floor: always surfaces landmark
        if p.get("is_anchor_landmark"):
            score = max(score, 0.75)

        p["score"]          = round(score, 4)
        p["_category_norm"] = normalize_category(cat)

    pois.sort(key=lambda p: p["score"], reverse=True)
    return pois
