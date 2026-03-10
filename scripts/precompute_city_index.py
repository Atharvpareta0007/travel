"""
Precompute City Vector Index

Creates an offline .pkl file containing all POIs and their SentenceTransformer
embeddings for a specific city. This completely bypasses the ~47s OSM fetch 
and ~10s FAISS build times during request latency.

Usage:
    python scripts/precompute_city_index.py "Tokyo"
"""

import sys
import pickle
import asyncio
import logging
from pathlib import Path

# Add root to pythonpath
sys.path.insert(0, ".")

from services.city_resolver_v14 import resolve_city
from services.osm_fetcher_v14 import fetch_pois, fetch_restaurants_osm
from services.poi_filter_v14 import filter_valid_pois
from services.poi_deduplicator_v14 import deduplicate_pois
from services.landmark_detector_v14 import detect_landmarks
from services.vector_search_v14 import _get_model, _poi_to_text

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger(__name__)

async def precompute_city(destination: str):
    logger.info(f"--- PRECOMPUTING INDEX FOR: {destination} ---")
    
    # 1. Resolve City
    city_info = await resolve_city(destination)
    lat, lon = city_info["lat"], city_info["lon"]
    
    # 2. Fetch OSM
    logger.info("Fetching POIs from OSM...")
    pois_task = fetch_pois(lat, lon, radius_km=15)
    rest_task = fetch_restaurants_osm(lat, lon, radius_km=10)
    raw_pois, raw_rests = await asyncio.gather(pois_task, rest_task)
    
    all_raw = raw_pois + raw_rests
    logger.info(f"Fetched {len(all_raw)} total nodes")
    
    # 3. Filter & Dedup
    filtered = filter_valid_pois(all_raw)
    deduped = deduplicate_pois(filtered)
    
    # 4. Landmark Detection (Wikipedia tags etc.)
    final_pois = detect_landmarks(deduped)
    logger.info(f"Final usable POIs: {len(final_pois)}")
    
    # 5. Build Embeddings
    logger.info("Building embeddings...")
    model = _get_model()
    if not model:
        logger.error("Could not load sentence transformers!")
        return
        
    texts = [_poi_to_text(p) for p in final_pois]
    embeddings = model.encode(texts, show_progress_bar=True, normalize_embeddings=True)
    
    # 6. Save PKL
    out_dir = Path("data/city_index")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{city_info['name']}.pkl"
    
    data = {
        "city_info": city_info,
        "pois": final_pois,
        "embeddings": embeddings
    }
    
    with open(out_path, "wb") as f:
        pickle.dump(data, f)
        
    logger.info(f"✅ Success! Saved {out_path} ({out_path.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/precompute_city_index.py <City_Name>")
        sys.exit(1)
        
    asyncio.run(precompute_city(sys.argv[1]))
