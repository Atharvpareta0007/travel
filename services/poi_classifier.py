"""
V8.1 POI Classifier — Semantic Sanitation + Absolute Tier Classification

Layer 1+2 of V8.1 pipeline:
- Semantic Sanitation: Rejects non-visit-worthy OSM objects BEFORE ranking
- Tier Classification: Classifies POIs into Tier 1 (Iconic), Tier 2 (Strong), Tier 3 (Filler)
"""

import re
import logging
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════
# V8.1 SEMANTIC SANITATION — Constants
# ══════════════════════════════════════════════════════════════

# A. Natural Object Noise
REJECTED_NATURAL_TAGS = {"tree", "shrub", "grass", "wood", "heath", "rock"}

# B. Zoo / Animal entries — species name patterns (multi-language)
ANIMAL_PATTERNS = re.compile(
    r'\b('
    # English animals
    r'lion|tiger|deer|markhor|fox|bird|owl|eagle|leopard|renard|steppes|'
    r'monkey|bear|elephant|giraffe|zebra|wolf|snake|crocodile|hippo|'
    r'rhinoceros|flamingo|parrot|penguin|peacock|panther|cheetah|'
    r'gazelle|antelope|bison|buffalo|camel|donkey|goat|sheep|rabbit|'
    r'tortoise|turtle|frog|lizard|iguana|chameleon|gorilla|orangutan|'
    r'chimpanzee|gibbon|lemur|sloth|armadillo|porcupine|hedgehog|'
    r'otter|beaver|badger|weasel|marten|ferret|mink|raccoon|skunk|'
    r'squirrel|chipmunk|hamster|gerbil|'
    r'pelican|stork|crane|heron|ibis|spoonbill|cormorant|'
    r'vulture|hawk|falcon|kite|buzzard|harrier|osprey|'
    # French animals (Paris zoo nodes)
    r'tapir|markhor|cheval|chevre|ch[eè]vres|przewalski|malais|'
    r'girafe|z[eè]bre|loup|serpent|crocodile|hippopotame|'
    r'rhinoc[eé]ros|flamant|perroquet|pingouin|paon|panth[eè]re|'
    r'gu[eé]pard|autruche|jaguar|puma|lynx|hyène|hy[eè]ne|'
    r'babouin|macaque|orang|singe|gorille|l[eé]opard|'
    r'casoar|vigogne|takin|yak|bongo|okapi|addax|oryx|gnou|'
    r'wallaby|kangourou|koala|wombat|dingo|kiwi|toucan|ara|'
    r'robinier|botanical|casque|exhibit|collection|zone|serre|'
    # Generic zoo/enclosure markers
    r'enclos|voliere|vivarium|aquarium|terrarium'
    r')s?\b', re.IGNORECASE
)

# D. Exact generic religious/memorial names to reject
EXACT_GENERIC_NAMES = {
    "temple", "mandir", "church", "masjid", "mosque",
    "statue", "memorial", "shrine", "gurudwara", "dargah"
}

# E. Boundary / Technical tags
REJECTED_MAN_MADE = {"survey_point", "tower", "mast", "pipeline", "silo", "chimney", "crane", "windmill"}
ALLOWED_HISTORIC_MAN_MADE = {"castle", "monument", "ruins", "fort", "palace", "archaeological_site"}

# Human-visitability whitelist (Rule 3)
VISITABLE_TOURISM = {"attraction", "museum", "viewpoint", "gallery", "theme_park", "zoo"}
VISITABLE_HISTORIC = {"monument", "castle", "archaeological_site", "fort", "palace", "ruins"}
VISITABLE_NATURAL = {"water", "waterfall", "beach", "peak"}
VISITABLE_LEISURE = {"park", "garden", "nature_reserve"}

# Micro-filler keywords (Rule 4)
MICRO_FILLER_KEYWORDS = {"fountain", "fontaine", "fontana", "statue", "memorial", "square", "chowk", "circle"}

