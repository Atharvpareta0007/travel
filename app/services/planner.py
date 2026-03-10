from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text, func
from app.models.db_models import City, POI, Restaurant, Itinerary, ItineraryDay, TravelerType
import datetime

BLOCKS_PER_DAY = 6
START_TIME = 8
END_TIME = 21

TRAVELER_PACING = {
    "couple": 1.0,
    "family": 0.8,
    "friends": 1.1,
    "solo": 1.2,
}

def cluster_pois_by_distance(session: Session, city_id: int, used_poi_ids: List[int], blocks: int) -> List[POI]:
    """Fetch top POIs by popularity while excluding already used IDs."""
    q = session.query(POI).filter(POI.city_id == city_id)
    if used_poi_ids:
        q = q.filter(~POI.id.in_(used_poi_ids))
    return (
        q.order_by(POI.popularity.desc().nullslast())
        .limit(blocks)
        .all()
    )

def select_meal_restaurant(session: Session, city_id: int, exclude_ids: List[int]) -> Restaurant:
    q = session.query(Restaurant).filter(Restaurant.city_id == city_id)
    if exclude_ids:
        q = q.filter(~Restaurant.id.in_(exclude_ids))
    return q.order_by(func.random()).first()

def plan_itinerary(session: Session, city: City, traveler_type: TravelerType, days: int = 2) -> Dict[str, Any]:
    used_poi_ids = set()
    itinerary_days = []
    for day in range(1, days + 1):
        blocks = int(BLOCKS_PER_DAY * TRAVELER_PACING[traveler_type.value])
        pois = cluster_pois_by_distance(session, city.id, list(used_poi_ids), blocks)
        used_poi_ids.update([p.id for p in pois])
        schedule = []
        time = START_TIME
        for poi in pois:
            schedule.append({
                "start": f"{time:02d}:00",
                "end": f"{time+2:02d}:00",
                "activity": poi.name,
                "category": poi.category,
                "poi_id": poi.id
            })
            time += 2
        # Insert lunch and dinner
        lunch_rest = select_meal_restaurant(session, city.id, [])
        dinner_rest = select_meal_restaurant(session, city.id, [lunch_rest.id] if lunch_rest else [])
        if lunch_rest:
            schedule.insert(2, {"start": "12:00", "end": "13:00", "activity": lunch_rest.name, "category": "lunch", "restaurant_id": lunch_rest.id})
        if dinner_rest:
            schedule.append({"start": "19:00", "end": "20:00", "activity": dinner_rest.name, "category": "dinner", "restaurant_id": dinner_rest.id})
        itinerary_days.append({
            "day_number": day,
            "schedule": schedule,
            "meals": {"lunch": lunch_rest.name if lunch_rest else None, "dinner": dinner_rest.name if dinner_rest else None},
            "redesign_options": ["replace_block", "redesign_day"]
        })
    return {
        "summary": {"city": city.name, "traveler_type": traveler_type.value, "days": days},
        "days": itinerary_days,
        "version": 1
    }

def redesign_day(session: Session, itinerary: Itinerary, day_number: int) -> Dict[str, Any]:
    # Remove POIs for this day from used list, replan
    used_poi_ids = [p["poi_id"] for d in itinerary.days if d.day_number != day_number for p in d.schedule if "poi_id" in p]
    city = session.query(City).get(itinerary.city_id)
    traveler_type = itinerary.traveler_type
    blocks = int(BLOCKS_PER_DAY * TRAVELER_PACING[traveler_type.value])
    pois = cluster_pois_by_distance(session, city.id, used_poi_ids, blocks)
    schedule = []
    time = START_TIME
    for poi in pois:
        schedule.append({
            "start": f"{time:02d}:00",
            "end": f"{time+2:02d}:00",
            "activity": poi.name,
            "category": poi.category,
            "poi_id": poi.id
        })
        time += 2
    lunch_rest = select_meal_restaurant(session, city.id, [])
    dinner_rest = select_meal_restaurant(session, city.id, [lunch_rest.id] if lunch_rest else [])
    if lunch_rest:
        schedule.insert(2, {"start": "12:00", "end": "13:00", "activity": lunch_rest.name, "category": "lunch", "restaurant_id": lunch_rest.id})
    if dinner_rest:
        schedule.append({"start": "19:00", "end": "20:00", "activity": dinner_rest.name, "category": "dinner", "restaurant_id": dinner_rest.id})
    return {
        "day_number": day_number,
        "schedule": schedule,
        "meals": {"lunch": lunch_rest.name if lunch_rest else None, "dinner": dinner_rest.name if dinner_rest else None},
        "redesign_options": ["replace_block", "redesign_day"]
    }

def replace_block(session: Session, itinerary: Itinerary, day_number: int, block_index: int) -> Dict[str, Any]:
    day = next((d for d in itinerary.days if d.day_number == day_number), None)
    if not day:
        raise ValueError("Day not found")
    used_poi_ids = [p["poi_id"] for d in itinerary.days for p in d.schedule if "poi_id" in p]
    city = session.query(City).get(itinerary.city_id)
    pois = cluster_pois_by_distance(session, city.id, used_poi_ids, 1)
    if not pois:
        raise ValueError("No available POIs to replace")
    new_poi = pois[0]
    block = day.schedule[block_index]
    block.update({"activity": new_poi.name, "category": new_poi.category, "poi_id": new_poi.id})
    return day
