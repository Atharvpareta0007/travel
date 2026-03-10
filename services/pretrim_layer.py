def pretrim_pois(pois, limit=200):
    """
    FIX 1 — Pre-Trim POIs (Critical)
    Add layer before scoring to reduce downstream load.
    
    Logic: Sort by generic importance/authority OR lightweight tag weight, then limit.
    """
    if not pois:
        return []
        
    def get_tag_weight(poi):
        weight = 0
        tags = poi.get("tags", {})
        
        # Priority for major tourism categories
        tourism = tags.get("tourism", "")
        if tourism == "museum": weight += 100
        elif tourism == "attraction": weight += 90
        elif tourism == "viewpoint": weight += 80
        elif tourism == "gallery": weight += 70
        
        # Priority for historic sites
        historic = tags.get("historic", "")
        if historic in ["palace", "castle", "fort"]: weight += 100
        elif historic in ["monument", "archaeological_site"]: weight += 95
        
        # Priority for major amenities
        if tags.get("amenity") == "place_of_worship": weight += 85
        
        # Bonus for Wikipedia presence if already tagged by OSM
        if tags.get("wikipedia"): weight += 50
        
        # Importance from Nominatim (primary signal if available)
        importance = poi.get("importance", 0) or 0
        
        return (importance, weight)

    # Sort by (importance, tag_weight, existing_authority)
    pois = sorted(
        pois,
        key=lambda x: (
            x.get("importance", 0) or 0,
            get_tag_weight(x)[1],
            x.get("authority_score", 0) or 0
        ),
        reverse=True
    )

    print(f"=== PRE-TRIM LAYER ===")
    print(f"Input: {len(pois)} POIs | Limit: {limit}")
    if pois:
        top_names = [p.get("name") for p in pois[:5]]
        print(f"Top nodes preserved: {top_names}")
    print(f"======================")

    return pois[:limit]
