from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel
from models import Base, Itinerary, DayBlock
from planner_logic import PlannerService
from validator_service import JSONValidator, SafetyLayer
from llm_service import LLMService
from itinerary_engine import ItineraryEngine
from schemas import (
    AntigravityItineraryRequest, TripProfile, BackendConstraints,
    Modification, MasterItineraryResponse
)
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import os
import json
import logging
import sys

# Windows Unicode Stability
if sys.platform == "win32":
    try:
        import codecs
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except (AttributeError, Exception):
        pass

logger = logging.getLogger(__name__)

app = FastAPI(title="B2B Travel Itinerary Microservice")

# ── Mount new production API (SERP-first pipeline) ──
try:
    from api.main import router as production_router
    app.include_router(production_router, tags=["Production"])
    logger.info("Mounted production API router (/generate-itinerary, /regenerate-day)")
except Exception as e:
    logger.warning(f"Could not mount production router: {e}")

# CORS — allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health_check():
    return {"status": "ok", "version": "15.0.0"}

@app.on_event("startup")
async def startup_event():
    """Pre-load heavy ML models on startup."""
    try:
        from services.vector_search_v14 import _get_model
        logger.info("Pre-loading Vector Search model...")
        _get_model()
        logger.info("Vector Search model ready.")
    except Exception as e:
        logger.error(f"Failed to pre-load model: {e}")


# Serve frontend
FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "frontend")
if os.path.isdir(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="frontend")

    @app.get("/")
    def serve_frontend():
        return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hospitality_dataset.db")
engine_db = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_db)

# Create tables
Base.metadata.create_all(bind=engine_db)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ═══════════════════════════════════════════════════════════════
# REQUEST SCHEMAS
# ═══════════════════════════════════════════════════════════════

class ItineraryRequest(BaseModel):
    city_name: str
    num_days: int
    traveler_type: str  # couple, family, friends, solo
    travelers_count: int = 2
    pace: str = "moderate"
    budget: Optional[int] = None
    interests: List[str] = []

class RedesignRequest(BaseModel):
    instruction: str

class ReplaceBlockRequest(BaseModel):
    start_time: str
    end_time: str
    instruction: Optional[str] = None


# ═══════════════════════════════════════════════════════════════
# ENDPOINTS
# ═══════════════════════════════════════════════════════════════

@app.post("/itinerary")
def create_itinerary(req: ItineraryRequest, db: Session = Depends(get_db)):
    """Deterministic (non-AI) itinerary generation."""
    planner = PlannerService(db)
    from models import City
    city = db.query(City).filter(City.name == req.city_name).first()
    if not city:
        raise HTTPException(status_code=400, detail="City not found in database.")
    itinerary_data = planner.create_itinerary(city.id, req.num_days, req.traveler_type)

    new_itinerary = Itinerary(
        city_id=city.id,
        traveler_type=req.traveler_type,
        summary=itinerary_data["summary"]
    )
    db.add(new_itinerary)
    db.commit()
    db.refresh(new_itinerary)

    for day in itinerary_data["days"]:
        db_day = DayBlock(
            itinerary_id=new_itinerary.id,
            day_number=day["day_number"],
            schedule=day["schedule"],
            meals=day["meals"],
            redesign_options=day.get("redesign_options")
        )
        db.add(db_day)

    db.commit()
    itinerary_data["id"] = new_itinerary.id
    itinerary_data["version"] = new_itinerary.version
    return itinerary_data


@app.post("/itinerary/ai")
def create_itinerary_ai(req: ItineraryRequest, db: Session = Depends(get_db)):
    """AI-powered itinerary generation using local LLM and database POIs."""
    return _run_ai_pipeline(
        mode="generate",
        city_name=req.city_name,
        num_days=req.num_days,
        traveler_type=req.traveler_type,
        travelers_count=req.travelers_count,
        pace=req.pace,
        budget=req.budget,
        interests=req.interests,
        db=db
    )


