import aiohttp
import asyncio
import logging
import sqlite3
from datetime import datetime
from workers.wiki_enrichment import (
    enrich_city, detect_anchors, ensure_columns, DB_PATH
)
from serp_enrichment import run_enrichment as run_serp_enrichment

logger = logging.getLogger(__name__)

async def jit_enrich_city(city_name: str, db_path: str = DB_PATH):
    """
    Synchronous-feeling async enrichment for a specific city.
    Checks if enrichment is needed first to minimize latency.
    """
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()
    cur.execute("""
        SELECT COUNT(*) FROM pois 
        WHERE city_name = ? COLLATE NOCASE 
          AND (wikipedia_verified = 1 OR serp_verified = 1)
    """, (city_name,))
    verified_count = cur.fetchone()[0]
    conn.close()

    # If we have at least 8 verified tourism points, we consider it "usable" for JIT
    if verified_count >= 8:
        logger.info(f"JIT: City '{city_name}' already usable ({verified_count} verified POIs). Skipping.")
        return

    logger.info(f"JIT Enrichment START for: {city_name} (Current verified: {verified_count})")
    
    # 2. Wikipedia (Max 15 POIs for JIT - fast-path)
    async with aiohttp.ClientSession() as session:
        await enrich_city(session, db_path, city_name, limit=15)
        
    # 3. SERP (Limited)
    await run_serp_enrichment(city_name)
    
    # 4. Anchors
    await detect_anchors(db_path, city_name)
    
    logger.info(f"JIT Enrichment COMPLETE for: {city_name}")

async def jit_enrich_destination(dest_name: str, db_path: str = DB_PATH):
    """
    Resolves the destination and triggers parallel JIT enrichment for all planning units.
    """
    from engine.destination_resolver import resolve_destination
    try:
        res = resolve_destination(dest_name)
        cities = res.get("planning_units", [])
        if not cities:
             # Fallback: maybe it's just a city name
             await jit_enrich_city(dest_name, db_path)
             return
        
        # Parallel enrichment for all units in requested destination
        tasks = [jit_enrich_city(c["name"], db_path) for c in cities]
        await asyncio.gather(*tasks)
    except Exception as e:
        logger.warning(f"JIT Resolve skipped for '{dest_name}': {e}")
        # Final fallback
        await jit_enrich_city(dest_name, db_path)
