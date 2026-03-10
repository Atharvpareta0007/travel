"""
V14 Wikipedia Fast Cache
Provides instant offline Wikipedia pageview counts for the Global Landmark Authority ranking formula.
"""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

CACHE_DIR = Path("data/wiki_cache")
CACHE_FILE = CACHE_DIR / "views.json"

_views_cache = {}
_cache_loaded = False

def _ensure_cache_loaded():
    global _views_cache, _cache_loaded
    if _cache_loaded:
        return

    try:
        if CACHE_FILE.exists():
            with open(CACHE_FILE, "r", encoding="utf-8") as f:
                _views_cache = json.load(f)
            logger.info(f"Loaded {len(_views_cache)} entries from Wikipedia cache")
        else:
            logger.warning("Wikipedia cache file does not exist.")
            _views_cache = {}
    except Exception as e:
        logger.error(f"Failed to load Wikipedia cache: {e}")
        _views_cache = {}
        
    _cache_loaded = True

def get_page_views(wiki_title: str) -> int:
    """
    Get offline page views for a Wikipedia title.
    Used for authority scoring: score = log(views + 1)
    """
    if not wiki_title:
        return 0
        
    _ensure_cache_loaded()
    
    # Clean the title lookup
    clean_title = str(wiki_title).strip().replace("_", " ").lower()
    
    # Support lookup like "en:Tokyo Skytree" or "Tokyo Skytree"
    if ":" in clean_title:
        _, clean_title = clean_title.split(":", 1)
        clean_title = clean_title.strip()
        
    return _views_cache.get(clean_title, 0)

# Optional helper to build/add to cache if needed
def populate_mock_cache():
    """Populates some global mock entries for testing the 4-signal formula."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    mock_data = {
        # Tokyo
        "tokyo skytree": 500000,
        "shibuya crossing": 450000,
        "senso-ji": 400000,
        "sensoji": 400000,
        "meiji shrine": 350000,
        "meiji jingu": 350000,
        "tokyo tower": 300000,
        "tokyo national museum": 150000,
        "ueno park": 100000,
        "akihabara": 200000,
        "shinjuku gyoen": 80000,
        
        # Paris
        "eiffel tower": 800000,
        "louvre": 600000,
        "musee du louvre": 600000,
        "notre-dame de paris": 500000,
        
        # New York
        "statue of liberty": 750000,
        "central park": 650000,
        "empire state building": 550000,
        
        # India
        "taj mahal": 900000,
        "rajwada": 50000,
        "rajwada palace": 50000,
        "lal bagh palace": 20000,
        "chappan dukan": 5000, 
    }
    
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(mock_data, f, indent=2)
    logger.info("Mock Wikipedia cache populated successfully")

if __name__ == "__main__":
    populate_mock_cache()