# Feature 6: Low Quality Keywords (V9.3)
QUALITY_BLOCKLIST = {
    "table d'orientation", "minor memorial", "random plaque", 
    "technical infrastructure", "utility monument", "utility pillar",
    "electric box", "transformer station", "telecom", "pole", "information board",
    "map board", "guide post", "radio", "tower relay", "transmitter", 
    "memorial plaque", "utility building", "fm radio", "radio station", " fm ", " fm:", " fm)", "green fm",
    " tv ", " tv:", " tv)", "television", "metro tv", "tv studio"
}

# ── V8.1 PARENT CONSOLIDATION — Constants ──
SUB_FEATURE_KEYWORDS = {
    "serre", "zone", "section", "forêt", "desert", "tropical", 
    "gallery", "wing", "hall", "exhibit", "collection", "pavilion", "pavillon",
    "cabinet", "cour", "entrée", "entrance", "tours de", "tour de"
}
SUB_FEATURE_PREFIXES = (
    "Serre de", "Zone", "Histoire de", "Collection de", "Forêt", "Pavillon de",
    "Cabinet de", "Tours de", "Entrée de", "Galerie des"
)
PARENT_TAGS = {"is_in", "site", "part_of"}

# Entity validation blocklists
GENERIC_WORDS = {
    "temple", "mandir", "masjid", "mosque", "church", "statue", "memorial",
    "gate", "chowk", "garden", "park", "road", "colony", "nagar",
    "office", "bank", "atm", "hospital", "school", "college"
}

MICRO_OBJECT_TAGS = {"artwork", "memorial", "wayside_cross", "wayside_shrine"}

VALID_HIGH_TAGS = {
    "attraction", "museum", "gallery", "zoo", "theme_park", "viewpoint",
    "monument", "castle", "fort", "palace", "archaeological_site",
    "waterfall", "peak", "beach", "nature_reserve", "park", "garden",
    "market", "bazaar", "heritage"
}

# ── V8.2 DESTINATION WORTHINESS — Constants ──
WORTHY_NAME_REJECTS = {
    "gate", "pond", "square", "tower", "gallery", "wing", "office", "club",
    "center", "entrepôt", "warehouse", "storage", "barracks", "house"
}

WORTHY_OSM_WHITELIST = {
    "tourism": {"attraction", "museum", "theme_park", "gallery"},
    "historic": {"monument", "castle"},
    "natural": {"water"}
}

WORTHY_OSM_BLACKLIST = {
    "barrier": None,  # Any barrier tag is rejected
    "gate": None,
    "tower": None,
    "water_point": None,
    "fountain": None,
    "statue": None,
}


# ══════════════════════════════════════════════════════════════
# V8.1 SEMANTIC SANITATION — Core Function
# ══════════════════════════════════════════════════════════════

