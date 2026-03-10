"""
V14 POI Deduplicator — Fuzzy name matching to remove near-duplicates.

Uses normalized name comparison with 0.85 word-overlap threshold.
Keeps the POI with the highest authority_score.
"""

import re
import logging
import unicodedata
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

_SIMILARITY_THRESHOLD = 0.85


def _normalize(name: str) -> str:
    """Normalize name for comparison."""
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_str = nfkd.encode("ASCII", "ignore").decode("ASCII")
    cleaned = re.sub(r"[^a-z0-9\s]", "", ascii_str.lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def _word_overlap(a: str, b: str) -> float:
    """Calculate word-level Jaccard similarity between two strings."""
    words_a = set(a.split())
    words_b = set(b.split())
    if not words_a or not words_b:
        return 0.0
    intersection = len(words_a & words_b)
    union = len(words_a | words_b)
    return intersection / union if union > 0 else 0.0


def _poi_score(poi: Dict) -> float:
    """Get comparable score for deciding which duplicate to keep."""
    return (
        poi.get("authority_score", 0)
        + poi.get("final_score", 0) * 100
        + poi.get("wiki_score", 0)
        + (10 if poi.get("osm_tags", {}).get("wikipedia") else 0)
    )


def deduplicate_pois(pois: List[Dict]) -> List[Dict]:
    """
    Remove near-duplicate POIs using fuzzy name matching.

    For each pair with word overlap >= 0.85, keeps the higher-scoring POI.
    """
    if len(pois) <= 1:
        return pois

    # Build normalized names
    entries = []
    for poi in pois:
        name = poi.get("name", "")
        if not name:
            continue
        norm = poi.get("_normalized_name") or _normalize(name)
        entries.append({"poi": poi, "norm": norm})

    # Greedy dedup: iterate and merge similar
    kept: List[Dict] = []
    kept_norms: List[str] = []

    for entry in entries:
        norm = entry["norm"]
        poi = entry["poi"]
        merged = False

        for i, existing_norm in enumerate(kept_norms):
            # Exact match
            if norm == existing_norm:
                if _poi_score(poi) > _poi_score(kept[i]):
                    kept[i] = poi
                    kept_norms[i] = norm
                merged = True
                break

            # Fuzzy match
            if len(norm.split()) >= 2 and len(existing_norm.split()) >= 2:
                similarity = _word_overlap(norm, existing_norm)
                if similarity >= _SIMILARITY_THRESHOLD:
                    if _poi_score(poi) > _poi_score(kept[i]):
                        kept[i] = poi
                        kept_norms[i] = norm
                    merged = True
                    break

        if not merged:
            kept.append(poi)
            kept_norms.append(norm)

    removed = len(pois) - len(kept)
    if removed > 0:
        logger.info(f"[DEDUP] Removed {removed} duplicates ({len(pois)} -> {len(kept)})")
    return kept
