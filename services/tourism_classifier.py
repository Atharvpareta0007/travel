"""
Tourism Classifier

Filters OSM structured data tags and names against
strict whitelists and blocklists. Rejects everything that is not tourism.
"""

import logging
from typing import List

logger = logging.getLogger(__name__)

# Section 1 Whitelists
STRICT_TOURISM = {"attraction", "museum", "gallery", "zoo", "theme_park", "viewpoint"}
STRICT_HISTORIC = {"monument", "castle", "fort", "palace", "archaeological_site"}
STRICT_NATURAL = {"waterfall", "peak", "beach"}
STRICT_LEISURE = {"nature_reserve", "park", "garden", "zoo", "aquarium"}
STRICT_MARKET = {"market", "bazaar"}

# Secondary / Loose Whitelists (V4.4 Soft Authority Model)
SECONDARY_TOURISM = {"information", "office", "artwork", "hotel", "guest_house", "hostel", "camp_site"}
SECONDARY_HISTORIC = {"memorial", "ruins", "tomb", "wayside_cross", "wayside_shrine"}
SECONDARY_NATURAL = {"wood", "tree", "scrub", "heath", "grassland"}
SECONDARY_LEISURE = {"playground", "stadium", "pitch", "sports_centre", "swimming_pool", "common"}

# Section 2 Spam Keywords
SPAM_KEYWORDS = {"statue", "pratima", "chowk", "tiraha", "circle", "square", "vatika", "smarak"}

# Feature 6: Low Quality Keywords
QUALITY_BLOCKLIST = {
    "table d'orientation", "minor memorial", "random plaque", 
    "technical infrastructure", "utility monument", "utility pillar",
    "electric box", "transformer station", "telecom", "pole", "information board",
    "map board", "guide post", "radio", "tower relay", "transmitter", 
    "memorial plaque", "utility building", "fm radio", "radio station", " fm ", " fm:", " fm)", "green fm"
}

def extract_primary_category(tags: dict, strict: bool = True) -> str:
    """V4.5 Category Extraction with optional strictness."""
    tourism = tags.get("tourism", "").lower()
    if tourism in STRICT_TOURISM: return tourism
    if not strict and tourism in SECONDARY_TOURISM: return tourism
    
    historic = tags.get("historic", "").lower()
    if historic in STRICT_HISTORIC: return historic
    if not strict and historic in SECONDARY_HISTORIC: return historic
    
    natural = tags.get("natural", "").lower()
    if natural in STRICT_NATURAL: return natural
    if not strict and natural in SECONDARY_NATURAL: return natural
    
    leisure = tags.get("leisure", "").lower()
    if leisure in STRICT_LEISURE: return leisure
    if not strict and leisure in SECONDARY_LEISURE: return leisure
    
    # Marketplace support
    if tags.get("amenity") == "marketplace" or tags.get("shop") == "marketplace":
        return "market"
    if tags.get("name", "").lower().endswith(("market", "bazaar")):
        return "market"
        
    # Religious fallback
    amenity = tags.get("amenity", "").lower()
    if amenity == "place_of_worship":
        return "heritage"
    
    return ""

# Section 3: Generic Name Blocklist (V4.6)
GENERIC_BLOCKLIST = {"mandir", "temple", "gurudwara", "mosque", "church", "statue"}

def is_significant(poi: dict) -> bool:
    """
    V4.6 Global Significance Function.
    Determines if a POI is a top-tier attraction or high-confidence landmark.
    """
    tags = poi.get("tags", {})
    raw_name = poi.get("raw_name") or poi.get("name", "")
    
    # Criterion 1: High Wikipedia Authority
    if poi.get("wikipedia_score", 0) > 5000:
        return True
        
    # Criterion 2: Explicit Wikidata Mapping (High OSM quality)
    if "wikidata" in tags or "wikipedia" in tags:
        return True
        
    # Criterion 3: Explicit Attraction Tag
    if tags.get("tourism") == "attraction":
        return True
        
    # Criterion 4: High category priority (Palaces, Forts, etc.)
    # We'll import CATEGORY_PRIORITY inside or assume a threshold if available
    # For now, we use a simple set of high-prio cats matches
    HIGH_PRIO_CATS = {"palace", "fort", "castle", "monument", "museum"}
    if poi.get("category") in HIGH_PRIO_CATS:
        return True
        
    # Criterion 5: Descriptive Name (Non-generic)
    if len(raw_name.split()) >= 2:
        return True
        
    return False