def is_semantically_valid_poi(poi: Dict) -> Tuple[bool, str]:
    """
    V8.1 Semantic Sanitation.
    
    Returns (is_valid, rejection_reason).
    Runs BEFORE tier classification.
    """
    tags = poi.get("tags", {})
    name = (poi.get("name") or "").strip()
    name_lower = name.lower()
    wiki_score = poi.get("wikipedia_score", 0) or 0

    tourism = tags.get("tourism", "").lower()
    historic = tags.get("historic", "").lower()
    natural = tags.get("natural", "").lower()
    amenity = tags.get("amenity", "").lower()
    man_made = tags.get("man_made", "").lower()
    
    # ── Feature 6: Specific Quality Blocklist (V9.3) ──
    if any(kw in name_lower for kw in QUALITY_BLOCKLIST):
        return False, "quality_blocklist"
    
    # ── Feature 6 Correction: Reject information/artwork unless wiki signal > 40 ──
    # Note: For V8.1/V9.3 we use v8_final_score or authority_score as proxy if v8_wiki_score not yet set
    # but here we use raw wikipedia_score if it exists
    if tourism in ("artwork", "information") or historic == "memorial":
        score_to_check = poi.get("wiki_score_v8", poi.get("wikipedia_score", 0))
        # Threshold: 40 for V8-style scores, or 50000 for raw pageviews
        threshold = 40 if poi.get("wiki_score_v8") else 50000
        if score_to_check <= threshold:
            return False, "low_authority_filler"

    # ── Rule A: Natural Object Noise ──
    if natural in REJECTED_NATURAL_TAGS:
        if wiki_score < 100000:
            return False, "tree/natural"
    
    # ── Rule B: Zoo / Animal Entries ──
    if tags.get("zoo") or tags.get("animal"):
        if wiki_score < 200000:
            return False, "zoo_animal"
    
    # attraction=animal = zoo exhibit enclosure (universal tag)
    if tags.get("attraction") == "animal":
        if wiki_score < 200000:
            return False, "zoo_animal"
    
    # Species/taxon/genus tags = zoo exhibit enclosure
    if tags.get("species") or tags.get("taxon") or tags.get("genus") or tags.get("species:en"):
        if wiki_score < 200000:
            return False, "zoo_animal"
    if tags.get("species:wikidata") or tags.get("species:wikipedia"):
        if wiki_score < 200000:
            return False, "zoo_animal"
    
    if tourism == "artwork" and tags.get("artwork_type", "").lower() == "animal":
        if wiki_score < 200000:
            return False, "artwork_animal"
    
    if name and ANIMAL_PATTERNS.search(name):
        if wiki_score < 200000:
            return False, "animal_name"

    # ── Rule C: Decorative Artwork ──
    if tourism == "artwork":
        has_wiki = wiki_score > 0
        if not (has_wiki and wiki_score > 50000 and len(name) > 8):
            return False, "decorative_artwork"
    
    # ── Rule D: Generic Micro Religious Objects ──
    if amenity == "place_of_worship":
        if len(name) < 6 and wiki_score == 0:
            return False, "generic_religious"
        if name_lower in EXACT_GENERIC_NAMES:
            if wiki_score < 20000:
                return False, "generic_religious"
    
    # ── Rule E: Botanical / Tree Nodes (even with names) ──
    if natural == "tree":
        if wiki_score < 100000:
            return False, "botanical_tree"
    
    # ── Rule F: Boundary / Technical Nodes ──
    if historic == "boundary":
        return False, "boundary_technical"
    
    if man_made and man_made not in ALLOWED_HISTORIC_MAN_MADE:
        if historic not in ALLOWED_HISTORIC_MAN_MADE:
            if wiki_score < 50000:
                return False, "technical_node"

    # ── Rule 3: Human-Visitability Check ──
    # Accept if POI has ANY valid assigned category (it passed upstream classifier)
    poi_category = (poi.get("category") or "").lower().strip()
    has_assigned_category = bool(poi_category) and poi_category not in {"", "unknown"}
    
    is_visitable = (
        has_assigned_category
        or tourism in VISITABLE_TOURISM
        or historic in VISITABLE_HISTORIC
        or bool(historic)  # Any historic tag is likely visitable
        or natural in VISITABLE_NATURAL
        or tags.get("leisure", "").lower() in VISITABLE_LEISURE
        or (amenity == "place_of_worship" and len(name) >= 6)
        or wiki_score > 80000
    )
    
    if not is_visitable:
        return False, "not_visitable"
    
    return True, ""


def flag_micro_filler(poi: Dict) -> None:
    """
    Rule 4: Instead of rejecting borderline POIs, flag them as micro.
    Used later by the ranking dampener.
    """
    name_lower = (poi.get("name") or "").lower()
    wiki_score = poi.get("wikipedia_score", 0) or 0
    
    if wiki_score < 20000 and any(kw in name_lower for kw in MICRO_FILLER_KEYWORDS):
        poi["is_micro"] = True
    else:
        poi["is_micro"] = False


def is_sub_feature(poi: Dict) -> Tuple[bool, str]:
    """
    V8.1: Detects if a POI is a hierarchical sub-feature (e.g. wing of a museum).
    Returns (is_sub, reason).
    """
    tags = poi.get("tags", {})
    name = (poi.get("name") or "").strip()
    name_lower = name.lower()
    wiki_score = poi.get("wikipedia_score", 0) or 0
    page_length = poi.get("wiki_page_length", 0) or 0
    tourism = tags.get("tourism")

    # 1. Explicit OSM hierarchy tags
    if any(tags.get(t) for t in PARENT_TAGS):
        if wiki_score < 100000:
            return True, "osm_hierarchy"

    # 2. Name Prefix Heuristic (Rule 3) - Aggressive
    if name.startswith(SUB_FEATURE_PREFIXES):
        if wiki_score < 100000:
            return True, "name_prefix"

    # 3. Name Keyword Heuristic (Rule 1) - Safer
    has_keyword = any(kw in name_lower for kw in SUB_FEATURE_KEYWORDS)
    if has_keyword and tourism != "attraction":
        if wiki_score < 80000 and page_length < 3000:
            return True, "name_keyword"

    return False, ""


