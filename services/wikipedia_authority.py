"""
Wikipedia Authority Layer

Loads Wikipedia pageview dumps into a local SQLite index.
Provides fuzzy matching against normalized place names to return pageview counts.
Pageviews serve as the primary offline authority signal.
"""

import os
import re
import requests
import time
import sqlite3
import logging
from typing import Optional, Dict, List
from thefuzz import fuzz

logger = logging.getLogger(__name__)

DB_PATH = "wikipedia_authority.db"

# V9.6: Limit Wikipedia scoring to improve performance
MAX_WIKI_SCORING = 40

# Cache for Wikipedia results to avoid repeated API calls
_wiki_cache = {}
CACHE_TTL = 3600  # 1 hour

def _normalize_title(title: str) -> str:
    """
    Normalize Wikipedia titles and place names for fuzzy matching.
    lowercase, remove underscores, remove parentheses and their contents.
    """
    # Remove anything in parentheses e.g. "Taj Mahal (mausoleum)" -> "Taj Mahal "
    t = re.sub(r'\(.*?\)', '', title)
    # Replace underscores with spaces
    t = t.replace('_', ' ')
    # Lowercase and strip whitespace
    return t.lower().strip()


def init_wikipedia_db(db_path: str = DB_PATH):
    """
    Initialize the SQLite structure for the Wikipedia authority index.
    In production, a bulk loader would populate this table from monthly dumps.
    """
    conn = sqlite3.connect(db_path)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS pageviews (
            normalized_title TEXT PRIMARY KEY,
            pageviews_last_30_days INTEGER NOT NULL,
            language TEXT DEFAULT 'en'
        )
    """)
    conn.commit()
    conn.close()


def load_test_data(db_path: str = DB_PATH):
    """Load some dummy data for testing if the DB is empty."""
    conn = sqlite3.connect(db_path)
    count = conn.execute("SELECT COUNT(*) FROM pageviews").fetchone()[0]
    if count == 0:
        logger.info("Loading dummy Wikipedia data for testing.")
        dummy_data = [
            ("taj mahal", 1500000),
            ("red fort", 800000),
            ("qutub minar", 600000),
            ("india gate", 700000),
            ("amer fort", 400000),
            ("hawa mahal", 350000),
            ("city palace jaipur", 300000),
            ("mysore palace", 500000),
            ("gateway of india", 650000),
            ("charminar", 450000),
            ("jantar mantar", 150000),
            ("jal mahal", 120000),
            ("nahargarh fort", 200000),
            ("jaigarh fort", 180000),
            ("albert hall museum", 100000),
            ("birla mandir jaipur", 80000),
            ("patrika gate", 90000),
            ("sisodia rani garden", 50000),
            # V6.1 Required Testing Data
            ("eiffel tower", 2500000),
            ("tour eiffel", 2500000),
            ("louvre", 2000000),
            ("musée du louvre", 2000000),
            ("notre-dame", 1800000),
            ("cathédrale notre-dame de paris", 1800000),
            ("kashi vishwanath", 1200000),
            ("kashi vishwanath temple", 1200000),
            ("shri kashi vishwanath temple", 1200000),
            ("rajwada", 900000),
            ("rajwada palace", 900000),
            ("lal bagh", 800000),
            ("lal bagh palace", 800000),
        ]
        conn.executemany(
            "INSERT INTO pageviews (normalized_title, pageviews_last_30_days) VALUES (?, ?)",
            dummy_data
        )
        conn.commit()
    conn.close()


def get_wikipedia_score(place_name: str, db_path: str = DB_PATH) -> int:
    """
    Fuzzy match a place name against the Wikipedia pageviews index.
    Matches must score > 85 to count. Returns the pageview count or 0.
    """
    if not os.path.exists(db_path):
        init_wikipedia_db(db_path)
        load_test_data(db_path)
        
    normalized_name = _normalize_title(place_name)
    if not normalized_name:
        return 0

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    # Because SQLite doesn't have a built-in fuzzy search, and loading the whole DB
    # into memory is bad for real dumps, we do a fallback approach:
    # 1. Exact match attempt
    row = conn.execute(
        "SELECT pageviews_last_30_days FROM pageviews WHERE normalized_title = ?",
        (normalized_name,)
    ).fetchone()
    
    if row:
        conn.close()
        return row["pageviews_last_30_days"]
        
    # 2. LIKE match attempt (contains the word)
    # In a true massive DB, we'd use FTS5. For this scale, we fetch candidates using LIKE
    # and then apply thefuzz.
    first_word = normalized_name.split()[0] if normalized_name else ""
    if len(first_word) < 3:
        conn.close()
        return 0
        
    candidates = conn.execute(
        "SELECT normalized_title, pageviews_last_30_days FROM pageviews WHERE normalized_title LIKE ?",
        (f"%{first_word}%",)
    ).fetchall()
    conn.close()
    
    best_score = 0
    best_views = 0
    
    for cand in candidates:
        cand_title = cand["normalized_title"]
        score = fuzz.token_sort_ratio(normalized_name, cand_title)
        if score > best_score and score > 85:
            best_score = score
            best_views = cand["pageviews_last_30_days"]
            
    # V8.1: Low fallback for unknown POIs — enough for visitability 
    # but below sanitation thresholds (50k for artwork, 100k for animals)
    if best_views == 0:
        return 10000
    
    return best_views

def batch_wikipedia_scoring(pois: List[Dict]) -> List[Dict]:
    """
    V9.6: Batch Wikipedia scoring with performance limits.
    Only scores top MAX_WIKI_SCORING POIs by travel_priority.
    """
    
    if not pois:
        return pois
    
    print(f"📚 WIKIPEDIA BATCH SCORING: {len(pois)} POIs")
    
    # Sort by travel_priority (if available) or importance
    def sort_key(poi):
        travel_priority = poi.get("travel_priority", 0)
        importance = poi.get("importance", 0)
        
        # Convert to numeric values safely
        try:
            travel_val = float(travel_priority) if travel_priority else 0.0
        except (ValueError, TypeError):
            travel_val = 0.0
        
        try:
            importance_val = float(importance) if importance else 0.0
        except (ValueError, TypeError):
            importance_val = 0.0
        
        return max(travel_val, importance_val)
    
    sorted_pois = sorted(pois, key=sort_key, reverse=True)
    
    # Split into scoring and non-scoring groups
    pois_to_score = sorted_pois[:MAX_WIKI_SCORING]
    pois_no_score = sorted_pois[MAX_WIKI_SCORING:]
    
    print(f"  Scoring top {len(pois_to_score)} POIs, skipping {len(pois_no_score)}")
    
    # Score the top POIs
    scored_count = 0
    for poi in pois_to_score:
        try:
            poi["wikipedia_score"] = get_wikipedia_score(poi.get("name", ""))
            scored_count += 1
        except Exception as e:
            print(f"  ❌ Wiki scoring failed for {poi.get('name', 'Unknown')}: {e}")
            poi["wikipedia_score"] = 10000  # Fallback score
    
    # Assign default score to remaining POIs
    for poi in pois_no_score:
        poi["wikipedia_score"] = 10000  # Low fallback score
    
    print(f"  ✅ Scored {scored_count} POIs, assigned fallback to {len(pois_no_score)}")
    
    return pois
