# ═══════════════════════════════════════════════════════════════
# Vector Retrieval — Semantic search using numpy (SQLite fallback)
# For PostgreSQL: replace with pgvector <=> operator
# ═══════════════════════════════════════════════════════════════

import sqlite3
import json
import numpy as np
from typing import List, Dict, Any, Optional
from functools import lru_cache
from engine.curated_restaurants import get_curated_restaurants

# ── Categories permanently blocked from itineraries ────────────
BLOCKED_CATEGORIES = {
    "cinema", "movie theater", "movie theatre", "multiplex",
    "film", "drive-in theater", "drive-in theatre",
    "video arcade", "amusement arcade",
}

try:
    from sentence_transformers import SentenceTransformer
    _HAS_SENTENCE_TRANSFORMERS = True
except ImportError:
    _HAS_SENTENCE_TRANSFORMERS = False

from engine.config import EMBEDDING_MODEL, TOP_K_RETRIEVAL


_SHARED_MODEL = None

class VectorRetrieval:
    def __init__(self, db_path: str = "hospitality_dataset.db"):
        self.db_path = db_path

    @property
    def model(self):
        """Lazy-load shared sentence transformer model with GPU support."""
        global _SHARED_MODEL
        if _SHARED_MODEL is None and _HAS_SENTENCE_TRANSFORMERS:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"
            import logging
            logger = logging.getLogger("engine.vector_retrieval")
            logger.info(f"LOADING MODEL ON DEVICE: {device}")
            _SHARED_MODEL = SentenceTransformer(EMBEDDING_MODEL, device=device)
            if device == "cuda":
                _SHARED_MODEL = _SHARED_MODEL.to("cuda")
        return _SHARED_MODEL

    def embed_text(self, text: str) -> Optional[np.ndarray]:
        """Embed a text string into a vector."""
        if self.model is None:
            return None
        vec = self.model.encode(text, normalize_embeddings=True)
        return np.array(vec, dtype=np.float32)

    def embed_interests(self, interests: List[str], traveler_type: str = "") -> Optional[np.ndarray]:
        """Combine interests into a single query embedding."""
        if not interests and not traveler_type:
            return None
        query = f"{traveler_type} travel: {', '.join(interests)}"
        return self.embed_text(query)

    def get_pois_for_city(self, city_name: str, limit: int = TOP_K_RETRIEVAL) -> List[Dict[str, Any]]:
        """
        Fetch all POIs for a city from SQLite using hybrid retrieval:
        1. Exact city_name match.
        2. 20km Bounding Box match (to catch landmarks with inconsistent tags).
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        # Try to get city center for geo-fallback
        cursor.execute("SELECT lat, lon FROM cities WHERE name = ? COLLATE NOCASE", (city_name,))
        city_res = cursor.fetchone()
        
        hybrid_query = """
            SELECT
                rowid AS id,
                name,
                category,
                lat,
                lon,
                tags,
                wikipedia_verified,
                wikipedia_pageviews,
                landmark_score,
                visit_duration_mins
            FROM pois
            WHERE city_name = ? COLLATE NOCASE
        """
        params = [city_name]

        if city_res and city_res["lat"] and city_res["lon"]:
            clat, clon = float(city_res["lat"]), float(city_res["lon"])
            # ~20km bounding box is approx +/- 0.18 degrees
            hybrid_query += """
                OR (lat BETWEEN ? AND ? AND lon BETWEEN ? AND ?)
            """
            params.extend([clat - 0.18, clat + 0.18, clon - 0.18, clon + 0.18])

        # Limit is increased for the planner to have a rich candidate pool
        # before Step 1 (Anchor Selection) and Step 2 (Whitelist)
        fetch_limit = max(limit * 5, 500)
        hybrid_query += " LIMIT ?"
        params.append(fetch_limit)

        cursor.execute(hybrid_query, tuple(params))
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        return rows

    def get_restaurants_for_city(self, city_name: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        Fetch restaurants for a city.
        Strategy: curated first (trusted, covers 40+ cities), then supplement
        with DB rows by name dedup. Curated entries have negative IDs.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("""
            SELECT rowid AS id, name, cuisine, category, lat, lon
            FROM restaurants
            WHERE city_name = ? COLLATE NOCASE
            LIMIT ?
        """, (city_name, limit))
        db_rows = [dict(r) for r in cursor.fetchall()]
        conn.close()

        curated = get_curated_restaurants(city_name)

        # Merge: curated first, then DB rows not seen by name
        seen_names: set = set()
        merged: List[Dict[str, Any]] = []
        for r in curated + db_rows:
            name_key = (r.get("name") or "").strip().lower()
            if name_key and name_key not in seen_names:
                seen_names.add(name_key)
                merged.append(r)

        # Return merged or fall back to db_rows if nothing
        return merged[:limit] if merged else db_rows[:limit]

    def retrieve_relevant_pois(
        self,
        city_name: str,
        interests: List[str],
        traveler_type: str = "solo",
        limit: int = TOP_K_RETRIEVAL,
        exclude_ids: List[int] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve top-K semantically relevant POIs for the given interests.
        Falls back to popularity-based retrieval if no embeddings available.
        """
        exclude_ids = set(exclude_ids or [])
        all_pois = self.get_pois_for_city(city_name, limit=200)

        # Filter out excluded IDs and blocked categories
        all_pois = [
            p for p in all_pois
            if p["id"] not in exclude_ids
            and (p.get("category") or "").strip().lower() not in BLOCKED_CATEGORIES
        ]

        # ── DEDUPLICATE BY NAME ─────────────────────────────────
        # Same place may have multiple DB rows; keep highest-ID version
        seen_names = {}
        for p in all_pois:
            key = p["name"].strip().lower()
            if key not in seen_names:
                seen_names[key] = p
        all_pois = list(seen_names.values())

        if not all_pois:
            return []

        # Try semantic ranking
        query_vec = self.embed_interests(interests, traveler_type)
        if query_vec is not None:
            poi_texts = []
            for p in all_pois:
                tags = self._parse_tags(p.get("tags"))
                text = f"{p['name']} {p.get('category', '')} {' '.join(tags)}"
                poi_texts.append(text)

            poi_vecs = self.model.encode(poi_texts, normalize_embeddings=True)
            similarities = np.dot(poi_vecs, query_vec)

            for i, p in enumerate(all_pois):
                p["semantic_similarity"] = float(similarities[i])

            all_pois.sort(key=lambda p: p["semantic_similarity"], reverse=True)
        else:
            # Fallback: keyword + interest matching
            interest_set = set(w.lower() for i in interests for w in i.split())
            for p in all_pois:
                tags = self._parse_tags(p.get("tags"))
                text = f"{p['name']} {p.get('category', '')} {' '.join(tags)}".lower()
                matches = sum(1 for w in interest_set if w in text)
                p["semantic_similarity"] = matches / max(len(interest_set), 1)

            all_pois.sort(key=lambda p: p["semantic_similarity"], reverse=True)

        return all_pois[:limit]

    @staticmethod
    def _parse_tags(tags) -> List[str]:
        if not tags:
            return []
        if isinstance(tags, str):
            try:
                parsed = json.loads(tags)
                if isinstance(parsed, list):
                    return [str(t) for t in parsed]
                if isinstance(parsed, dict):
                    return list(parsed.keys())
            except (json.JSONDecodeError, TypeError):
                return [t.strip() for t in tags.split(",") if t.strip()]
        if isinstance(tags, list):
            return [str(t) for t in tags]
        return []

    def batch_match(self, query_texts: List[str], candidate_texts: List[str], threshold: float = 0.85) -> List[dict]:
        """
        Ultra-fast semantic matching using GPU-accelerated matrix multiplication.
        Returns a list of best matches for each query.
        """
        if not self.model or not query_texts or not candidate_texts:
            return []

        # Batch encode both sets
        query_vecs = self.model.encode(query_texts, normalize_embeddings=True, convert_to_numpy=True)
        cand_vecs = self.model.encode(candidate_texts, normalize_embeddings=True, convert_to_numpy=True)

        # Matrix similarity (N, D) x (D, M) -> (N, M)
        sim_matrix = np.dot(query_vecs, cand_vecs.T)

        results = []
        for i, query in enumerate(query_texts):
            best_idx = np.argmax(sim_matrix[i])
            results.append({
                "query": query,
                "best_match_idx": int(best_idx),
                "score": float(sim_matrix[i][best_idx])
            })
        return results