def get_poi_category(poi: Dict) -> str:
    """Consistently identify the core category of a POI from its tags."""
    tags = poi.get("tags", {})
    if tags.get("leisure") in ("park", "garden"): return "garden"
    if tags.get("tourism") == "museum": return "museum"
    if tags.get("tourism") == "gallery": return "museum"
    if tags.get("historic") in ("castle", "palace", "fort"): return "monument"
    if tags.get("tourism") == "attraction": return "attraction"
    if tags.get("amenity") == "place_of_worship": return "monument"
    return (poi.get("category") or "").lower()


def is_destination_worthy(poi: Dict) -> Tuple[bool, str]:
    """
    V8.2 Destination Worthiness Validation.
    Reject structural objects, minor artifacts, and non-standalone destinations.
    """
    tags = poi.get("tags", {})
    name = (poi.get("name") or "").strip()
    name_lower = name.lower()
    wiki_score = poi.get("wikipedia_score", 0) or 0
    auth_score = poi.get("v8_final_score", 0) or poi.get("authority_score", 0) or 0
    
    # 1. Standalone Destination Heuristic (Rule 1)
    # Reject if matching keywords AND wiki < 120k AND auth < 175 (V8 adjusted)
    has_worthy_reject_keyword = any(kw in name_lower for kw in WORTHY_NAME_REJECTS)
    if has_worthy_reject_keyword:
        if wiki_score < 120000 and auth_score < 175:
            return False, "structural_keyword"

    # 2. Tourism Tag Reinforcement (Rule 2)
    t_tourism = tags.get("tourism")
    t_historic = tags.get("historic")
    t_natural = tags.get("natural")
    t_amenity = tags.get("amenity")
    t_leisure = tags.get("leisure")
    t_man_made = tags.get("man_made")

    # Allow whitelist
    is_whitelisted = False
    if t_tourism in ("attraction", "museum", "theme_park"):
        is_whitelisted = True
    elif t_tourism == "gallery" and wiki_score >= 100000:
        is_whitelisted = True
    elif t_historic in ("monument", "castle"):
        is_whitelisted = True
    elif t_natural == "water":
        is_whitelisted = True

    # Strict Rejections (Overrides Whitelist)
    if t_amenity in ("club", "office"): return False, "amenity_reject"
    if t_leisure == "park" and wiki_score < 50000: return False, "leisure_park_reject"
    if t_man_made == "tower" and wiki_score < 150000: return False, "man_made_tower_reject"

    # 3. Structural Object Blacklist (Rule 3)
    if not is_whitelisted:
        for tag in WORTHY_OSM_BLACKLIST:
            if tag in tags:
                # statue exception: wiki > 150k
                if tag == "statue" and wiki_score >= 150000:
                    continue
                # tower exception: iconic handled by man_made check above
                if tag == "tower" and wiki_score >= 150000:
                    continue
                return False, f"structural_tag_{tag}"

    # 5. Public Accessibility Check (Rule 5)
    if tags.get("access") == "private": return False, "private_access"
    if tags.get("building") == "industrial": return False, "industrial_building"
    if tags.get("military") == "yes": return False, "military_site"

    return True, ""


