import os
from sqlalchemy import Column, Integer, String, Float, ForeignKey, JSON, Index, DateTime
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime

Base = declarative_base()

# Conditional Geometry import for SQLite compatibility
try:
    from geoalchemy2 import Geometry
    USE_GEO = True
except ImportError:
    USE_GEO = False

class City(Base):
    __tablename__ = "cities"
    
    name = Column(String, primary_key=True, index=True)
    lat = Column(Float)
    lon = Column(Float)
    status = Column(String, default="pending")
    last_updated = Column(DateTime, default=datetime.utcnow)
    
    # We use name as the join key in the enriched dataset
    pois = relationship("POI", back_populates="city")
    restaurants = relationship("Restaurant", back_populates="city")
    hotels = relationship("Hotel", back_populates="city")

class POI(Base):
    __tablename__ = "pois"
    
    id = Column(Integer, primary_key=True, index=True)
    city_name = Column(String, ForeignKey("cities.name"))
    name = Column(String, index=True)
    category = Column(String)
    lat = Column(Float)
    lon = Column(Float)
    tags = Column(String) # JSON string
    wikipedia_verified = Column(Integer, default=0)
    wikipedia_summary = Column(String)
    wikipedia_pageviews = Column(Integer)
    serp_verified = Column(Integer, default=0)
    landmark_score = Column(Float, default=0.0)
    
    city = relationship("City", back_populates="pois")

class Restaurant(Base):
    __tablename__ = "restaurants"
    
    id = Column(Integer, primary_key=True, index=True)
    city_name = Column(String, ForeignKey("cities.name"))
    name = Column(String)
    category = Column(String)
    cuisine = Column(String)
    lat = Column(Float)
    lon = Column(Float)
    
    city = relationship("City", back_populates="restaurants")
    
    city = relationship("City", back_populates="restaurants")

class Hotel(Base):
    __tablename__ = "hotels"
    
    id = Column(Integer, primary_key=True, index=True)
    city_name = Column(String, ForeignKey("cities.name"))
    name = Column(String)
    stars = Column(Integer)
    lat = Column(Float)
    lon = Column(Float)
    if USE_GEO and os.getenv("DATABASE_URL", "").startswith("postgres"):
        geom = Column(Geometry(geometry_type='POINT', srid=4326))
    else:
        geom = Column(String, nullable=True)
    
    city = relationship("City", back_populates="hotels")

class Itinerary(Base):
    __tablename__ = "itineraries"
    
    id = Column(Integer, primary_key=True, index=True)
    city_name = Column(String, ForeignKey("cities.name"))
    traveler_type = Column(String) # couple, family, friends, solo
    pacing = Column(String) # relaxed, moderate, intense
    version = Column(Integer, default=1)
    summary = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    days = relationship("DayBlock", back_populates="itinerary")

class DayBlock(Base):
    __tablename__ = "day_blocks"
    
    id = Column(Integer, primary_key=True, index=True)
    itinerary_id = Column(Integer, ForeignKey("itineraries.id"))
    day_number = Column(Integer)
    schedule = Column(JSON) # List of time slots with POIs
    meals = Column(JSON) # Lunch and Dinner details
    redesign_options = Column(JSON, nullable=True)
    
    itinerary = relationship("Itinerary", back_populates="days")
