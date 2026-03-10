import logging
import os
from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy.orm import Session
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.schemas.itinerary import ItinerarySchema
from app.models.db_models import City, Itinerary, TravelerType
from app.services.planner import plan_itinerary, redesign_day, replace_block
from app.utils.json_validator import validate_with_retry
from typing import Dict, Any
from pydantic import ValidationError

app = FastAPI()
logger = logging.getLogger(__name__)

# Dependency stub for DB session
# Replace with actual session management in production

def get_db():
    db_url = os.getenv("DATABASE_URL", "sqlite:///./hospitality_dataset.db")
    engine = create_engine(db_url)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.post("/itinerary", response_model=ItinerarySchema)
def create_itinerary(payload: Dict[str, Any], db: Session = Depends(get_db)):
    try:
        city_name = (payload.get("city") or "").strip()
        traveler_type_raw = payload.get("traveler_type")
        days = int(payload.get("days", 2))
        if not city_name:
            raise HTTPException(status_code=422, detail="Missing required field: city")
        if not traveler_type_raw:
            raise HTTPException(status_code=422, detail="Missing required field: traveler_type")
        traveler_type = TravelerType(traveler_type_raw)
        city = db.query(City).filter(City.name == city_name).first()
        if not city:
            raise HTTPException(status_code=404, detail="City not found")

        result = plan_itinerary(db, city, traveler_type, days=days)
        validated = validate_with_retry(ItinerarySchema, result)
    except HTTPException:
        raise
    except (ValidationError, ValueError, KeyError, TypeError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception(f"Unhandled engine failure in /itinerary: {e}")
        raise HTTPException(status_code=500, detail="Internal itinerary engine failure")
    return validated

@app.post("/itinerary/{itinerary_id}/redesign-day", response_model=ItinerarySchema)
def redesign_itinerary_day(itinerary_id: int, payload: Dict[str, Any], db: Session = Depends(get_db)):
    try:
        day_number = int(payload.get("day_number"))
        itinerary = db.query(Itinerary).get(itinerary_id)
        if not itinerary:
            raise HTTPException(status_code=404, detail="Itinerary not found")
        day = redesign_day(db, itinerary, day_number)
        result = itinerary.summary
        result["days"][day_number - 1] = day
        validated = validate_with_retry(ItinerarySchema, result)
    except HTTPException:
        raise
    except (ValidationError, ValueError, KeyError, TypeError, IndexError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception(f"Unhandled engine failure in /itinerary/{itinerary_id}/redesign-day: {e}")
        raise HTTPException(status_code=500, detail="Internal itinerary engine failure")
    return validated

@app.post("/itinerary/{itinerary_id}/replace-block", response_model=ItinerarySchema)
def replace_itinerary_block(itinerary_id: int, payload: Dict[str, Any], db: Session = Depends(get_db)):
    try:
        day_number = int(payload.get("day_number"))
        block_index = int(payload.get("block_index"))
        itinerary = db.query(Itinerary).get(itinerary_id)
        if not itinerary:
            raise HTTPException(status_code=404, detail="Itinerary not found")
        day = replace_block(db, itinerary, day_number, block_index)
        result = itinerary.summary
        result["days"][day_number - 1] = day
        validated = validate_with_retry(ItinerarySchema, result)
    except HTTPException:
        raise
    except (ValidationError, ValueError, KeyError, TypeError, IndexError) as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        logger.exception(f"Unhandled engine failure in /itinerary/{itinerary_id}/replace-block: {e}")
        raise HTTPException(status_code=500, detail="Internal itinerary engine failure")
    return validated
