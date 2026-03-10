"""
Free Google SERP Scraper.
Provides offline discovery without API keys.
Includes strict rate limiting, 429 backoff, and title cleaning.
"""

import time
import random
import logging
import requests
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from typing import List

logger = logging.getLogger(__name__)

# Branding text to clean from titles
BRANDING_SUFFIXES = [
    " - TripAdvisor", " | TripAdvisor", " - Wikipedia", " | Wikipedia",
    " - Lonely Planet", " | Lonely Planet", " - Times of India", " | Times of India",
    " - Google Maps", " | Google Maps", " - MakeMyTrip", " | MakeMyTrip",
    " - Thrillophilia", " | Thrillophilia", " - Holidify", " | Holidify",
    " - Justdial", " | Justdial", " - Expedia", " | Expedia",
    " - Yelp", " | Yelp",
]

# Track requests for rate limiting (max 5 per minute)
_request_timestamps: List[float] = []

def _enforce_rate_limit():
    """Ensure max 5 requests per minute, with 2-5s random sleep between calls."""
    global _request_timestamps
    
    # Clean up timestamps older than 60s
    now = time.time()
    _request_timestamps = [t for t in _request_timestamps if now - t < 60]
    
    # If hitting the limit of 5 per minute, wait until the oldest one expires
    if len(_request_timestamps) >= 5:
        sleep_time = 60 - (now - _request_timestamps[0])
        if sleep_time > 0:
            logger.info(f"Rate limit reached (5/min). Sleeping for {sleep_time:.2f}s...")
            time.sleep(sleep_time)

    # Random sleep between 2-5 seconds for every request to avoid detection
    time.sleep(random.uniform(2, 5))
    _request_timestamps.append(time.time())


def _clean_title(title: str) -> str:
    """Clean h3 title strings from branding and numbering."""
    clean = title.strip()
    
    # Remove branding suffixes/prefixes via splitting
    for sep in [" - ", " | ", " — "]:
        if sep in clean:
            clean = clean.split(sep)[0]
            
    # Remove known brands if exact match fails
    for brand in BRANDING_SUFFIXES:
        if brand in clean:
            clean = clean.replace(brand, "")
            
    # Clean listicle numbers (e.g. "1. Taj Mahal" -> "Taj Mahal")
    if ". " in clean and clean.split(". ")[0].isdigit():
        clean = clean.split(". ", 1)[1]
        
    # Clean "Things to do in..." prefixes
    lower = clean.lower()
    if lower.startswith("top ") or lower.startswith("best ") or "things to do" in lower:
        return "" # Discard full guide titles
        
    return clean.strip()


def fetch_google_results(query: str, max_retries: int = 1) -> List[str]:
    """
    Fetch and parse Google search results using free scraping.
    Returns a list of cleaned place names.
    """
    _enforce_rate_limit()
    
    url = "https://www.google.com/search"
    params = {"q": query, "hl": "en"}
    
    ua = UserAgent(os=["windows", "macos"])
    headers = {
        "User-Agent": ua.random,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "DNT": "1",
        "Connection": "keep-alive"
    }

    try:
        logger.info(f"Scraping SERP: '{query}'")
        resp = requests.get(url, params=params, headers=headers, timeout=10)
        
        # Handle 429 Too Many Requests
        if resp.status_code == 429:
            logger.warning(f"Google 429 Rate Limited on query: '{query}'")
            if max_retries > 0:
                logger.info("Waiting 30 seconds before retry...")
                time.sleep(30)
                return fetch_google_results(query, max_retries=0)
            return []
            
        if resp.status_code != 200:
            logger.warning(f"Google returned status {resp.status_code} for query: '{query}'")
            return []
            
        soup = BeautifulSoup(resp.text, "html.parser")
        
        results = []
        # Extract h3 titles (standard Google organic results)
        for h3 in soup.find_all("h3"):
            title = h3.get_text(strip=True)
            if not title:
                continue
                
            clean_name = _clean_title(title)
            if clean_name and len(clean_name) < 60 and not any(c.isdigit() for c in clean_name[:3]):
                if clean_name.lower() not in [r.lower() for r in results]:
                    results.append(clean_name)
                    
        return results[:20]

    except Exception as e:
        logger.error(f"Free SERP Scraper failed: {e}")
        return []
