import duckdb
import fsspec
import logging
from typing import List, Dict, Any
from sqlalchemy.orm import Session
from app.models.db_models import City, POI
from rapidfuzz import fuzz
from loguru import logger

TOURISM_TAGS = {"museum", "park", "historic", "viewpoint", "art_gallery", "zoo", "aquarium", "castle", "monument", "theme_park", "landmark", "cathedral", "church", "mosque", "temple", "synagogue", "palace", "fort", "memorial", "garden", "beach", "lake", "mountain", "forest", "national_park"}


def city_quality_score(pois: List[Dict[str, Any]]) -> float:
    """Score city based on number and diversity of tourism POIs."""
    if not pois:
        return 0.0
    unique_categories = set(p["category"] for p in pois)
    return len(pois) * 0.7 + len(unique_categories) * 2.0


def dedupe_pois(pois: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Deduplicate POIs by lat/lon and name similarity."""
    seen = []
    for poi in pois:
        duplicate = False
        for s in seen:
            if (
                abs(poi["lat"] - s["lat"]) < 0.0002
                and abs(poi["lon"] - s["lon"]) < 0.0002
                and fuzz.ratio(poi["name"].lower(), s["name"].lower()) > 90
            ):
                duplicate = True
                break
        if not duplicate:
            seen.append(poi)
    return seen


def fetch_foursquare_pois(city: City, iceberg_catalog_url: str) -> List[Dict[str, Any]]:
    """Fetch POIs for a city from Foursquare OS Places via DuckDB + Iceberg REST."""
    query = f"""
    SELECT name, category, latitude as lat, longitude as lon
    FROM read_iceberg('{iceberg_catalog_url}', 'foursquare_places')
    WHERE city = '{city.name}' AND category IN {tuple(TOURISM_TAGS)}
    """
    logger.info(f"Running DuckDB query for city {city.name}")
    with duckdb.connect() as con:
        con.execute(query)
        rows = con.fetchall()
    pois = [
        {"name": r[0], "category": r[1], "lat": r[2], "lon": r[3]} for r in rows
    ]
    return pois


def save_pois_to_db(session: Session, city: City, pois: List[Dict[str, Any]]):
    """Save POIs to Postgres DB."""
    for poi in pois:
        db_poi = POI(
            name=poi["name"],
            category=poi["category"],
            popularity=None,
            lat=poi["lat"],
            lon=poi["lon"],
            geometry=f"SRID=4326;POINT({poi['lon']} {poi['lat']})",
            city_id=city.id,
        )
        session.add(db_poi)
    session.commit()


def bootstrap_city_pois(session: Session, city: City, iceberg_catalog_url: str):
    logger.info(f"Bootstrapping POIs for city: {city.name}")
    pois = fetch_foursquare_pois(city, iceberg_catalog_url)
    logger.info(f"Fetched {len(pois)} POIs from Foursquare")
    pois = [p for p in pois if p["category"] in TOURISM_TAGS]
    logger.info(f"Filtered to {len(pois)} tourism POIs")
    pois = dedupe_pois(pois)
    logger.info(f"Deduped to {len(pois)} POIs")
    score = city_quality_score(pois)
    logger.info(f"City quality score: {score}")
    save_pois_to_db(session, city, pois)
    logger.info(f"Saved {len(pois)} POIs to DB")
