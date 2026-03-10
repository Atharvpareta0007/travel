# ═══════════════════════════════════════════════════════════════
# MediaWiki Enrichment Worker
# Run as background job — NEVER on the request path.
# Usage: python -m workers.wiki_enrichment --city Jaipur
#        python -m workers.wiki_enrichment --all --limit 200
# ═══════════════════════════════════════════════════════════════

import asyncio
import argparse
import aiohttp
import sqlite3
import logging
import time
from datetime import datetime, timedelta
from typing import Optional, List
import random
from utils.rate_limiter import GlobalWikipediaLimiter

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

WIKI_SEARCH_URL   = "https://en.wikipedia.org/w/api.php"
WIKI_SUMMARY_URL  = "https://en.wikipedia.org/api/rest_v1/page/summary/{title}"
WIKI_PAGEVIEW_URL = (
    "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
    "/en.wikipedia/all-access/user/{title}/monthly/{start}/{end}"
)
DB_PATH          = "hospitality_dataset.db"
REQUEST_DELAY    = 0.4    # Avoid Wikipedia 429
MIN_POPULARITY   = 0.2    # fsq_popularity threshold
ENRICH_LIMIT_PER_CITY = 200
MAX_PAGEVIEWS    = 5_000_000  # annual cap for normalization

TOURISM_WHITELIST = {
    "monument", "heritage", "fort", "palace", "museum", "temple", "mosque", "church",
    "archaeological_site", "archaeological site", "memorial", "garden", "park", "viewpoint",
    "market", "gallery", "historic site", "historical site", "ruins", "national monument",
    "world heritage site", "unesco", "water body", "lake", "river", "attraction", "scenic",
    "religious site",
}

def _norm_cat(raw: str) -> str:
    return (raw or "general").strip().lower().replace("-", "_").replace(" ", "_")


# ── Schema migration ──────────────────────────────────────────────
def ensure_columns(db_path: str = DB_PATH):
    """Add enrichment columns if they don't exist yet."""
    conn = sqlite3.connect(db_path)
    cur  = conn.cursor()

    columns = {
        "wikipedia_title":     "TEXT",
        "wikipedia_verified":  "INTEGER DEFAULT 0",
        "wikipedia_summary":   "TEXT",
        "wikipedia_pageviews": "INTEGER DEFAULT 0",
        "landmark_score":      "REAL DEFAULT 0",
        "is_anchor_landmark":  "INTEGER DEFAULT 0",
        "wikipedia_enriched_at": "TEXT",
        "visit_duration_mins": "INTEGER DEFAULT 75",
    }

    cur.execute("PRAGMA table_info(pois)")
    existing = {row[1] for row in cur.fetchall()}

    for col, typedef in columns.items():
        if col not in existing:
            cur.execute(f"ALTER TABLE pois ADD COLUMN {col} {typedef}")
            logger.info(f"Added column pois.{col}")

    conn.commit()
    conn.close()


# ── Wikipedia API calls ────────────────────────────────────────────
WIKI_USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36",
    "TravelBotEnricher/3.0 (contact: engineering@antigravity.travel) aiohttp/3.9.1",
    "AntigravityBot/1.1 (+https://antigravity.travel/bot)"
]

def get_wiki_headers():
    return {
        "User-Agent": random.choice(WIKI_USER_AGENTS),
        "Accept-Encoding": "gzip"
    }


async def search_wikipedia(session: aiohttp.ClientSession,
                           name: str, city: str) -> Optional[str]:
    """Search Wikipedia with retries for 429 and a multi-query fallback strategy."""
    from rapidfuzz import fuzz
    
    queries = [f"{name} {city}", name]
    
    for query in queries:
        params = {
            "action": "query",
            "list":   "search",
            "srsearch": query,
            "format": "json",
            "srlimit": 5,
            "srprop": "title",
        }
        
        for retry in range(4):
            # Global Coordination
            await GlobalWikipediaLimiter.get_instance().wait()
            
            try:
                headers = get_wiki_headers()
                async with session.get(WIKI_SEARCH_URL, params=params, headers=headers) as r:
                    if r.status == 429:
                        wait = 2 ** retry + random.random()
                        logger.warning(f"429 Rate Limit for {query!r}. Waiting {wait:.1f}s...")
                        await asyncio.sleep(wait)
                        continue
                    if r.status != 200:
                        logger.warning(f"Wiki API error {r.status} for {query!r}")
                        return None
                    data = await r.json()
                break # Success
            except Exception as e:
                logger.error(f"Request failed for {query!r} (retry {retry}): {e}")
                await asyncio.sleep(1)
                if retry == 3: return None
        else:
            continue
            
        results = data.get("query", {}).get("search", [])
        if not results:
            continue
            
        # Check top 3 results
        for res in results[:3]:
            top_title = res["title"]
            # 1. Fuzzy match score
            score = fuzz.WRatio(name.lower(), top_title.lower())
            if score >= 85:
                return top_title
            
            # 2. Token match fallback
            name_tokens = {tok for tok in name.lower().split() if len(tok) >= 3}
            title_tokens = {tok for tok in top_title.lower().split()}
            if name_tokens and name_tokens.issubset(title_tokens):
                return top_title
                
    return None


