"""
Schema Migration — Confidence Scoring & Itinerary Storage

Adds:
  - confidence_score, source, last_verified to pois and restaurants
  - itineraries table for storing generated itineraries (day-wise editing)

Backfill logic:
  - wikipedia_verified=1 → confidence_score=80, source='wikipedia'
  - serp_verified=1       → confidence_score=75, source='serp'
  - foursquare data       → confidence_score=80, source='foursquare'
  - everything else       → confidence_score=50, source='legacy'
"""

import sqlite3
import os
import sys
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "hospitality_dataset.db")


def _column_exists(cursor, table: str, column: str) -> bool:
    cursor.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())


def _table_exists(cursor, table: str) -> bool:
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,))
    return cursor.fetchone() is not None


def run_migration(db_path: str = DB_PATH):
    conn = sqlite3.connect(db_path)
    cur = conn.cursor()

    now = datetime.utcnow().isoformat()

    # ── 1. Add columns to pois ──────────────────────────────────
    for col, default in [
        ("confidence_score", "0"),
        ("source", "'legacy'"),
        ("last_verified", "NULL"),
    ]:
        if not _column_exists(cur, "pois", col):
            col_type = "INTEGER" if col == "confidence_score" else "TEXT" if col == "source" else "TIMESTAMP"
            cur.execute(f"ALTER TABLE pois ADD COLUMN {col} {col_type} DEFAULT {default}")
            print(f"  ✅ Added pois.{col}")
        else:
            print(f"  ⏭️  pois.{col} already exists")

    # ── 2. Add columns to restaurants ───────────────────────────
    if _table_exists(cur, "restaurants"):
        for col, default in [
            ("confidence_score", "0"),
            ("source", "'legacy'"),
            ("last_verified", "NULL"),
        ]:
            if not _column_exists(cur, "restaurants", col):
                col_type = "INTEGER" if col == "confidence_score" else "TEXT" if col == "source" else "TIMESTAMP"
                cur.execute(f"ALTER TABLE restaurants ADD COLUMN {col} {col_type} DEFAULT {default}")
                print(f"  ✅ Added restaurants.{col}")
            else:
                print(f"  ⏭️  restaurants.{col} already exists")

    # ── 3. Create itineraries table ─────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS itineraries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            city TEXT NOT NULL,
            raw_schedule_json TEXT,
            formatted_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    print("  ✅ itineraries table ensured")

    conn.commit()

    # ── 4. Backfill confidence scores ───────────────────────────
    print("\n  Backfilling confidence scores...")

    # Wikipedia-verified POIs → 80
    cur.execute("""
        UPDATE pois SET confidence_score = 80, source = 'wikipedia', last_verified = ?
        WHERE wikipedia_verified = 1 AND (confidence_score IS NULL OR confidence_score < 80)
    """, (now,))
    wiki_count = cur.rowcount
    print(f"    wikipedia_verified → 80: {wiki_count} rows")

    # SERP-verified POIs → 75 (only if not already higher)
    cur.execute("""
        UPDATE pois SET confidence_score = 75, source = 'serp', last_verified = ?
        WHERE serp_verified = 1 AND (confidence_score IS NULL OR confidence_score < 75)
    """, (now,))
    serp_count = cur.rowcount
    print(f"    serp_verified → 75: {serp_count} rows")

    # Everything else still at 0 → legacy 50
    cur.execute("""
        UPDATE pois SET confidence_score = 50, source = 'legacy', last_verified = ?
        WHERE confidence_score = 0 OR confidence_score IS NULL
    """, (now,))
    legacy_count = cur.rowcount
    print(f"    legacy fallback → 50: {legacy_count} rows")

    # Restaurants: default to 50 if not set
    if _table_exists(cur, "restaurants"):
        cur.execute("""
            UPDATE restaurants SET confidence_score = 50, source = 'legacy', last_verified = ?
            WHERE confidence_score = 0 OR confidence_score IS NULL
        """, (now,))
        rest_count = cur.rowcount
        print(f"    restaurants legacy → 50: {rest_count} rows")

    conn.commit()
    conn.close()
    print("\n✅ Migration complete!")


if __name__ == "__main__":
    print(f"Running migration on: {DB_PATH}")
    run_migration()