@app.post("/itinerary/ai/{itinerary_id}/redesign-day/{day_num}")
def redesign_day_ai(
    itinerary_id: int,
    day_num: int,
    req: RedesignRequest,
    db: Session = Depends(get_db)
):
    """AI-powered day redesign using the iterative system."""
    # Load existing itinerary from DB
    existing = db.query(Itinerary).filter(Itinerary.id == itinerary_id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Itinerary not found.")

    days = db.query(DayBlock).filter(DayBlock.itinerary_id == itinerary_id).all()
    current_itinerary = {
        "days": [
            {
                "day_number": d.day_number,
                "schedule": d.schedule,
                "meals": d.meals
            } for d in days
        ]
    }

    from models import City
    city = db.query(City).filter(City.id == existing.city_id).first()

    return _run_ai_pipeline(
        mode="redesign_day",
        city_name=city.name if city else "Unknown",
        num_days=len(days),
        traveler_type=existing.traveler_type or "solo",
        modification={"target_day": day_num, "instruction": req.instruction},
        current_itinerary=current_itinerary,
        version=(existing.version or 1) + 1,
        db=db
    )


@app.post("/itinerary/ai/{itinerary_id}/replace-block/{day_num}")
def replace_block_ai(
    itinerary_id: int,
    day_num: int,
    req: ReplaceBlockRequest,
    db: Session = Depends(get_db)
):
    """AI-powered single block replacement."""
    existing = db.query(Itinerary).filter(Itinerary.id == itinerary_id).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Itinerary not found.")

    days = db.query(DayBlock).filter(DayBlock.itinerary_id == itinerary_id).all()
    current_itinerary = {
        "days": [
            {
                "day_number": d.day_number,
                "schedule": d.schedule,
                "meals": d.meals
            } for d in days
        ]
    }

    from models import City
    city = db.query(City).filter(City.id == existing.city_id).first()

    return _run_ai_pipeline(
        mode="replace_block",
        city_name=city.name if city else "Unknown",
        num_days=len(days),
        traveler_type=existing.traveler_type or "solo",
        modification={
            "target_day": day_num,
            "replace_time_block": {
                "day": day_num,
                "start_time": req.start_time,
                "end_time": req.end_time,
            },
            "instruction": req.instruction
        },
        current_itinerary=current_itinerary,
        version=(existing.version or 1) + 1,
        db=db
    )


# Legacy endpoints kept for backward compatibility
@app.post("/itinerary/{id}/redesign-day/{day_num}")
def redesign_day_legacy(id: int, day_num: int, req: RedesignRequest, db: Session = Depends(get_db)):
    planner = PlannerService(db)
    day = planner.redesign_day(id, day_num, req.instruction)
    if not day:
        raise HTTPException(status_code=404, detail="Day not found")
    return {
        "day_number": day.day_number,
        "schedule": day.schedule,
        "meals": day.meals,
        "status": "redesigned"
    }


@app.post("/itinerary/{id}/replace-block")
def replace_block_legacy(id: int, block_data: Dict[str, Any], db: Session = Depends(get_db)):
    return {"message": "Block replaced successfully", "itinerary_id": id}


# ═══════════════════════════════════════════════════════════════
# CORE AI PIPELINE
# ═══════════════════════════════════════════════════════════════

def _run_ai_pipeline(
    *,
    mode: str = "generate",
    city_name: str,
    num_days: int = 2,
    traveler_type: str = "solo",
    travelers_count: int = 2,
    pace: str = "moderate",
    budget: Optional[int] = None,
    interests: List[str] = None,
    modification: Optional[dict] = None,
    current_itinerary: Optional[dict] = None,
    version: int = 1,
    db: Session = None,
) -> dict:
    """
    Central AI pipeline that:
    1. Fetches candidate data from the database
    2. Builds the Antigravity request object
    3. Calls the LLM
    4. Validates JSON schema
    5. Runs backend safety checks
    6. Auto-retries once if invalid
    """
    interests = interests or []
    ie = ItineraryEngine()
    llm = LLMService()
    validator = JSONValidator()

    # 1. Get candidates from DB (keep small for fast LLM response)
    poi_limit = max(num_days * 7, 15)  # ~7 POIs per day
    candidate_pois = ie.get_candidate_pois(city_name, limit=poi_limit)
    candidate_restaurants = ie.get_candidate_restaurants(city_name, limit=max(num_days * 3, 6))
    candidate_hotels = ie.get_candidate_hotels(city_name)

    if not candidate_pois:
        raise HTTPException(
            status_code=400,
            detail=f"No POIs found for city '{city_name}'. Run data enrichment first."
        )

    # 2. Build Antigravity request
    antigravity_req = {
        "mode": mode,
        "destination": city_name,
        "trip_profile": {
            "days": num_days,
            "traveler_type": traveler_type,
            "travelers_count": travelers_count,
            "pace": pace,
            "budget": budget,
            "interests": interests,
        },
        "backend_constraints": {
            "daily_start_time": "08:00",
            "daily_end_time": "21:00",
            "max_daily_minutes": 480,
        },
        "modification": modification,
        "candidate_pois": candidate_pois,
        "candidate_restaurants": candidate_restaurants,
        "candidate_hotels": candidate_hotels,
        "current_itinerary": current_itinerary,
        "version": version,
    }

    # 3. Call LLM (with one auto-retry on safety failure)
    max_attempts = 2
    last_errors = []

    for attempt in range(max_attempts):
        llm_output = llm.format_itinerary(antigravity_req)

        # Debug: Log raw LLM output
        logger.warning(f"Attempt {attempt + 1} raw LLM output (first 500 chars): {llm_output[:500]}")

        # 4. Validate JSON schema
        validated = validator.validate_and_correct(MasterItineraryResponse, llm_output)
        if not validated:
            logger.warning(f"Attempt {attempt + 1}: JSON schema validation failed.")
            last_errors.append("JSON schema validation failed")
            continue

        response_dict = validated.model_dump()

        # 5. Run backend safety checks
        safety_errors = SafetyLayer.run_safety_checks(response_dict, city_name)
        if safety_errors:
            logger.warning(f"Attempt {attempt + 1}: Safety check failed: {safety_errors}")
            last_errors = safety_errors
            continue

        # All checks passed
        return response_dict

    # All attempts failed — fallback to deterministic planner
    logger.error(f"AI pipeline failed after {max_attempts} attempts. Errors: {last_errors}")

    if db:
        try:
            planner = PlannerService(db)
            from models import City
            city = db.query(City).filter(City.name == city_name).first()
            if city:
                return planner.create_itinerary(city.id, num_days, traveler_type)
        except Exception as e:
            logger.error(f"Deterministic fallback also failed: {e}")

    raise HTTPException(
        status_code=500,
        detail={
            "error": "GENERATION_FAILED",
            "message": "AI generation failed after retries. Deterministic fallback unavailable.",
            "last_errors": last_errors,
        }
    )

# ═══════════════════════════════════════════════════════════════
# V2: DETERMINISTIC ENGINE PIPELINE (LLM for descriptions only)
# ═══════════════════════════════════════════════════════════════

from engine.intent_parser import parse_intent
from engine.vector_retrieval import VectorRetrieval
from engine.interest_scorer import score_pois
from engine.geo_cluster import cluster_pois, sort_cluster_by_proximity
from engine.anchor_enforcer import split_anchors, assign_anchors_to_days
from engine.day_builder import build_all_days, build_day
from engine.planner import plan_itinerary_v3, plan_itinerary
from engine.constraint_validator import validate_itinerary
from engine.llm_enhancer import EntityLockedLLMWrapper
from engine import redesign_engine
from engine.deterministic_v2 import plan_deterministic_itinerary
import time

# Initialize AI Enhancer
ENHANCER = EntityLockedLLMWrapper(db_path="hospitality_dataset.db")


# ── Run schema migration on startup (adds wiki columns if missing) ─
def _ensure_db_schema():
    try:
        from workers.wiki_enrichment import ensure_columns
        ensure_columns()
    except Exception as e:
        logger.warning(f"Schema migration skipped: {e}")

_ensure_db_schema()


class V2Request(BaseModel):
    city_name: str
    num_days: int = 3
    traveler_type: str = "friends"
    pace: str = "moderate"
    budget: Optional[int] = None
    interests: List[str] = []
    mode: str = "generate"
    modification: Optional[Dict[str, Any]] = None
    current_itinerary: Optional[Dict[str, Any]] = None
    version: int = 1


@app.post("/v2/itinerary")
async def v2_generate(req: V2Request):
    """
    Production pipeline:
    Intent → VectorRetrieval → CompositeSampling → AnchorEnforcement
    → GeoClustering → DayBuilder → ConstraintValidation → EntityLockedLLM
    """
    start_time = time.time()

    # 1. Parse intent
    intent = parse_intent(req.model_dump())

    # 2. JIT Enrichment (Real-time pull for requested destination)
    from engine.jit_enricher import jit_enrich_destination
    await jit_enrich_destination(intent.destination)



    # ── GENERATE MODE — Upgraded v3 Hierarchical Planner ─────
    if intent.mode == "generate":
        # 3. Call v3 deterministic core (Supports States, Countries, Regions)
        plan = plan_itinerary_v3(
            user_input=intent.destination,
            num_days=intent.days,
            interests=intent.interests,
            traveler_type=intent.traveler_type,
            pace=intent.pace
        )

        if "error" in plan:
            raise HTTPException(
                status_code=422,
                detail=plan,
            )

        # 4. LLM Enhancement Layer (AI Descriptions)
        enriched_days = []
        for day in plan.get("days", []):
            try:
                # Synchronous-feeling enhancement for this day
                enhanced_day = ENHANCER.enhance_day(
                    day=day,
                    destination=plan["destination"],
                    traveler_type=intent.traveler_type,
                    interests=intent.interests
                )
                enriched_days.append(enhanced_day)
            except Exception as e:
                logger.warning(f"AI Enhancement failed for day {day.get('day_number')}: {e}")
                enriched_days.append(day)
        
        plan["days"] = enriched_days
        itinerary = plan

    # ── REDESIGN / REPLACE modes — existing engine ───────────────
    elif intent.mode == "redesign_day" and intent.current_itinerary:
        vr = VectorRetrieval()
        pois = vr.retrieve_relevant_pois(
            city_name=intent.destination,
            interests=intent.interests,
            traveler_type=intent.traveler_type,
            limit=max(intent.days * 12, 40),
        )
        restaurants = vr.get_restaurants_for_city(intent.destination, limit=intent.days * 4)
        scored_pois = score_pois(pois, intent.traveler_type)
        itinerary = redesign_engine.redesign_day(
            intent.current_itinerary, intent.target_day,
            scored_pois, restaurants, intent.pace,
            intent.instruction, intent.traveler_type
        )

    elif intent.mode == "replace_block" and intent.current_itinerary:
        vr = VectorRetrieval()
        pois = vr.retrieve_relevant_pois(
            city_name=intent.destination,
            interests=intent.interests,
            traveler_type=intent.traveler_type,
            limit=40,
        )
        restaurants = vr.get_restaurants_for_city(intent.destination, limit=intent.days * 4)
        scored_pois = score_pois(pois, intent.traveler_type)
        itinerary = redesign_engine.replace_block(
            intent.current_itinerary, intent.target_day,
            intent.replace_start, intent.replace_end,
            scored_pois, restaurants
        )

    elif intent.mode == "theme_override" and intent.current_itinerary:
        vr = VectorRetrieval()
        pois = vr.retrieve_relevant_pois(
            city_name=intent.destination,
            interests=intent.interests,
            traveler_type=intent.traveler_type,
            limit=40,
        )
        restaurants = vr.get_restaurants_for_city(intent.destination, limit=intent.days * 4)
        scored_pois = score_pois(pois, intent.traveler_type)
        itinerary = redesign_engine.theme_override(
            intent.current_itinerary, intent.target_day,
            intent.instruction or "", scored_pois, restaurants,
            intent.pace, intent.traveler_type
        )

    else:
        vr = VectorRetrieval()
        pois = vr.retrieve_relevant_pois(
            city_name=intent.destination,
            interests=intent.interests,
            traveler_type=intent.traveler_type,
            limit=max(intent.days * 12, 40),
        )
        restaurants = vr.get_restaurants_for_city(intent.destination, limit=intent.days * 4)
        scored_pois = score_pois(pois, intent.traveler_type)
        anchors_reserved, regular_pois = split_anchors(scored_pois, intent.days, used_anchor_ids=set())
        anchor_assignment = assign_anchors_to_days(anchors_reserved, intent.days)
        clusters = cluster_pois(regular_pois, num_clusters=intent.days)
        clusters = [sort_cluster_by_proximity(c) for c in clusters]
        days = build_all_days(
            clusters, restaurants, intent.days, intent.pace,
            anchor_assignment=anchor_assignment
        )
        itinerary = _build_response(intent, days)

    backend_ms = round((time.time() - start_time) * 1000)
    itinerary["_backend_ms"] = backend_ms

    # NOTE: For strict deterministic B2B output, we do not modify the
    # schedule with LLM on this endpoint; descriptions can be added by
    # a separate read-only enhancement layer if needed.
    return itinerary


@app.post("/v2/itinerary/redesign-day/{day_num}")
def v2_redesign_day(day_num: int, req: V2Request):
    """Redesign a specific day."""
    req.mode = "redesign_day"
    if req.modification is None:
        req.modification = {}
    req.modification["target_day"] = day_num
    return v2_generate(req)


@app.post("/v2/itinerary/replace-block/{day_num}")
def v2_replace_block(day_num: int, req: V2Request):
    """Replace a specific time block."""
    req.mode = "replace_block"
    if req.modification is None:
        req.modification = {}
    req.modification["target_day"] = day_num
    return v2_generate(req)


def _build_response(intent, days: list) -> dict:
    """Build the standard itinerary response dict."""
    theme = " & ".join(intent.interests[:2]).title() if intent.interests else "Exploration"
    theme += f" in {intent.destination}"

    return {
        "version": intent.version,
        "destination": intent.destination,
        "summary": {
            "trip_theme": theme,
            "traveler_type": intent.traveler_type,
            "pace": intent.pace,
            "total_days": intent.days,
            "interests": intent.interests,
        },
        "days": days,
        "global_suggestions": [
            f"Try local street food in {intent.destination}",
            "Book heritage walks in advance",
            "Check weather before outdoor activities",
        ],
    }


# ═══════════════════════════════════════════════════════════════
# V3 — FRONTEND-COMPATIBLE API (for travel-planner-pro.jsx)
# ═══════════════════════════════════════════════════════════════

from engine.response_adapter import adapt_itinerary
try:
    from engine.live_serp import build_serp_context
except Exception as e:
    logger.warning(f"Live SERP disabled at startup: {e}")

    async def build_serp_context(*args, **kwargs):
        return {"travel_tips": []}

# Map frontend traveler labels to backend types
_TRAVELER_MAP = {
    "solo": "solo", "couple": "couple",
    "family with kids": "family", "family": "family",
    "friend group": "friends", "friends": "friends",
}

# Map frontend pace labels to backend pacing
_PACE_MAP = {
    "slow & relaxed": "relaxed", "relaxed": "relaxed",
    "balanced": "moderate", "moderate": "moderate",
    "pack it all in!": "packed", "packed": "packed",
}

# Map frontend interest labels to backend interest tags
_INTEREST_MAP = {
    "🏛️ culture & art": "heritage", "culture & art": "heritage",
    "🍜 food & dining": "food", "food & dining": "food",
    "🌿 nature & outdoors": "nature", "nature & outdoors": "nature",
    "📜 history": "heritage", "history": "heritage",
    "🛍️ shopping": "shopping", "shopping": "shopping",
    "🌙 nightlife": "nightlife", "nightlife": "nightlife",
    "🧗 adventure": "adventure", "adventure": "adventure",
    "🤝 local life": "local", "local life": "local",
}


class V3Request(BaseModel):
    """Frontend-friendly request schema."""
    destination: str
    duration: int = 3
    dates: Optional[str] = None
    travelers: str = "Solo"
    budget: str = "Comfort ✨"
    pace: str = "Balanced"
    interests: str = ""  # comma-separated from chat


@app.post("/v3/itinerary")
async def v3_generate(req: V3Request):
    """
    Frontend-compatible endpoint.
    Pipeline: Discovery Engine (SERP+OSM) → Authority Scoring → Geo Scheduler → LLM Format
    Fallback: legacy v3 planner if discovery returns nothing
    """
    start_time = time.time()

    # 1. Map frontend fields → backend types
    traveler_type = _TRAVELER_MAP.get(req.travelers.lower().strip(), "solo")
    pace = _PACE_MAP.get(req.pace.lower().strip(), "moderate")
    raw_interests = [i.strip() for i in req.interests.split(",") if i.strip()]
    interests = [_INTEREST_MAP.get(i.lower(), i.lower()) for i in raw_interests]
    if not interests:
        interests = ["heritage", "nature"]

    # 2. Discovery Engine — SERP + OSM resolution (cached)
    from services.discovery_engine import discover_attractions, get_all_restaurants
    from services.scheduler import generate_schedule, InsufficientTourismDataError
    from services.llm_service import LLMFormattingService
    from services.itinerary_store import ItineraryStore

    try:
        attractions = await discover_attractions(req.destination, interests)
    except Exception as e:
        logger.warning(f"Discovery failed for {req.destination}: {e}")
        attractions = []

    # 3. Restaurants from DB only
    restaurants = get_all_restaurants(req.destination)

    # 4. Live SERP context for tips
    serp_context = await build_serp_context(req.destination)

    if attractions:
        # ── Tourism Intelligence Pipeline ──
        try:
            schedule = generate_schedule(
                city=req.destination,
                attractions=attractions,
                restaurants=restaurants,
                num_days=req.duration,
                interests=interests,
                travel_dates=req.dates or "",
            )
        except InsufficientTourismDataError as e:
            raise HTTPException(
                status_code=422,
                detail={"error": "INSUFFICIENT_DATA", "message": str(e)},
            )

        if "error" not in schedule:
            formatter = LLMFormattingService(use_llm=False)
            frontend_json = formatter.format_itinerary(
                schedule=schedule,
                traveler_type=traveler_type,
                interests=interests,
            )

            # Store for day-wise editing
            store = ItineraryStore()
            itin_id = store.save_itinerary(req.destination, schedule, frontend_json)
            frontend_json["itinerary_id"] = itin_id
            frontend_json["_backend_ms"] = round((time.time() - start_time) * 1000)
            frontend_json["_attractions_discovered"] = len(attractions)

            # Merge SERP tips
            if serp_context and serp_context.get("travel_tips"):
                frontend_json["tips"] = [
                    {"icon": t.get("icon", "💡"), "tip": t["tip"]}
                    for t in serp_context["travel_tips"][:4]
                ]

            return frontend_json

    # 5. Fallback: legacy v3 planner
    logger.info(f"Discovery returned no results for {req.destination}, using legacy planner")
    plan = plan_itinerary_v3(
        user_input=req.destination,
        num_days=req.duration,
        interests=interests,
        traveler_type=traveler_type,
        pace=pace,
    )

    if "error" in plan:
        raise HTTPException(status_code=422, detail=plan)

    # AI Enhancement Layer
    enriched_days = []
    for day in plan.get("days", []):
        try:
            enhanced = ENHANCER.enhance_day(
                day=day,
                destination=plan["destination"],
                traveler_type=traveler_type,
                interests=interests,
            )
            enriched_days.append(enhanced)
        except Exception as e:
            logger.warning(f"AI Enhancement failed for day {day.get('day_number')}: {e}")
            enriched_days.append(day)
    plan["days"] = enriched_days

    plan["_backend_ms"] = round((time.time() - start_time) * 1000)
    frontend_json = adapt_itinerary(plan, serp_context=serp_context)

    return frontend_json


class V3RedesignRequest(BaseModel):
    """Day-level editing from the frontend."""
    destination: str
    duration: int = 3
    travelers: str = "Solo"
    pace: str = "Balanced"
    interests: str = ""
    current_day: Dict[str, Any]
    instruction: str


@app.post("/v3/itinerary/redesign-day/{day_num}")
async def v3_redesign_day(day_num: int, req: V3RedesignRequest):
    """
    Regenerate a single day based on user instructions.
    Uses the LLM to refine the day while keeping deterministic constraints.
    """
    traveler_type = _TRAVELER_MAP.get(req.travelers.lower().strip(), "solo")
    pace = _PACE_MAP.get(req.pace.lower().strip(), "moderate")
    raw_interests = [i.strip() for i in req.interests.split(",") if i.strip()]
    interests = [_INTEREST_MAP.get(i.lower(), i.lower()) for i in raw_interests]
    if not interests:
        interests = ["heritage", "nature"]

    # Use the planner to generate a fresh day for this city
    from engine.planner import plan_itinerary
    from itinerary_engine import ItineraryEngine

    city = req.current_day.get("theme", "").split("—")[0].strip() or req.destination
    it_engine = ItineraryEngine()
    candidate_pois = it_engine.get_candidate_pois(city, limit=30, skip_freshness=True)
    candidate_restaurants = it_engine.get_candidate_restaurants(city, limit=10)

    # Generate a single-day plan
    single_plan = plan_itinerary(
        destination=city,
        candidate_pois=candidate_pois,
        candidate_restaurants=candidate_restaurants,
        num_days=1,
        interests=interests,
        traveler_type=traveler_type,
        pace=pace,
    )

    if "error" in single_plan or not single_plan.get("days"):
        raise HTTPException(status_code=422, detail={"error": "Could not regenerate day"})

    new_day_raw = single_plan["days"][0]
    new_day_raw["day_number"] = day_num
    new_day_raw["city"] = city

    # Enhance with LLM
    try:
        new_day_raw = ENHANCER.enhance_day(
            day=new_day_raw,
            destination=req.destination,
            traveler_type=traveler_type,
            interests=interests,
        )
    except Exception:
        pass

    # Adapt to frontend format
    from engine.response_adapter import _map_category, _format_time_12h, _calc_duration, _fetch_poi_details, _derive_theme

    all_pids = [b.get("poi_id") for b in new_day_raw.get("schedule", []) if b.get("poi_id")]
    poi_details = _fetch_poi_details(all_pids)

    activities = []
    for block in new_day_raw.get("schedule", []):
        pid = block.get("poi_id")
        detail = poi_details.get(pid, {}) if pid else {}
        desc = block.get("description", "")
        if not desc and detail.get("wikipedia_summary"):
            desc = detail["wikipedia_summary"][:200].rstrip(".") + "."
        if not desc:
            desc = f"A must-visit destination in {city}."

        activities.append({
            "time": _format_time_12h(block.get("start_time", "08:00")),
            "duration": _calc_duration(block.get("start_time", "08:00"), block.get("end_time", "09:00")),
            "name": block.get("activity_name", "Activity"),
            "description": desc,
            "location": detail.get("city_name", city),
            "category": _map_category(block.get("category", "sightseeing")),
            "cost": "Free" if not block.get("is_meal") else "$$",
            "tip": block.get("tip", ""),
            "poi_id": pid,
        })

    theme = _derive_theme(activities)

    return {
        "day": day_num,
        "title": f"Day {day_num}: {theme}",
        "theme": f"{city} — {theme}",
        "activities": activities,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

