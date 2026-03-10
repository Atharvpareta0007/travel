import math
import logging
from typing import List, Dict, Tuple
from services.authority_scoring_engine import CATEGORY_PRIORITY, INTEREST_BOOST

logger = logging.getLogger(__name__)

RELIGIOUS_CATS = {
    "temple", "church", "mosque", "cathedral", "shrine", "place_of_worship", "gurudwara", "synagogue"
}
MUSEUM_CATS = {"museum", "art_gallery", "gallery"}
BEACH_CATS = {"beach", "coast"}
NATURE_CATS = {"park", "garden", "nature_reserve", "national_park", "forest", "lake"}
HERITAGE_CATS = {"historic", "monument", "castle", "ruins", "fort", "archaeological_site"}
TOP_RATIO_WINDOW = 50
RELIGIOUS_BOOST_ALPHA = 0.4


def _compute_top50_category_ratios(pois: List[Dict]) -> Dict[str, float]:
    """
    V5.0:
    Ratios are always normalized by 50, based on up to top 50 authority-ranked POIs.
    """
    sorted_pois = sorted(pois, key=lambda x: -x.get("authority_score", 0))[:TOP_RATIO_WINDOW]

    religious_count = 0
    museum_count = 0
    beach_count = 0
    nature_count = 0
    heritage_count = 0

    for p in sorted_pois:
        cat = (p.get("category") or "").lower()
        if p.get("is_religious") or cat in RELIGIOUS_CATS:
            religious_count += 1
        if cat in MUSEUM_CATS:
            museum_count += 1
        if cat in BEACH_CATS:
            beach_count += 1
        if cat in NATURE_CATS:
            nature_count += 1
        if cat in HERITAGE_CATS or "historic" in str(p.get("tags", {})):
            heritage_count += 1

    denom = float(TOP_RATIO_WINDOW)
    return {
        "religious_ratio": religious_count / denom,
        "museum_ratio": museum_count / denom,
        "nature_ratio": nature_count / denom,
        "coastal_ratio": beach_count / denom,
        "heritage_ratio": heritage_count / denom,
        "sample_size": len(sorted_pois),
    }