async def fetch_summary(session: aiohttp.ClientSession, title: str) -> str:
    """Fetch plain-text extract from Wikipedia REST summary API."""
    url = WIKI_SUMMARY_URL.format(title=title.replace(" ", "_"))
    await GlobalWikipediaLimiter.get_instance().wait()
    try:
        headers = get_wiki_headers()
        async with session.get(url, headers=headers) as r:
            if r.status != 200:
                return ""
            data = await r.json()
        return (data.get("extract") or "")[:600]
    except Exception:
        return ""


async def fetch_pageviews(session: aiohttp.ClientSession, title: str) -> int:
    """Sum monthly pageviews for the last 12 months."""
    end   = datetime.utcnow()
    start = end - timedelta(days=365)
    url   = WIKI_PAGEVIEW_URL.format(
        title=title.replace(" ", "_"),
        start=start.strftime("%Y%m01"),
        end=end.strftime("%Y%m01"),
    )
    await GlobalWikipediaLimiter.get_instance().wait()
    try:
        headers = get_wiki_headers()
        async with session.get(url, headers=headers) as r:
            if r.status != 200:
                return 0
            data = await r.json()
        return sum(item.get("views", 0) for item in data.get("items", []))
    except Exception:
        return 0


def landmark_score(pageviews: int) -> float:
    """Normalize annual pageviews to (0, 1]."""
    return min(pageviews / MAX_PAGEVIEWS, 1.0)


# ── Enrichment logic ───────────────────────────────────────────────
async def enrich_city(session: aiohttp.ClientSession,
                      db_path: str, city_name: str, limit: int):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur  = conn.cursor()

    # Fetch city center for hybrid enrichment
    cur.execute("SELECT lat, lon FROM cities WHERE name = ? COLLATE NOCASE", (city_name,))
    city_res = cur.fetchone()
    
    query = """
        SELECT rowid AS id, name
        FROM pois
        WHERE (city_name = ? COLLATE NOCASE
    """
    params = [city_name]
    
    if city_res and city_res["lat"] and city_res["lon"]:
        clat, clon = float(city_res["lat"]), float(city_res["lon"])
        query += " OR (lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?)"
        params.extend([clat - 0.18, clat + 0.18, clon - 0.18, clon + 0.18])
    
    query += """)
          AND (wikipedia_enriched_at IS NULL OR wikipedia_verified = 0)
        ORDER BY rowid ASC
        LIMIT ?
    """
    params.append(limit)
    
    cur.execute(query, tuple(params))
    pois = cur.fetchall()
    logger.info(f"{city_name}: enriching {len(pois)} POIs")

    for poi in pois:
        poi_id   = poi["id"]
        poi_name = poi["name"]

        title = await search_wikipedia(session, poi_name, city_name)
        if not title:
            conn.execute("""
                UPDATE pois SET wikipedia_verified=0, wikipedia_enriched_at=?
                WHERE rowid=?
            """, (datetime.utcnow().isoformat(), poi_id))
            conn.commit()
            await asyncio.sleep(REQUEST_DELAY)
            continue

        await asyncio.sleep(REQUEST_DELAY / 2) # Spread the load
        summary   = await fetch_summary(session, title)
        await asyncio.sleep(REQUEST_DELAY / 2)
        pageviews = await fetch_pageviews(session, title)
        score     = landmark_score(pageviews)

        conn.execute("""
            UPDATE pois SET
                wikipedia_title     = ?,
                wikipedia_verified  = 1,
                wikipedia_summary   = ?,
                wikipedia_pageviews = ?,
                landmark_score      = ?,
                wikipedia_enriched_at = ?
            WHERE rowid = ?
        """, (title, summary, pageviews, score, datetime.utcnow().isoformat(), poi_id))
        conn.commit()
        logger.info(f"  ✓ {poi_name!r} → {title!r} | {pageviews:,} views | score={score:.3f}")
        await asyncio.sleep(REQUEST_DELAY)

    conn.close()


