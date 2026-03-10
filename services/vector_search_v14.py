"""
V14 Vector Search — Semantic POI search using sentence-transformers + FAISS.

Pipeline stage 3: VECTOR_SEARCH_COMPLETE

Graceful fallback: keyword matching if model/FAISS unavailable.
"""

import logging
import numpy as np
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

# Lazy-loaded globals
_model = None
_index = None
_indexed_pois: List[Dict] = []
_embeddings: Optional[np.ndarray] = None

# Try to load sentence-transformers and faiss
_HAS_TRANSFORMERS = False
_HAS_FAISS = False

try:
    from sentence_transformers import SentenceTransformer
    _HAS_TRANSFORMERS = True
except ImportError:
    logger.warning("[VECTOR_SEARCH] sentence-transformers not installed, using keyword fallback")

try:
    import faiss
    _HAS_FAISS = True
except ImportError:
    logger.warning("[VECTOR_SEARCH] faiss-cpu not installed, using numpy fallback")


def _get_model():
    """Lazy-load the sentence transformer model."""
    global _model
    if _model is None and _HAS_TRANSFORMERS:
        try:
            logger.info("[VECTOR_SEARCH] Loading all-MiniLM-L6-v2 model...")
            _model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("[VECTOR_SEARCH] Model loaded successfully")
        except Exception as e:
            logger.error(f"[VECTOR_SEARCH] Failed to load model: {e}")
    return _model


def _poi_to_text(poi: Dict) -> str:
    """Convert a POI dict to a searchable text string with enriched context."""
    name = poi.get("name", "")
    category = poi.get("category", "")
    tags = poi.get("osm_tags", {})
    extra = " ".join(str(v) for v in tags.values() if v)
    # Include Wikipedia title and description for richer embeddings
    wiki = tags.get("wikipedia", "")
    desc = poi.get("description", "")
    return f"{name} {category} {extra} {wiki} {desc}".strip()


def load_index_from_disk(city_name: str) -> bool:
    """
    Instantly load POIs and precomputed embeddings from a .pkl file.
    Rebuilds the FAISS index in memory to bypass model.encode().
    """
    global _index, _indexed_pois, _embeddings
    
    import pickle
    from pathlib import Path
    
    index_path = Path(f"data/city_index/{city_name}.pkl")
    if not index_path.exists():
        return False
        
    try:
        with open(index_path, "rb") as f:
            data = pickle.load(f)
            
        _indexed_pois = data.get("pois", [])
        _embeddings = data.get("embeddings", None)
        
        if not _indexed_pois or _embeddings is None:
            return False
            
        if _HAS_FAISS:
            dim = _embeddings.shape[1]
            _index = faiss.IndexFlatIP(dim)
            _index.add(_embeddings.astype(np.float32))
            logger.info(f"[VECTOR_SEARCH] Precomputed FAISS loaded for '{city_name}' ({len(_indexed_pois)} POIs)")
        else:
            logger.info(f"[VECTOR_SEARCH] Precomputed Numpy loaded for '{city_name}'")
            
        return True
    except Exception as e:
        logger.error(f"[VECTOR_SEARCH] Failed to load index from disk: {e}")
        return False


def build_vector_index(pois: List[Dict]) -> bool:
    """
    Build a vector index from a list of POIs.

    Args:
        pois: List of POI dicts with at least {name, category}

    Returns:
        True if index built successfully, False if using fallback
    """
    global _index, _indexed_pois, _embeddings

    _indexed_pois = pois

    if not pois:
        logger.warning("[VECTOR_SEARCH] No POIs to index")
        return False

    model = _get_model()
    if model is None:
        logger.info("[VECTOR_SEARCH] Using keyword fallback (no model)")
        return False

    try:
        texts = [_poi_to_text(p) for p in pois]
        _embeddings = model.encode(texts, show_progress_bar=False, normalize_embeddings=True)

        if _HAS_FAISS:
            dim = _embeddings.shape[1]
            _index = faiss.IndexFlatIP(dim)  # Inner product (cosine with normalized vectors)
            _index.add(_embeddings.astype(np.float32))
            logger.info(f"[VECTOR_SEARCH] FAISS index built with {len(pois)} vectors (dim={dim})")
        else:
            logger.info(f"[VECTOR_SEARCH] Numpy index built with {len(pois)} vectors")

        return True

    except Exception as e:
        logger.error(f"[VECTOR_SEARCH] Failed to build index: {e}")
        return False


def search_pois(
    query: str,
    top_k: int = 20,
) -> List[Dict[str, Any]]:
    """
    Search for POIs matching a query string.

    Args:
        query: Search query (e.g., "couple adventure culture")
        top_k: Number of results to return

    Returns:
        List of POI dicts sorted by relevance, each with added 'semantic_score'
    """
    if not _indexed_pois:
        logger.warning("[VECTOR_SEARCH] No index available")
        return []

    model = _get_model()

    # Semantic search path
    if model is not None and _embeddings is not None:
        try:
            query_vec = model.encode([query], normalize_embeddings=True).astype(np.float32)

            if _HAS_FAISS and _index is not None:
                scores, indices = _index.search(query_vec, min(top_k, len(_indexed_pois)))
                results = []
                for score, idx in zip(scores[0], indices[0]):
                    if idx < 0 or idx >= len(_indexed_pois):
                        continue
                    poi = _indexed_pois[idx].copy()
                    poi["semantic_score"] = float(score)
                    results.append(poi)
            else:
                # Numpy fallback
                similarities = np.dot(_embeddings, query_vec.T).flatten()
                top_indices = np.argsort(similarities)[::-1][:top_k]
                results = []
                for idx in top_indices:
                    poi = _indexed_pois[idx].copy()
                    poi["semantic_score"] = float(similarities[idx])
                    results.append(poi)

            logger.info(f"[VECTOR_SEARCH_COMPLETE] {len(results)} results for query '{query}'")
            return results

        except Exception as e:
            logger.error(f"[VECTOR_SEARCH] Semantic search failed: {e}")

    # Keyword fallback
    return _keyword_search(query, top_k)


def _keyword_search(query: str, top_k: int = 20) -> List[Dict[str, Any]]:
    """Simple keyword matching fallback when no ML model is available."""
    query_words = set(query.lower().split())
    scored = []

    for poi in _indexed_pois:
        text = _poi_to_text(poi).lower()
        # Count matching words
        matches = sum(1 for w in query_words if w in text)
        if matches > 0 or not query_words:
            poi_copy = poi.copy()
            poi_copy["semantic_score"] = matches / max(len(query_words), 1)
            scored.append(poi_copy)

    scored.sort(key=lambda x: -x["semantic_score"])

    # If no keyword matches, return all POIs with 0 score
    if not scored:
        scored = [dict(p, semantic_score=0.0) for p in _indexed_pois]

    results = scored[:top_k]
    logger.info(f"[VECTOR_SEARCH_COMPLETE] {len(results)} results (keyword fallback) for '{query}'")
    return results


def get_query_embedding(query: str) -> Optional[np.ndarray]:
    """Get the embedding vector for a query string."""
    model = _get_model()
    if model is None:
        return None
    try:
        return model.encode([query], normalize_embeddings=True).astype(np.float32)[0]
    except Exception:
        return None