def _haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2
         + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
         * math.sin(dlon / 2) ** 2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def segregate_and_filter_pois(pois: List[Dict], city_lat: float = None, city_lon: float = None) -> Tuple[List[Dict], List[Dict]]:
    """
    V6.2 Strict Quality Filter & Hard Type Segregation:
    Separates into attractions_pool and restaurant_pool.
    Enforces 15km geographic boundary.
    Removes specific generic noise, short names, and duplicate normalized names.
    """
    GENERIC_BLOCKLIST = {
        "atm", "bank", "sbi", "icici", "hdfc", "axis bank", "punjab national",
        "post office", "police", "hospital", "petrol", "warehouse", "factory",
        "export", "pvt ltd", "pvt. ltd", "limited", "school", "college",
        "hotel", "hôtel", "inn", "residency", "pvt", "ltd", "signature", 
        "ibis", "oyo", "taj", "cafe", "dhaba", "restaurant", "center", 
        "house", "mall", "colony", "road", "nagar",
        "ticket office", "booking office", "office"
    }
                         
    unique_names = set()
    attractions_pool = []
    restaurant_pool = []
    
    removed_geo = 0
    removed_generic = 0
    removed_hard_type = 0
    
    from utils.normalization import normalize_name
    
    for p in pois:
        # V6.2 Geographic Contamination Filter
        if city_lat is not None and city_lon is not None:
            p_lat = float(p.get("lat") or 0)
            p_lon = float(p.get("lon") or 0)
            if p_lat and p_lon:
                dist = _haversine(city_lat, city_lon, p_lat, p_lon)
                if dist > 15.0:
                    removed_geo += 1
                    continue
                    
        name = p.get("name", "")
        name_lower = name.lower()
        
        # Name length filter
        if len(name_lower) < 4:
            removed_generic += 1
            continue
            
        # Generic single-word filter
        words = name_lower.split()
        if len(words) == 1 and p.get("wikipedia_score", 0) < 50000:
            removed_generic += 1
            continue
            
        # Hard filter obvious noise and brand chains
        is_noise = False
        for blocked in GENERIC_BLOCKLIST:
            if blocked in name_lower:
                is_noise = True
                break
        
        if "tower" in name_lower and not p.get("tags", {}).get("historic"):
            is_noise = True
            
        if is_noise:
            removed_generic += 1
            continue
            
        # Strict Tag Checking & Segregation
        tags = p.get("tags", {})
        is_restaurant = False
        if tags:
            # Block rules
            blocked_tag = False
            t_tourism = tags.get("tourism")
            t_amenity = tags.get("amenity")
            
            if t_amenity in {"restaurant", "cafe", "fast_food", "food_court"}:
                is_restaurant = True
            elif t_tourism in {"hotel", "hostel", "guest_house", "apartment", "motel"}:
                blocked_tag = True
            elif tags.get("building") == "hotel":
                blocked_tag = True
            elif t_amenity in {"office", "bank"}:
                blocked_tag = True
            elif "shop" in tags or "industrial" in tags or "office" in tags or "commercial" in tags:
                blocked_tag = True
            # V8.1: Zoo enclosure / exhibit sub-nodes
            elif tags.get("zoo") in {"enclosure", "zone", "exhibit", "aviary", "petting_zoo"}:
                blocked_tag = True
            elif tags.get("species") or tags.get("taxon") or tags.get("genus"):
                blocked_tag = True
            elif tags.get("attraction") == "animal":
                blocked_tag = True
            elif tags.get("species:wikidata") or tags.get("species:wikipedia"):
                blocked_tag = True
            # V8.1: tourism=zoo only allowed if it has wikidata (main zoo building)
            elif t_tourism == "zoo" and not tags.get("wikidata"):
                blocked_tag = True
            
            if blocked_tag:
                removed_hard_type += 1
                continue
                
            if not is_restaurant:
                # Allow check (only if specified in V6.1 rules)
                allowed = False
                if t_tourism in {"attraction", "museum", "gallery", "theme_park", "viewpoint", "zoo"}: allowed = True
                elif "historic" in tags: allowed = True
                elif tags.get("natural") == "waterfall": allowed = True
                elif tags.get("leisure") in ("park", "garden"): allowed = True
                
                # Note: amenities like place_of_worship might be valid, let's explicitly include religious
                if tags.get("amenity") == "place_of_worship": allowed = True
                
                if not allowed:
                    removed_hard_type += 1
                    continue

        # Use pre-calculated normalized_name or calculate if missing
        norm_name = p.get("normalized_name")
        if not norm_name:
            norm_name = normalize_name(name)
            p["normalized_name"] = norm_name

        if norm_name in unique_names:
            continue
            
        unique_names.add(norm_name)
        
        if is_restaurant:
            p["category"] = "food"
            p["type"] = "restaurant"
            restaurant_pool.append(p)
        else:
            attractions_pool.append(p)
            
    print("\n=== V6.2 CLEAN POI POOL DEBUG ===")
    print(f"Removed due to hard type mismatch: {removed_hard_type}")
    print(f"Removed due to geo mismatch: {removed_geo}")
    print(f"Removed due to generic name filter: {removed_generic}")
    print(f"Final attractions pool count: {len(attractions_pool)}")
    print(f"Restaurant pool count: {len(restaurant_pool)}")
    print("=================================\n")
        
    return attractions_pool, restaurant_pool


def apply_tourism_bias(pois: List[Dict]) -> List[Dict]:
    """
    Legacy bias function. Bypassed in V6 to avoid over-stacking scoring.
    """
    return pois

