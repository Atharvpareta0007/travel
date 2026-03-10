# ═══════════════════════════════════════════════════════════════
# Engine Configuration — Weights, Constants, Pacing Maps
# ═══════════════════════════════════════════════════════════════

# ─── Scoring Weights ───────────────────────────────────────────
SCORE_WEIGHT_SEMANTIC = 0.5
SCORE_WEIGHT_POPULARITY = 0.2
SCORE_WEIGHT_TRAVELER_BOOST = 0.2
SCORE_WEIGHT_DISTANCE = 0.1

# ─── Traveler Type → Category Boosts ──────────────────────────
TRAVELER_CATEGORY_BOOSTS = {
    "solo": ["heritage", "cultural", "offbeat", "museum", "temple", "history"],
    "couple": ["scenic", "viewpoint", "park", "fine dining", "romantic", "sunset"],
    "family": ["park", "museum", "experience", "zoo", "entertainment", "water park"],
    "friends": ["market", "street food", "nightlife", "adventure", "social", "cafe"],
}

# ─── Pace → Blocks & Duration ─────────────────────────────────
PACE_CONFIG = {
    "relaxed":   {"blocks_per_day": 5, "avg_duration_mins": 90, "buffer_mins": 30},
    "moderate":  {"blocks_per_day": 6, "avg_duration_mins": 75, "buffer_mins": 20},
    "energetic": {"blocks_per_day": 8, "avg_duration_mins": 60, "buffer_mins": 15},
}

# ─── Time Windows ──────────────────────────────────────────────
DAY_START_HOUR = 8    # 08:00
DAY_END_HOUR = 21     # 21:00
LUNCH_HOUR = 13       # ~13:00
DINNER_HOUR = 19      # ~19:00
MEAL_DURATION_MINS = 60

# ─── Geo Clustering ───────────────────────────────────────────
CLUSTER_RADIUS_KM = 4.0    # POIs within this radius form a cluster
MIN_CLUSTER_SIZE = 2

# ─── Diversity ─────────────────────────────────────────────────
MAX_CONSECUTIVE_SAME_CATEGORY = 2

# ─── Vector ────────────────────────────────────────────────────
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384
TOP_K_RETRIEVAL = 40

# ─── Category Mapping (normalize Foursquare categories) ───────
CATEGORY_MAP = {
    "arts and entertainment": "entertainment",
    "landmark and outdoors": "scenic",
    "landmarks and outdoors": "scenic",
    "dining and drinking": "food",
    "retail": "market",
    "shopping": "market",
    "sports and recreation": "adventure",
    "travel and transportation": "transport",
    "business and professional services": "general",
    "community and government": "heritage",
    "health and medicine": "general",
    "education": "heritage",
}

def normalize_category(raw: str) -> str:
    """Normalize raw category string to a standard label."""
    if not raw:
        return "general"
    low = raw.lower().strip()
    return CATEGORY_MAP.get(low, low.split(",")[0].strip())