async def detect_anchors(db_path: str, city_name: str, top_n: int = 5):
    """
    Mark top_n verified POIs as anchor landmarks after enrichment.
    Runs after enrich_city completes.
    """
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur  = conn.cursor()
    
    # Try to get city center for geo-fallback
    cur.execute("SELECT lat, lon FROM cities WHERE name = ? COLLATE NOCASE", (city_name,))
    city_res = cur.fetchone()
    
    # Reset all anchors for this city/area
    reset_query = "UPDATE pois SET is_anchor_landmark = 0 WHERE (city_name = ? COLLATE NOCASE"
    reset_params = [city_name]
    
    if city_res and city_res["lat"] and city_res["lon"]:
        clat, clon = float(city_res["lat"]), float(city_res["lon"])
        reset_query += " OR (lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?)"
        reset_params.extend([clat - 0.18, clat + 0.18, clon - 0.18, clon + 0.18])
    reset_query += ")"
    conn.execute(reset_query, tuple(reset_params))

    # Mark top N by landmark_score as anchors (using the same hybrid logic + whitelist)
    # Note: We filter by category in Python/SQL here to match the spec
    anchor_query = """
        UPDATE pois SET is_anchor_landmark = 1
        WHERE rowid IN (
            SELECT rowid FROM pois
            WHERE (city_name = ? COLLATE NOCASE
    """
    anchor_params = [city_name]
    if city_res and city_res["lat"] and city_res["lon"]:
        anchor_query += " OR (lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?)"
        anchor_params.extend([clat - 0.18, clat + 0.18, clon - 0.18, clon + 0.18])
    
    anchor_query += """)
              AND wikipedia_verified = 1
              AND (
                  category IN ('monument', 'heritage', 'fort', 'palace', 'museum', 'temple', 
                               'mosque', 'church', 'archaeological_site', 'memorial', 'garden', 
                               'park', 'viewpoint', 'market', 'gallery')
              )
            ORDER BY landmark_score DESC
            LIMIT ?
        )
    """
    anchor_params.append(top_n)
    
    conn.execute(anchor_query, tuple(anchor_params))
    conn.commit()

    cur = conn.cursor()
    
    # Re-fetch for logging (hybrid)
    log_query = """
        SELECT name, landmark_score FROM pois
        WHERE (city_name = ? COLLATE NOCASE
    """
    log_params = [city_name]
    if city_res and city_res["lat"] and city_res["lon"]:
        log_query += " OR (lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?)"
        log_params.extend([clat - 0.18, clat + 0.18, clon - 0.18, clon + 0.18])
    log_query += ") AND is_anchor_landmark = 1 ORDER BY landmark_score DESC"
    
    cur.execute(log_query, tuple(log_params))
    anchors = cur.fetchall()
    logger.info(f"{city_name}: anchors set → {[r[0] for r in anchors]}")
    conn.close()


async def run(city: Optional[str] = None, enrich_all: bool = False,
              limit: int = ENRICH_LIMIT_PER_CITY):
    ensure_columns()
    conn = sqlite3.connect(DB_PATH)
    cur  = conn.cursor()

    if enrich_all:
        cur.execute("SELECT DISTINCT city_name FROM pois WHERE city_name IS NOT NULL")
        cities = [r[0] for r in cur.fetchall()]
    else:
        cities = [city] if city else []

    conn.close()

    async with aiohttp.ClientSession(
        headers={"User-Agent": "TravelBotEnrichment/1.0 (contact@example.com)"}
    ) as session:
        for c in cities:
            await enrich_city(session, DB_PATH, c, limit)
            await detect_anchors(DB_PATH, c)


# ── CLI ────────────────────────────────────────────────────────────
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="MediaWiki POI Enrichment Worker")
    parser.add_argument("--city",   type=str, help="Enrich a specific city")
    parser.add_argument("--all",    action="store_true", help="Enrich all cities")
    parser.add_argument("--limit",  type=int, default=ENRICH_LIMIT_PER_CITY)
    parser.add_argument("--anchors-only", action="store_true",
                        help="Only recompute anchors (skip Wikipedia calls)")
    args = parser.parse_args()

    ensure_columns()

    if args.anchors_only and args.city:
        asyncio.run(detect_anchors(DB_PATH, args.city))
    else:
        asyncio.run(run(city=args.city, enrich_all=args.all, limit=args.limit))