def detect_city_archetype(pois: List[Dict]) -> str:
    """
    V4.9 City Archetype Detection.
    Determines city identity based on the top 50 POIs (by authority_score).
    """
    if not pois: return "balanced_city"
    
    ratios = _compute_top50_category_ratios(pois)
    rel_ratio = ratios["religious_ratio"]
    mus_ratio = ratios["museum_ratio"]
    bea_ratio = ratios["coastal_ratio"]
    nat_ratio = ratios["nature_ratio"]
    her_ratio = ratios["heritage_ratio"]
    sample_size = ratios["sample_size"]
    
    if rel_ratio > 0.35:
        archetype = "religious_core_city"
    elif mus_ratio > 0.35:
        archetype = "museum_city"
    elif bea_ratio > 0.35:
        archetype = "coastal_city"
    else:
        archetype = "balanced_city"
        
    print("\n--- V5.0 CITY ARCHETYPE DETECTION ---")
    print(f"Top 50 POIs analyzed:")
    print(f" - Religious: {rel_ratio:.2%} (sampled={sample_size}/50)")
    print(f" - Museum: {mus_ratio:.2%} (sampled={sample_size}/50)")
    print(f" - Beach: {bea_ratio:.2%} (sampled={sample_size}/50)")
    print(f" - Nature: {nat_ratio:.2%} (sampled={sample_size}/50)")
    print(f" - Heritage: {her_ratio:.2%} (sampled={sample_size}/50)")
    print(f"Detected Archetype: {archetype}")
    print("-------------------------------------\n")
    
    return archetype


def apply_global_landmarks(pois: List[Dict]) -> List[Dict]:
    """
    V6.1 Global Landmark Priority Tier:
    Boosts authority score of major landmarks based on Wikipedia pageviews.
    These are flagged as `is_global_landmark` to guarantee anchor selection.
    """
    input_count = len(pois)
    global_count = 0
    
    print(f"=== GLOBAL LANDMARK LAYER ===")
    print(f"Input count: {input_count}")
    
    for p in pois:
        views = p.get("wikipedia_score", 0)
        p["is_global_landmark"] = False
        
        if views > 1_000_000:
            new_score = p.get("authority_score", 0) + 120
            p["authority_score"] = new_score
            p["v8_final_score"] = new_score
            p["is_global_landmark"] = True
            global_count += 1
        elif views > 500_000:
            new_score = p.get("authority_score", 0) + 60
            p["authority_score"] = new_score
            p["v8_final_score"] = new_score
            
    if global_count > 0:
        print(f"Promoted count: {global_count}")
        
    # Re-sort descending by authority score just in case order changed
    pois.sort(key=lambda x: -x.get("authority_score", 0))
    
    print(f"Output count: {len(pois)}")
    print(f"==========================")
    
    return pois


def apply_city_archetype(pois: List[Dict]) -> List[Dict]:
    """
    V6.5 Dynamic Archetype Soft Boosting:
    - Attach religious_ratio and heritage_ratio to all POIs for V6.5 Anchor Logic.
    - Apply a soft +10 boost to religious POIs if city_archetype == "religious_core_city".
    """
    archetype = detect_city_archetype(pois)
    ratios = _compute_top50_category_ratios(pois)

    for p in pois:
        p["city_archetype"] = archetype
        p["religious_ratio"] = ratios["religious_ratio"]
        p["heritage_ratio"] = ratios["heritage_ratio"]
        
        cat = (p.get("category") or "").lower()
        is_religious = p.get("is_religious") or cat in RELIGIOUS_CATS
        if archetype == "religious_core_city" and is_religious:
            p["authority_score"] = round(p.get("authority_score", 0) + 10, 1)

    # Re-sort descending after adjustments
    pois.sort(key=lambda x: -x.get("authority_score", 0))
    return pois


def compute_density_score(pois: List[Dict]) -> List[Dict]:
    """
    Bypassed in V6
    """
    return pois


def balance_pool(pois: List[Dict]) -> List[Dict]:
    """
    Bypassed in V6
    """
    return pois


def apply_v44_identity_logic(pois: List[Dict], interests: List[str]) -> List[Dict]:
    """
    Bypassed in V6. 
    Interest balancing (max 40%) now happens in the day builder, not filtering.
    """
    return pois


def debug_tiers(original_total: int, original_pois: List[Dict], final_pois: List[Dict]):
    """Purged to avoid Unicode errors."""
    pass