def is_physical_duplicate(poi1: Dict, poi2: Dict) -> bool:
    """
    V8.1: Check if two POIs represent the same physical landmark.
    Criteria: Close proximity + High name overlap.
    """
    from math import radians, cos, sin, asin, sqrt
    
    def haversine(lon1, lat1, lon2, lat2):
        lon1, lat1, lon2, lat2 = map(radians, [lon1, lat1, lon2, lat2])
        dlon, dlat = lon2 - lon1, lat2 - lat1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        return 12742 * asin(sqrt(a)) * 1000 # returns in meters

    # 1. Proximity check (must be within 500m)
    lat1, lon1 = poi1.get("lat"), poi1.get("lon")
    lat2, lon2 = poi2.get("lat"), poi2.get("lon")
    if lat1 and lon1 and lat2 and lon2:
        dist = haversine(lon1, lat1, lon2, lat2)
        if dist > 500:
            return False
    else:
        # No coord context? Fallback to very strict name match
        return False

    # 2. Name Significant Word Overlap
    # Ignore common stop words
    ignore = {"the", "of", "and", "de", "la", "le", "les", "du", "and", "des", "a", "st", "saint", "paris"}
    
    # Replace hyphens with spaces to catch "Notre-Dame" vs "Notre Dame"
    n1_clean = (poi1.get("name") or "").lower().replace("-", " ").replace("–", " ")
    n2_clean = (poi2.get("name") or "").lower().replace("-", " ").replace("–", " ")
    
    name1 = set(n1_clean.split()) - ignore
    name2 = set(n2_clean.split()) - ignore
    
    intersection = name1.intersection(name2)
    
    # "Notre Dame" -> intersection contains "notre", "dame" (2 words)
    if len(intersection) >= 2:
        return True
        
    # Special cases: "Louvre" (1 word but significant)
    if len(intersection) >= 1:
        sig_words = {"louvre", "eiffel", "notre-dame", "versailles", "pantheon", "rajwada", "kashi", "vishwanath"}
        if any(w in sig_words for w in intersection):
            return True
            
    return False


def consolidate_sub_features(pois: List[Dict], num_days: int = 2) -> List[Dict]:
    """
    V8.1: Collapses hierarchical POIs into their parent landmarks.
    """
    if not pois:
        return []

    # 1. Sort by authority first so we keep the best version of each physical spot
    pois.sort(key=lambda x: -(x.get("wikipedia_score", 0) or 0))

    consolidated = []
    dropped_count = 0
    
    for p in pois:
         # Check for physical duplicates or sub-features already in consolidated
         is_dup = False
         for best in consolidated:
             if is_physical_duplicate(p, best):
                 is_dup = True
                 break
             
             # Sub-feature specific logic
             is_sub, reason = is_sub_feature(p)
             if is_sub:
                 # Check if 'best' is the contextual parent
                 name = (p.get("name") or "").strip()
                 n_low = name.lower()
                 p_name_low = (best.get("name") or "").lower()
                 cat = get_poi_category(best)
                 
                 found_parent = False
                 if ("serre" in n_low or "forêt" in n_low or "deserts" in n_low) and cat == "garden":
                     found_parent = True
                 elif ("wing" in n_low or "gallery" in n_low or "hall" in n_low) and cat == "museum":
                     found_parent = True
                 elif p_name_low in n_low or n_low in p_name_low:
                     found_parent = True
                 
                 if found_parent:
                     is_dup = True
                     break
         
         if is_dup:
             dropped_count += 1
         else:
             consolidated.append(p)

    # 4. Fallback Safety
    min_required = num_days * 3
    if len(consolidated) < min_required:
        print(f"!!! CONSOLIDATION SAFETY TRIGGERED: {len(consolidated)} < {min_required}. Reverting.")
        return pois

    if dropped_count > 0:
        print(f"=== V8.1 CONSOLIDATION REPORT ===")
        print(f"POIs collapsed:     {dropped_count}")
        print(f"Final pool size:    {len(consolidated)}")
        print(f"=================================")

    return consolidated

    # 4. Fallback Safety
    min_required = num_days * 3
    if len(consolidated) < min_required:
        print(f"!!! CONSOLIDATION SAFETY TRIGGERED: {len(consolidated)} < {min_required}. Reverting.")
        return pois

    if dropped_count > 0:
        print(f"=== V8.1 CONSOLIDATION REPORT ===")
        print(f"Sub-features collapsed: {dropped_count}")
        print(f"Final pool size:        {len(consolidated)}")
        print(f"=================================")

    return consolidated


