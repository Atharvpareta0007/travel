import asyncio
import sqlite3
import time
import logging 
import sys
import io
import argparse
import random
import ctypes
from typing import List, Tuple
from workers.wiki_enrichment import enrich_city, detect_anchors, ensure_columns
from serp_enrichment import run_enrichment as run_serp_enrichment
from utils.rate_limiter import GlobalWikipediaLimiter

# UTF-8 stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("turbo_progress.log", mode="a", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)

# Windows Power Management Flags
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002

class WindowsInhibitor:
    """Prevents Windows from sleeping or turning off the screen."""
    def __enter__(self):
        if sys.platform == "win32":
            logger.info("Power Management: Preventing System Sleep & Screen Off.")
            ctypes.windll.kernel32.SetThreadExecutionState(
                ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
            )
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if sys.platform == "win32":
            logger.info("Power Management: Restoring default state.")
            ctypes.windll.kernel32.SetThreadExecutionState(ES_CONTINUOUS)

DB_PATH = "hospitality_dataset.db"

def get_pending_cities(limit: int = 1000) -> List[Tuple[str, int]]:
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # Prioritize cities with most POIs that haven't been fully enriched
    cur.execute("""
        SELECT city_name, COUNT(*) as cnt
        FROM pois
        WHERE city_name IS NOT NULL
          AND (wikipedia_enriched_at IS NULL OR wikipedia_verified = 0)
        GROUP BY city_name
        ORDER BY cnt DESC
        LIMIT ?
    """, (limit,))
    cities = [(r[0], r[1]) for r in cur.fetchall()]
    conn.close()
    return cities

async def turbo_enrich_one(session, city: str, poi_count: int, limit_per_city: int):
    """Turbo: Wiki + SERP + Anchors in a single flow."""
    try:
        # 1. Wiki
        await enrich_city(session, DB_PATH, city, limit_per_city)
        # 2. SERP
        await run_serp_enrichment(city)
        # 3. Anchors
        await detect_anchors(DB_PATH, city)
    except Exception as e:
        logger.error(f"TURBO Error for {city}: {e}")

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=25, help="Parallel cities (default: 25)")
    parser.add_argument("--rps", type=float, default=5.0, help="Global Wiki Requests Per Second")
    parser.add_argument("--limit-cities", type=int, default=1000)
    parser.add_argument("--limit-pois", type=int, default=200)
    args = parser.parse_args()

    ensure_columns()
    
    # Initialize Global Limiter
    GlobalWikipediaLimiter.get_instance(rps=args.rps)
    
    cities = get_pending_cities(args.limit_cities)
    if not cities:
        logger.info("No pending cities found.")
        return

    import aiohttp
    connector = aiohttp.TCPConnector(limit=max(100, args.concurrency * 2))
    headers = {"User-Agent": "TravelBotTurbo/3.0"}
    
    async with aiohttp.ClientSession(headers=headers, connector=connector) as session:
        semaphore = asyncio.Semaphore(args.concurrency)
        
        async def sem_worker(city, count):
            async with semaphore:
                await turbo_enrich_one(session, city, count, args.limit_pois)

        tasks = [sem_worker(c[0], c[1]) for c in cities]
        logger.info(f"Starting Turbo Enrichment for {len(cities)} cities | Concurrency={args.concurrency} | Wiki RPS={args.rps}")
        
        with WindowsInhibitor():
            start_time = time.time()
            try:
                await asyncio.gather(*tasks)
            except KeyboardInterrupt:
                logger.warning("Session interrupted. Database state preserved for resume.")
            
            total_time = time.time() - start_time
            logger.info(f"TURBO SESSION COMPLETE. Elapsed: {total_time/3600:.2f}h")

if __name__ == "__main__":
    asyncio.run(main())
