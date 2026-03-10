"""
V14 Landmark Detector — Automatic global landmark detection using multi-signal thresholds.

No manual lists required. Works for any city globally by analyzing POI metadata:
  - Wikipedia authority (has wiki page, page views)
  - OSM importance (tag count, category weight)

If both signals exceed thresholds, the POI is marked as a global landmark
and receives a ranking boost.
"""

import math
import json
import os
import logging
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# ── Thresholds for global landmark detection ──
WIKI_THRESHOLD = 0.25      # Wikipedia authority must exceed this
OSM_IMPORTANCE_THRESHOLD = 0.35  # OSM importance must exceed this
LANDMARK_BOOST = 0.15      # Score boost for confirmed landmarks

# ── Static wiki cache for known landmarks ──
_WIKI_CACHE: Dict[str, float] = {}

_WIKI_CACHE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "wiki_scores.json"
)

try:
    with open(_WIKI_CACHE_PATH, "r", encoding="utf-8") as f:
        raw = json.load(f)
        _WIKI_CACHE = {k.lower().strip(): min(v / 100.0, 1.0) for k, v in raw.items()}
    logger.info(f"[LANDMARK_DETECTOR] Loaded {len(_WIKI_CACHE)} wiki scores")
except Exception as e:
    logger.warning(f"[LANDMARK_DETECTOR] Could not load wiki cache: {e}")

# ── Category weights for OSM importance scoring ──
_CATEGORY_WEIGHTS = {
    "monument": 0.9,
    "fort": 0.85,
    "palace": 0.9,
    "museum": 0.8,
    "castle": 0.85,
    "ruins": 0.7,
    "attraction": 0.6,
    "viewpoint": 0.65,
    "park": 0.5,
    "garden": 0.45,
    "market": 0.55,
    "art_gallery": 0.6,
    "temple": 0.7,
    "zoo": 0.65,
    "theme_park": 0.75,
    "waterfall": 0.65,
    "restaurant": 0.3,
}


def _compute_wiki_authority(poi: Dict) -> float:
    """
    Compute Wikipedia authority score (0-1).

    Signal sources (priority order):
      1. Static wiki cache (instant, covers well-known POIs)
      2. OSM wikipedia/wikidata tags (has a Wikipedia page = important)
      3. wiki_score field (from landmark seeds, if any)
      4. wikipedia_pageviews (log-scaled)
      5. Category-based fallback
    """
    name = poi.get("name", "").lower().strip()

    # 1. Static cache
    if name in _WIKI_CACHE:
        return _WIKI_CACHE[name]

    # 2. OSM wikipedia tag
    tags = poi.get("osm_tags", {})
    has_wiki_tag = bool(tags.get("wikipedia") or tags.get("wikidata"))
    if has_wiki_tag:
        return 0.5  # Has a page but unknown popularity

    # 3. Explicit wiki_score
    ws = poi.get("wiki_score", 0)
    if ws > 0:
        return min(ws / 100.0, 1.0)

    # 4. Page views
    views = poi.get("wikipedia_pageviews", 0)
    if views > 0:
        return min(math.log10(max(views, 1)) / 6.0, 1.0)

    # 5. Category fallback (low)
    cat = poi.get("category", "attraction")
    return _CATEGORY_WEIGHTS.get(cat, 0.3) * 0.3


def _compute_osm_importance(poi: Dict) -> float:
    """
    Compute OSM importance score (0-1).

    Based on:
      - Number of OSM tags (richer metadata = more important)
      - Category weight (monuments/forts score higher)
      - Presence of key metadata (opening_hours, wikipedia, etc.)
    """
    tags = poi.get("osm_tags", {})
    cat = poi.get("category", "attraction")

    # Tag count signal (log-scaled, capped)
    tag_count = len(tags)
    tag_signal = min(math.log(tag_count + 1) / 3.0, 1.0)

    # Category weight
    cat_weight = _CATEGORY_WEIGHTS.get(cat, 0.3)

    # Metadata richness bonus
    richness_bonus = 0.0
    if tags.get("wikipedia") or tags.get("wikidata"):
        richness_bonus += 0.15
    if tags.get("opening_hours"):
        richness_bonus += 0.05
    if tags.get("website") or tags.get("url"):
        richness_bonus += 0.05

    importance = 0.4 * cat_weight + 0.4 * tag_signal + 0.2 * min(richness_bonus, 0.25)
    return min(importance, 1.0)


def detect_landmarks(pois: List[Dict]) -> List[Dict]:
    """
    Automatically detect global landmarks using signal thresholds.

    Marks POIs as global landmarks if:
      wiki_authority > WIKI_THRESHOLD AND osm_importance > OSM_IMPORTANCE_THRESHOLD

    Global landmarks receive a ranking boost.

    Works globally — no manual city-specific lists required.
    """
    landmark_count = 0

    for poi in pois:
        wiki = _compute_wiki_authority(poi)
        osm_imp = _compute_osm_importance(poi)

        poi["_wiki_authority"] = round(wiki, 4)
        poi["_osm_importance"] = round(osm_imp, 4)

        # Auto-detect landmark
        if wiki > WIKI_THRESHOLD and osm_imp > OSM_IMPORTANCE_THRESHOLD:
            poi["is_global_landmark"] = True
            poi["_landmark_boost"] = LANDMARK_BOOST
            landmark_count += 1
        else:
            poi["is_global_landmark"] = False
            poi["_landmark_boost"] = 0.0

    logger.info(
        f"[LANDMARK_DETECTOR] Detected {landmark_count} global landmarks "
        f"out of {len(pois)} POIs"
    )
    return pois


def get_wiki_authority(poi: Dict) -> float:
    """Public accessor for wiki authority (used by ranking engine)."""
    return poi.get("_wiki_authority", _compute_wiki_authority(poi))


def get_osm_importance(poi: Dict) -> float:
    """Public accessor for OSM importance (used by ranking engine)."""
    return poi.get("_osm_importance", _compute_osm_importance(poi))