def sanitize_pois(pois: List[Dict], num_days: int = 2) -> List[Dict]:
    """
    V8.1 Semantic Sanitation Pipeline.
    
    Runs is_semantically_valid_poi on all POIs.
    If result is too small (< days * 3), relaxes filters.
    """
    raw_count = len(pois)
    
    # Rejection counters
    counters = {
        "tree/natural": 0,
        "zoo_animal": 0,
        "artwork_animal": 0,
        "animal_name": 0,
        "decorative_artwork": 0,
        "generic_religious": 0,
        "botanical_tree": 0,
        "boundary_technical": 0,
        "technical_node": 0,
        "not_visitable": 0,
    }
    
    valid = []
    rejected = []
    
    for poi in pois:
        is_valid, reason = is_semantically_valid_poi(poi)
        if is_valid:
            # Rule 1 Alternative: Aggressive sub-feature check
            is_sub, sub_reason = is_sub_feature(poi)
            if is_sub and poi.get("wikipedia_score", 0) < 50000:
                 is_valid = False
                 reason = "sub_feature_reject"

        if is_valid:
            flag_micro_filler(poi)
            valid.append(poi)
        else:
            counters[reason] = counters.get(reason, 0) + 1
            rejected.append((poi, reason))
    
    # Rule 7: Small city safety — don't overfilter
    min_required = num_days * 3
    if len(valid) < min_required:
        # Relax: re-add non-animal, non-tree rejections
        for poi, reason in rejected:
            if reason in ("tree/natural", "botanical_tree", "zoo_animal", "artwork_animal", "animal_name"):
                continue  # Never re-add animals/trees
            valid.append(poi)
            flag_micro_filler(poi)
            if len(valid) >= min_required:
                break
    
    # Debug report
    total_rejected = raw_count - len(valid)
    print(f"=== V8.1 SANITATION REPORT ===")
    print(f"Raw POIs:                {raw_count}")
    print(f"Rejected semantic noise: {total_rejected}")
    print(f"  Animals/Zoo:           {counters.get('zoo_animal', 0) + counters.get('artwork_animal', 0) + counters.get('animal_name', 0)}")
    print(f"  Trees/Botanical:       {counters.get('tree/natural', 0) + counters.get('botanical_tree', 0)}")
    print(f"  Generic Religious:     {counters.get('generic_religious', 0)}")
    print(f"  Decorative Artwork:    {counters.get('decorative_artwork', 0)}")
    print(f"  Technical/Boundary:    {counters.get('boundary_technical', 0) + counters.get('technical_node', 0)}")
    print(f"  Not Visitable:         {counters.get('not_visitable', 0)}")
    print(f"Remaining valid POIs:    {len(valid)}")
    print(f"================================")
    
    return valid


# ══════════════════════════════════════════════════════════════
# TIER CLASSIFICATION (unchanged from V8)
# ══════════════════════════════════════════════════════════════

def _is_generic_name(name: str) -> bool:
    """Check if name consists only of generic words."""
    if not name or len(name.strip()) < 4:
        return True
    words = name.lower().strip().split()
    if len(words) == 1 and words[0] in GENERIC_WORDS:
        return True
    return False


def _has_valid_osm_tag(poi: Dict) -> bool:
    """Check if POI has a meaningful OSM tourism/historic tag."""
    tags = poi.get("tags", {})
    for key in ["tourism", "historic", "natural", "leisure"]:
        val = tags.get(key, "").lower()
        if val and val in VALID_HIGH_TAGS:
            return True
    cat = (poi.get("category") or "").lower()
    if cat in VALID_HIGH_TAGS:
        return True
    return False


def _is_micro_object(poi: Dict) -> bool:
    """Check if POI is a micro-object (artwork, small statue, unnamed)."""
    tags = poi.get("tags", {})
    tourism = tags.get("tourism", "").lower()
    historic = tags.get("historic", "").lower()
    if tourism in MICRO_OBJECT_TAGS or historic in MICRO_OBJECT_TAGS:
        return True
    cat = (poi.get("category") or "").lower()
    if cat in MICRO_OBJECT_TAGS:
        return True
    name = (poi.get("name") or "").lower().strip()
    if not name or len(name) < 4:
        return True
    # V8.1: Also check micro filler flag
    if poi.get("is_micro"):
        return True
    return False


