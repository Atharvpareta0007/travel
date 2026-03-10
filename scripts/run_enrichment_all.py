"""
Wikipedia Enrichment Runner — All Cities
========================================
Runs the wiki_enrichment worker across EVERY city in the pois table.
Progress is written to enrichment_progress.log (UTF-8).

Run:  python run_enrichment_all.py
      python run_enrichment_all.py --limit 50   (POIs per city)
"""
import asyncio
import sqlite3
import argparse
import sys
import io

# Force UTF-8 output
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[
        logging.FileHandler("enrichment_progress.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ]
)
logger = logging.getLogger(__name__)


def get_all_cities(db_path: str = "hospitality_dataset.db"):
    conn = sqlite3.connect(db_path)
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


async def run_all(limit: int = 200):
    from workers.wiki_enrichment import ensure_columns, enrich_city, detect_anchors
    import aiohttp

    ensure_columns()
    cities = get_all_cities()
    logger.info(f"Starting enrichment for {len(cities)} cities (limit {limit} POIs each)")

    async with aiohttp.ClientSession(
        headers={"User-Agent": "TravelBotEnrichment/1.0 (contact@example.com)"}
    ) as session:
        for i, (city_name, poi_count) in enumerate(cities):
            try:
                logger.info(f"[{i+1}/{len(cities)}] {city_name} ({poi_count} POIs)")
                await enrich_city(session, "hospitality_dataset.db", city_name, limit)
                await detect_anchors("hospitality_dataset.db", city_name, top_n=5)
            except Exception as e:
                logger.error(f"  ERROR enriching {city_name!r}: {e}")

    logger.info("======= ENRICHMENT COMPLETE =======")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Enrich all cities with Wikipedia data")
    parser.add_argument("--limit", type=int, default=200,
                        help="Max POIs to enrich per city (default: 200)")
    args = parser.parse_args()
    asyncio.run(run_all(limit=args.limit))
