import re

SCHEDULER_PATH = "services/scheduler.py"

with open(SCHEDULER_PATH, "r", encoding="utf-8") as f:
    content = f.read()

# ────────────────────────────────────────────────────────
# 1. Update select_anchors (Top 1 per day, top 15%, safe fallback)
# ────────────────────────────────────────────────────────

anchor_func_search = re.search(r"def select_anchors\(.*?\) -> List\[Dict\]:.*?(?=def cluster_attractions)", content, re.DOTALL)
if anchor_func_search:
    new_select_anchors = '''def select_anchors(attractions: List[Dict], num_days: int) -> List[Dict]:
    """
    V6 Anchor Selection:
    - 1 per day (req_count = num_days)
    - Must be in top 15% authority
    """
    if not attractions: return []
    req_count = num_days
    
    # Sort descending
    valid = sorted(attractions, key=lambda x: -x.get("authority_score", 0))
    top15_count = max(1, int(len(valid) * 0.15))
    top15_threshold = valid[top15_count - 1].get("authority_score", 0) if len(valid) > 0 else 0
    
    eligible_pool = []
    for p in valid:
        cat = p.get("category", "")
        # Remove aggressive religious blocks and just enforce top 15% generally
        if p.get("authority_score", 0) >= top15_threshold:
            if cat not in ANCHOR_EXCLUDED_CATS:
                eligible_pool.append(p)
                
    selected = []
    
    # Spacing helper
    def try_add(candidates):
        for c in candidates:
            if len(selected) >= req_count: break
            if c in selected: continue
            
            is_spaced = True
            for s in selected:
                if _haversine(c["lat"], c["lon"], s["lat"], s["lon"]) < 2.0:
                    is_spaced = False
                    break
            if is_spaced:
                selected.append(c)
                
    try_add(eligible_pool)
    
    # Fallback if we need more anchors
    if len(selected) < req_count:
        fallback = [p for p in valid if p not in selected and p.get("category") not in ANCHOR_HARD_EXCLUDE]
        try_add(fallback)
        
    # If still missing, just take highest score
    for p in valid:
        if len(selected) >= req_count: break
        if p not in selected:
            selected.append(p)
            
    return selected[:req_count]

'''
    content = content[:anchor_func_search.start()] + new_select_anchors + content[anchor_func_search.end():]
else:
    print("Could not find select_anchors.")


# ────────────────────────────────────────────────────────
# 2. Update cluster_attractions (Safe Mode Fallback)
# ────────────────────────────────────────────────────────

cluster_func_search = re.search(r"def cluster_attractions\(.*?\) -> List\[List\[Dict\]\]:.*?(?=def _rebalance_clusters)", content, re.DOTALL)
if cluster_func_search:
    new_cluster_pois = '''def cluster_attractions(attractions: List[Dict], anchors: List[Dict], num_days: int, dynamic_min: int) -> List[List[Dict]]:
    """
    V6 Clustering Safe Mode:
    If poorly populated, fallback to chunking.
    Wrap KMeans in try-except.
    """
    if not attractions:
        return [[] for _ in range(num_days)]
        
    pois = [p for p in attractions if not _is_blocked(p)]
    if not pois:
        return [[] for _ in range(num_days)]
        
    actual_days = min(num_days, len(pois))
    
    if len(pois) < actual_days * 3:
        # Simple chunk slicing
        pois.sort(key=lambda x: -x.get("authority_score", 0))
        chunks = [[] for _ in range(num_days)]
        for i, p in enumerate(pois):
            chunks[i % num_days].append(p)
        return chunks

    try:
        anchor_ids = {a["id"] for a in anchors}
        remaining_pois = [p for p in pois if p["id"] not in anchor_ids]
        
        num_clusters = min(num_days, max(1, len(remaining_pois)))
            
        clusters = [[] for _ in range(num_days)]
        if remaining_pois:
            coords = np.array([[p["lat"], p["lon"]] for p in remaining_pois])
            kmeans = KMeans(n_clusters=num_clusters, n_init='auto', random_state=42)
            labels = kmeans.fit_predict(coords)
            for idx, poi in enumerate(remaining_pois):
                cluster_id = labels[idx] % num_days
                clusters[cluster_id].append(poi)
                
        # Assign anchors deterministically
        for i in range(len(anchors)):
            clusters[i % num_days].insert(0, anchors[i])
            
        _rebalance_clusters(clusters, anchors, dynamic_min)
        _enforce_diversity(clusters, anchors)
        return clusters
        
    except Exception as e:
        _debug(f"KMeans failed: {e}. Falling back to chunking.")
        pois.sort(key=lambda x: -x.get("authority_score", 0))
        chunks = [[] for _ in range(num_days)]
        for i, p in enumerate(pois):
            chunks[i % num_days].append(p)
        return chunks

'''
    content = content[:cluster_func_search.start()] + new_cluster_pois + content[cluster_func_search.end():]
else:
    print("Could not find cluster_attractions.")


with open(SCHEDULER_PATH, "w", encoding="utf-8") as f:
    f.write(content)
print("scheduler.py patched successfully (anchors and clustering phase)")