def classify_poi(poi: Dict) -> str:
    """
    Classify a single POI into Tier 1, 2, or 3.
    
    Returns: "tier_1", "tier_2", or "tier_3"
    """
    name = (poi.get("name") or "").strip()
    pageviews = poi.get("wikipedia_score", 0) or 0
    page_length = poi.get("wiki_page_length", 0) or 0
    tags = poi.get("tags", {})
    
    tourism_tag = tags.get("tourism", "").lower()
    historic_tag = tags.get("historic", "").lower()
    
    is_generic = _is_generic_name(name)
    is_micro = _is_micro_object(poi)
    has_tag = _has_valid_osm_tag(poi)
    has_high_tag = tourism_tag == "attraction" or historic_tag == "monument"
    
    # Tier 1: Iconic Landmark
    if (not is_generic
            and pageviews >= 50000
            and page_length >= 3500
            and (has_high_tag or has_tag)):
        return "tier_1"
    
    # Tier 1 fallback: Massive pageviews override page_length requirement
    if not is_generic and pageviews >= 200000 and has_tag:
        return "tier_1"
    
    # Tier 2: Strong Secondary
    if not is_micro and pageviews > 0 and page_length >= 1200 and has_tag:
        return "tier_2"
    
    # Tier 2 fallback: Good pageviews with valid tag
    if not is_micro and pageviews >= 10000 and has_tag:
        return "tier_2"
    
    # Everything else is Tier 3
    return "tier_3"


def classify_all(pois: List[Dict]) -> List[Dict]:
    """
    Classify all POIs and attach tier labels.
    Also attaches `is_micro_object` flag for dampening.
    """
    for poi in pois:
        tier = classify_poi(poi)
        poi["v8_tier"] = tier
        poi["is_micro_object"] = _is_micro_object(poi)
    
    # Debug output
    tier_counts = {"tier_1": 0, "tier_2": 0, "tier_3": 0}
    for p in pois:
        tier_counts[p["v8_tier"]] = tier_counts.get(p["v8_tier"], 0) + 1
    
    print(f"=== V8 TIER CLASSIFICATION ===")
    print(f"Tier 1 (Iconic):  {tier_counts['tier_1']}")
    print(f"Tier 2 (Strong):  {tier_counts['tier_2']}")
    print(f"Tier 3 (Filler):  {tier_counts['tier_3']}")
    print(f"Total classified: {len(pois)}")
    print(f"==============================")
    
    return pois


def validate_entity(poi: Dict, city_lat: float = None, city_lon: float = None) -> bool:
    """
    V8 Entity Validation.
    Reject if: name < 4 chars, only generic words, missing OSM id, outside 15km.
    """
    name = (poi.get("name") or "").strip()
    if len(name) < 4:
        return False
    if _is_generic_name(name):
        if (poi.get("wikipedia_score", 0) or 0) < 20000:
            return False
    if not poi.get("id"):
        return False
    return True


def enforce_tier_quotas(pois: List[Dict], num_days: int) -> List[Dict]:
    """
    Enforce trip-level tier quotas:
    - Tier 1 target = min(40%, available Tier 1)
    - Tier 3 cap = 25% max
    
    Never crashes if tiers are insufficient.
    """
    tier_1 = [p for p in pois if p.get("v8_tier") == "tier_1"]
    tier_2 = [p for p in pois if p.get("v8_tier") == "tier_2"]
    tier_3 = [p for p in pois if p.get("v8_tier") == "tier_3"]
    
    total_slots = num_days * 6
    
    tier_1_target = min(len(tier_1), int(total_slots * 0.4))
    selected_t1 = tier_1[:max(tier_1_target, len(tier_1))]
    
    tier_3_cap = max(1, int(total_slots * 0.25))
    selected_t3 = tier_3[:tier_3_cap]
    
    selected_t2 = tier_2
    
    result = selected_t1 + selected_t2 + selected_t3
    result.sort(key=lambda x: -(x.get("authority_score", 0) or 0))
    
    print(f"=== V8 TIER QUOTAS ===")
    print(f"Tier 1 selected: {len(selected_t1)}/{len(tier_1)}")
    print(f"Tier 2 selected: {len(selected_t2)}/{len(tier_2)}")
    print(f"Tier 3 capped:   {len(selected_t3)}/{len(tier_3)} (cap={tier_3_cap})")
    print(f"======================")
    
    return result
