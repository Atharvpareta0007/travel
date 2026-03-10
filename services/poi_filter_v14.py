"""
V14 POI Pre-Filter — Strict tag whitelist and quality filtering.

Filters raw OSM POIs before ranking. Only allows high travel-relevance tags.

Allowed tags:
  tourism   = attraction | museum | gallery | viewpoint
  historic  = monument | castle | ruins
  leisure   = park
  amenity   = restaurant | cafe | marketplace
  shop      = mall
"""

import re
import logging
import unicodedata
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

# ── STRICT tag whitelist ──
_ALLOWED_TAGS = {
    ("tourism", "attraction"),
    ("tourism", "museum"),
    ("tourism", "gallery"),
    ("tourism", "viewpoint"),
    ("tourism", "zoo"),
    ("tourism", "theme_park"),
    ("historic", "monument"),
    ("historic", "castle"),
    ("historic", "fort"),
    ("historic", "palace"),
    ("historic", "ruins"),
    ("historic", "archaeological_site"),
    ("leisure", "park"),
    ("leisure", "garden"),
    ("leisure", "nature_reserve"),
    ("amenity", "restaurant"),
    ("amenity", "cafe"),
    ("amenity", "marketplace"),
    ("amenity", "place_of_worship"),
    ("shop", "mall"),
}

# ── Blocked name substrings ──
_BLOCKED_WORDS = {
    "bank", "atm", "sbi", "icici", "hdfc", "pvt", "ltd", "hospital",
    "school", "college", "university", "factory", "warehouse", "petrol",
    "gas station", "police", "fire station", "pharmacy", "clinic",
    "dispensary", "private club", "rotary club", "lions club",
    "post office", "court", "municipal", "corporation", "secretariat",
    "assembly", "tehsil", "collectorate", "sub-registrar",
}

# ── Generic names to reject ──
_GENERIC_NAMES = {
    "unnamed", "unknown", "bus stop", "parking", "toilet", "public toilet",
}
# ── Additional Reject Rules ──
_GENERIC_STATUES = {"statue", "generic statue", "bust", "sculpture"}
_RAILWAY_EQUIPMENT = {"railway equipment", "signal", "switch", "turntable", "water crane"}
_MINOR_MEMORIALS = {"memorial bench", "plaque", "stolperstein", "minor memorial", "small temple", "roadside temple"}


def _normalize_name(name: str) -> str:
    """Normalize for comparison: strip diacritics, lowercase, collapse whitespace."""
    nfkd = unicodedata.normalize("NFKD", name)
    ascii_str = nfkd.encode("ASCII", "ignore").decode("ASCII")
    cleaned = re.sub(r"[^a-z0-9\s]", "", ascii_str.lower()).strip()
    return re.sub(r"\s+", " ", cleaned)


def _has_allowed_tag(tags: Dict) -> bool:
    """Check if any OSM tag matches the strict whitelist."""
    for key in ["tourism", "historic", "leisure", "amenity", "shop"]:
        val = tags.get(key)
        if val and (key, val) in _ALLOWED_TAGS:
            return True
    return False


def filter_valid_pois(pois: List[Dict]) -> List[Dict]:
    """
    Filter raw OSM POIs. Returns only travel-relevant, named POIs.

    Rejects:
      - Unnamed POIs
      - Name length < 4 (with exceptions for acronyms)
      - Tags not in whitelist
      - Blocked institutions (banks, hospitals, admin, etc.)
      - Generic names (unnamed, bus stops, etc.)
      - Generic statues, railway equipment, minor memorials
      - Duplicate names (keeps first occurrence)
    """
    filtered = []
    seen_names = set()
    rejected = {"no_name": 0, "short_name": 0, "bad_tag": 0, "blocked": 0, "generic": 0, "dupe": 0}

    for poi in pois:
        name = poi.get("name", "")
        tags = poi.get("osm_tags", poi.get("tags", {}))

        # No name
        if not name or not name.strip():
            rejected["no_name"] += 1
            continue

        name = name.strip()

        # Name validity checks (length < 4 check)
        # Production Rule: Reject names < 4 chars unless they are clearly significant acronyms
        if len(name) < 4:
            if not (name.isupper() and len(name) >= 3):
                rejected["short_name"] += 1
                continue

        # Blocked institution words
        name_lower = name.lower()
        if any(b in name_lower for b in _BLOCKED_WORDS):
            rejected["blocked"] += 1
            continue

        # Generic statues and minor memorials check
        if name_lower in _GENERIC_STATUES or any(g in name_lower for g in ["statue of", "bust of"]):
            rejected["generic"] += 1
            continue
        
        # Check historic tag for generic statues and minor memorials
        historic_tag = tags.get("historic")
        if historic_tag in _GENERIC_STATUES or historic_tag in _MINOR_MEMORIALS:
            rejected["generic"] += 1
            continue
        # Check memorial tag for minor memorials
        memorial_tag = tags.get("memorial")
        if memorial_tag in _MINOR_MEMORIALS:
            rejected["generic"] += 1
            continue
        # Check railway tag for railway equipment
        railway_tag = tags.get("railway")
        if railway_tag in _RAILWAY_EQUIPMENT:
            rejected["generic"] += 1
            continue

        # Generic names (after other specific checks)
        normalized = _normalize_name(name)
        if normalized in _GENERIC_NAMES or len(normalized) < 3: # len(normalized) < 3 is a final catch-all for very short normalized names
            rejected["generic"] += 1
            continue

        # Tag whitelist
        tags = poi.get("osm_tags", poi.get("tags", {}))
        if tags and not _has_allowed_tag(tags):
            rejected["bad_tag"] += 1
            continue

        # Duplicate name
        if normalized in seen_names:
            rejected["dupe"] += 1
            continue
        seen_names.add(normalized)

        # Passed all filters
        poi_copy = poi.copy()
        poi_copy["_normalized_name"] = normalized
        filtered.append(poi_copy)

    total_rejected = sum(rejected.values())
    logger.info(
        f"[POI_FILTER] {len(filtered)} passed, {total_rejected} rejected "
        f"({len(pois)} raw) — {rejected}"
    )
    return filtered
