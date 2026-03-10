-- PostgreSQL + PostGIS Schema for Travel AI Production
-- Usage: psql -d travel_ai -f schema.sql

-- 1. Enable Extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "postgis";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";

-- 2. Cities Table
CREATE TABLE IF NOT EXISTS cities (
    id SERIAL PRIMARY KEY,
    name TEXT NOT NULL,
    country_code CHAR(2),
    lat DOUBLE PRECISION,
    lon DOUBLE PRECISION,
    geom GEOMETRY(Point, 4326),
    status TEXT DEFAULT 'ACTIVE',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 3. Ingestion Management Table
CREATE TABLE IF NOT EXISTS enrichment_tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    city_id INTEGER REFERENCES cities(id),
    status TEXT CHECK (status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')),
    last_error TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 4. Unified POI Table (Optimized for Foursquare Enrichment)
CREATE TABLE IF NOT EXISTS pois (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    foursquare_id TEXT UNIQUE,
    city_id INTEGER REFERENCES cities(id),
    name TEXT NOT NULL,
    category TEXT, --sightseeing, recreation, history, dining
    geom GEOMETRY(Point, 4326),
    rating FLOAT4,
    popularity FLOAT4,
    visit_duration_mins INTEGER DEFAULT 60,
    tags JSONB,
    source TEXT DEFAULT 'foursquare',
    last_enriched_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 5. Indexes for Performance
CREATE INDEX IF NOT EXISTS idx_pois_geom ON pois USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_pois_city_cat ON pois(city_id, category);
CREATE INDEX IF NOT EXISTS idx_pois_name_trgm ON pois USING gin (name gin_trgm_ops);