def is_religious_poi(tags: dict, category: str, name: str) -> bool:
    """
    V4.8 Strong Religious Identification.
    """
    if tags.get("amenity") == "place_of_worship":
        return True
    
    cat = category.lower()
    rel_terms = {"temple", "mandir", "masjid", "mosque", "church", "gurudwara", "dargah"}
    if any(term in cat for term in rel_terms):
        return True
        
    name_lower = name.lower()
    if any(term in name_lower for term in rel_terms):
        return True
        
    return False

def filter_pois_v44_soft(pois: List[dict], strict: bool = True) -> List[dict]:
    """
    V4.4 Soft Authority Filter Implementation.
    V4.6 Significance Filter & Blocklist integrated.
    V4.8 Religious flag integrated.
    """
    total_before = len(pois)
    rejected_spam = 0
    valid_pois = []
    
    for poi in pois:
        tags = poi.get("tags", {})
        name = (poi.get("name") or "").lower().strip()
        wiki_score = poi.get("wikipedia_score", 0)

        # Feature 1 & 6: Pre-filter for basic metadata
        if not name or poi.get("lat") is None or poi.get("lon") is None:
            continue
            
        # Feature 6: Minimum Metadata Rule
        # Must have either wikipedia/wikidata info or explicit tourism tag
        # (Allows established heritage/religious fallback if strong)
        has_wiki_signal = "wikipedia" in tags or "wikidata" in tags or wiki_score > 10000
        has_tourism_signal = "tourism" in tags
        if not (has_wiki_signal or has_tourism_signal):
             if not (tags.get("historic") or tags.get("amenity") == "place_of_worship"):
                 continue

        # Feature 6: Specific Quality Blocklist
        if any(kw in name for kw in QUALITY_BLOCKLIST):
            rejected_spam += 1
            continue

        # V4.6 Generic Name Blocklist
        if name in GENERIC_BLOCKLIST or len(name) < 4:
            rejected_spam += 1
            continue

        # Section 2: Hard Block Statue/Memorial Spam (Relaxed if loose)
        if any(kw in name for kw in SPAM_KEYWORDS):
            threshold = 20000 if strict else 5000
            if wiki_score <= threshold:
                rejected_spam += 1
                continue
                
        # Section 3: Remove Generic Memorial Tags (Relaxed if loose)
        if tags.get("historic") == "memorial" or tags.get("tourism") == "artwork" or tags.get("tourism") == "information":
            # Feature 6 Correction: Reject information/artwork unless wiki signal > 40
            # (Note: we use wiki_score_v8 if available, or raw wikipedia_score)
            score_to_check = poi.get("wiki_score_v8", poi.get("wikipedia_score", 0))
            threshold = 40 if poi.get("wiki_score_v8") else 50000
            if score_to_check <= threshold:
                rejected_spam += 1
                continue
                
        # Section 1: Strict/Loose Category Check
        cat = extract_primary_category(tags, strict=strict)
        if not cat:
            continue
            
        poi["category"] = cat
        poi["is_religious"] = is_religious_poi(tags, cat, (poi.get("name") or ""))
        valid_pois.append(poi)
        
    # Section 5: Debug Output removed to avoid UnicodeEncodeError on Windows
    pass
    
    return valid_pois

def is_legacy_valid_tourism_poi(tags: dict, name: str) -> bool:
    """Legacy check (V4.4 and below support)."""
    if not name: return False
    cat = extract_primary_category(tags)
    return bool(cat)
