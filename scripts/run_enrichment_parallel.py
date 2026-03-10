"""
Wikipedia Enrichment Runner — Parallel, All Cities, Resume-Capable
===================================================================
Enriches ALL cities in the pois table with Wikipedia data.

Key improvements over the serial runner:
  - Runs CONCURRENCY cities simultaneously (default: 8)
  - Skips cities already enriched (resume-safe)
  - Progress bar + ETA with tqdm
  - Logs to enrichment_progress.log (append, UTF-8)
  - Respects Wikipedia rate limits via asyncio semaphore + delay

Run:
  python run_enrichment_parallel.py
  python run_enrichment_parallel.py --concurrency 12 --limit 150

Estimated time:
  10,000 cities × 150 POIs × 0.15s / concurrency=8 ≈ ~8 hours
  (can be accelerated by raising --concurrency, max ~15 before WP rate-limits)
"""

import asyncio
import sqlite3
import argparse
import sys
import io
import time
import logging
from typing import List, Tuple

# UTF-8 stdout
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("enrichment_progress.log", mode="a", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)

DB_PATH = "hospitality_dataset.db"


def get_pending_cities() -> List[Tuple[str, int]]:
    """
    Return ALL cities that have POIs which still need enrichment 
    (considering the new hybrid geo-logic, some cities may have new pending POIs).
    """
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # Check for cities where some POIs are not enriched yet
    cur.execute("""
        SELECT city_name, COUNT(*) as cnt
        FROM pois
        WHERE city_name IS NOT NULL
          AND (wikipedia_enriched_at IS NULL OR (wikipedia_verified=0 AND wikipedia_enriched_at IS NOT NULL))
        GROUP BY city_name
        ORDER BY cnt DESC
    """)
    cities = [(r[0], r[1]) for r in cur.fetchall()]
    conn.close()
    return cities


def get_all_cities() -> List[Tuple[str, int]]:
    """All cities ordered by POI count."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        SELECT city_name, COUNT(*) as cnt
        FROM pois
        WHERE city_name IS NOT NULL
        GROUP BY city_name
        ORDER BY cnt DESC
    """)
    cities = [(r[0], r[1]) for r in cur.fetchall()]
    conn.close()
    return cities


async def enrich_one(session, semaphore, city: str, poi_count: int,
                     idx: int, total: int, limit: int):
    """Enrich a single city under a semaphore."""
    from workers.wiki_enrichment import enrich_city, detect_anchors
    from serp_enrichment import run_enrichment as run_serp_enrichment
    async with semaphore:
        try:
            logger.info(f"[{idx}/{total}] {city} ({poi_count} POIs)")
            # 1. Wikipedia Enrichment
            await enrich_city(session, DB_PATH, city, limit)
            
            # 2. SERP Enrichment (Google Search signals)
            await run_serp_enrichment(city)
            
            # 3. Detect Anchors (using both Wiki + SERP signals)
            await detect_anchors(DB_PATH, city, top_n=5)
        except Exception as e:
            logger.error(f"  ERROR {city!r}: {e}")


async def run_parallel(concurrency: int = 8, limit: int = 150, mode: str = "resume"):
    import aiohttp
    from workers.wiki_enrichment import ensure_columns, detect_anchors

    ensure_columns()

    if mode == "repair-anchors":
        cities = get_all_cities()
        logger.info(f"REPAIR MODE: Recomputing anchors parallel (concurrency=50) for {len(cities)} cities...")
        total = len(cities)
        
        async def repair_one(city, i):
            try:
                await detect_anchors(DB_PATH, city)
            except Exception as e:
                logger.error(f"Error re-anchoring {city}: {e}")

        # Batch repair
        repair_batch_size = 50
        for start in range(0, total, repair_batch_size):
            batch = [repair_one(c[0], i) for i, c in enumerate(cities[start:start + repair_batch_size])]
            await asyncio.gather(*batch)
            if (start + repair_batch_size) % 500 == 0 or (start + repair_batch_size) >= total:
                logger.info(f"Re-anchored {min(start + repair_batch_size, total)}/{total} cities...")
        
        logger.info("======= ANCHOR REPAIR COMPLETE =======")
        return

    if mode == "resume":
        cities = get_pending_cities()
        logger.info(f"Resume mode: {len(cities)} cities have pending POIs")
    else:
        cities = get_all_cities()
        logger.info(f"Full run: {len(cities)} cities total")

    total = len(cities)
    if total == 0:
        logger.info("All cities already enriched!")
        return

    semaphore = asyncio.Semaphore(concurrency)
    headers = {"User-Agent": "TravelBotEnricher/2.0 (contact@example.com)"}

    connector = aiohttp.TCPConnector(limit=concurrency * 2)
    async with aiohttp.ClientSession(headers=headers, connector=connector) as session:
        tasks = [
            enrich_one(session, semaphore, city, cnt, i + 1, total, limit)
            for i, (city, cnt) in enumerate(cities)
        ]
        # Process in batches to avoid overwhelming memory
        batch_size = concurrency * 4
        for start in range(0, len(tasks), batch_size):
            batch = tasks[start:start + batch_size]
            await asyncio.gather(*batch)
            done = min(start + batch_size, total)
            pct = done / total * 100
            logger.info(f"=== Progress: {done}/{total} cities ({pct:.1f}%) ===")

    logger.info("======= ENRICHMENT COMPLETE =======")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--concurrency", type=int, default=8,
                        help="Parallel cities at once (default: 8)")
    parser.add_argument("--limit", type=int, default=150,
                        help="Max POIs to enrich per city (default: 150)")
    parser.add_argument("--all", action="store_true",
                        help="Re-enrich all cities (default: resume/skip done)")
    parser.add_argument("--repair-anchors", action="store_true",
                        help="Only recompute anchors for all cities (fast)")
    args = parser.parse_args()

    mode = "resume"
    if args.all: mode = "full"
    if args.repair_anchors: mode = "repair-anchors"

    start = time.time()
    asyncio.run(run_parallel(
        concurrency=args.concurrency,
        limit=args.limit,
        mode=mode,
    ))
    elapsed = time.time() - start
    logger.info(f"Total elapsed: {elapsed/3600:.1f}h ({elapsed:.0f}s)")
