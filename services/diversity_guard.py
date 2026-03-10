"""
V8 Diversity Guard — Layer 4: Per-Trip Category Caps

Prevents thematic monotony by enforcing hard caps on
repetitive POI subtypes across the entire trip.

Adaptive to archetype:
- religious_core_city relaxes ghat limits
- Other archetypes enforce stricter religious caps

Per trip:
    max 2 ghats (unless religious_core_city)
    max 1 fountain
    max 1 statue
    max 2 small temples
    max 3 same religious subtype
"""

import logging
from typing import List, Dict, Optional
from collections import Counter

logger = logging.getLogger(__name__)

# Default per-trip caps
DEFAULT_CAPS = {
    "ghat": 2,
    "fountain": 1,
    "statue": 1,
    "small_temple": 2,
    "religious_subtype_max": 3,
}

# Archetype overrides
ARCHETYPE_CAPS = {
    "religious_core_city": {
        "ghat": 4,   # Varanasi needs ghats
        "fountain": 1,
        "statue": 1,
        "small_temple": 3,
        "religious_subtype_max": 5,
    },
    "heritage_icon_city": {
        "ghat": 1,
        "fountain": 1,
        "statue": 1,
        "small_temple": 1,
        "religious_subtype_max": 2,
    },
    "cultural_hybrid_city": {
        "ghat": 1,
        "fountain": 1,
        "statue": 1,
        "small_temple": 2,
        "religious_subtype_max": 3,
    },
}

# Keywords for subtype detection
GHAT_KEYWORDS = {"ghat"}
FOUNTAIN_KEYWORDS = {"fountain", "fontaine", "fontana"}
STATUE_KEYWORDS = {"statue", "pratima", "sculpture"}
SMALL_TEMPLE_KEYWORDS = {"mandir", "shrine", "small temple"}

RELIGIOUS_SUBTYPES = {
    "hindu": {"temple", "mandir", "kovil"},
    "islamic": {"mosque", "masjid", "dargah"},
    "christian": {"church", "cathedral", "chapel", "basilica"},
    "sikh": {"gurudwara", "gurdwara"},
    "buddhist": {"monastery", "vihara", "stupa"},
    "jain": {"jain", "derasar"},
}


def _detect_subtype(poi: Dict) -> Optional[str]:
    """Detect the diversity-relevant subtype of a POI."""
    name = (poi.get("name") or "").lower()
    cat = (poi.get("category") or "").lower()
    combined = name + " " + cat
    
    if any(kw in combined for kw in GHAT_KEYWORDS):
        return "ghat"
    if any(kw in combined for kw in FOUNTAIN_KEYWORDS):
        return "fountain"
    if any(kw in combined for kw in STATUE_KEYWORDS):
        return "statue"
    if any(kw in combined for kw in SMALL_TEMPLE_KEYWORDS):
        # Only flag as small_temple if low authority
        if (poi.get("v8_final_score", 0) or poi.get("authority_score", 0) or 0) < 50:
            return "small_temple"
    return None


def _detect_religious_subtype(poi: Dict) -> Optional[str]:
    """Detect which religious tradition a POI belongs to."""
    name = (poi.get("name") or "").lower()
    cat = (poi.get("category") or "").lower()
    combined = name + " " + cat
    
    for tradition, keywords in RELIGIOUS_SUBTYPES.items():
        if any(kw in combined for kw in keywords):
            return tradition
    
    if poi.get("is_religious"):
        return "generic_religious"
    return None


def apply_diversity_guard(
    pois: List[Dict],
    archetype: str = "metropolitan_modern",
    days: int = 2,
) -> List[Dict]:
    """
    Filter POIs to enforce per-trip diversity caps.
    
    POIs should already be sorted by v8_final_score descending
    so that when we hit a cap, we drop the lowest-scored duplicates.
    """
    caps = ARCHETYPE_CAPS.get(archetype, DEFAULT_CAPS)
    
    # STEP 1: Add Minimum Threshold
    min_required = days * 4
    
    # STEP 3: Adjust Ghat Logic - per-day approximation
    if archetype == "religious_core_city":
        caps["ghat"] = days * 2  # max 2 ghats per day ≈ days × 2 globally
    
    print(f"Minimum required: {min_required}")
    
    subtype_counts = Counter()
    religious_counts = Counter()
    
    result = []
    dropped = []
    
    for poi in pois:
        subtype = _detect_subtype(poi)
        religious_sub = _detect_religious_subtype(poi)
        
        # STEP 2: Modify Pruning Loop with minimum threshold check
        # If we're below minimum required, accept everything (no pruning)
        if len(result) < min_required:
            # Accept without any cap checking
            result.append(poi)
            if subtype:
                subtype_counts[subtype] += 1
            if religious_sub:
                religious_counts[religious_sub] += 1
            continue
        
        # Only apply caps if we have enough POIs to spare (at or above minimum)
        # Check subtype cap
        if subtype and subtype in caps:
            if subtype_counts[subtype] >= caps[subtype]:
                dropped.append((poi.get("name"), subtype))
                continue
        
        # Check religious subtype cap
        if religious_sub:
            max_rel = caps.get("religious_subtype_max", 3)
            if religious_counts[religious_sub] >= max_rel:
                dropped.append((poi.get("name"), f"religious:{religious_sub}"))
                continue
        
        # Accept
        result.append(poi)
        if subtype:
            subtype_counts[subtype] += 1
        if religious_sub:
            religious_counts[religious_sub] += 1
    
    # Debug
    print(f"=== V8 DIVERSITY GUARD ===")
    print(f"Archetype: {archetype}")
    print(f"Input: {len(pois)} → Output: {len(result)}")
    print(f"Dropped: {len(dropped)}")
    for name, reason in dropped[:5]:
        print(f"  ✗ {name} ({reason})")
    if subtype_counts:
        print(f"Subtype counts: {dict(subtype_counts)}")
    if religious_counts:
        print(f"Religious subtypes: {dict(religious_counts)}")
    print(f"Final after guard: {len(result)}")
    print(f"==========================")
    
    return result
