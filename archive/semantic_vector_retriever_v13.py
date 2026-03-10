"""
V13.0 Semantic Vector Retriever
Real semantic embeddings using sentence-transformers.
"""

import os
import json
import time
import pickle
import hashlib
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import numpy as np

try:
    from sentence_transformers import SentenceTransformer
    from sklearn.metrics.pairwise import cosine_similarity
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    print("⚠️ sentence-transformers not available, using fallback")
    SENTENCE_TRANSFORMERS_AVAILABLE = False

class SemanticVectorRetriever:
    """
    Semantic vector retrieval system using real embeddings.
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", vector_dir: str = "data/vectors"):
        self.model_name = model_name
        self.vector_dir = vector_dir
        os.makedirs(vector_dir, exist_ok=True)
        
        # Initialize model
        if SENTENCE_TRANSFORMERS_AVAILABLE:
            print(f"🧠 Loading semantic model: {model_name}")
            self.model = SentenceTransformer(model_name)
            print(f"✅ Model loaded successfully")
        else:
            print("❌ Semantic model not available")
            self.model = None
        
        # Cache for loaded indices
        self.loaded_indices = {}
        
        # Query cache
        self.query_cache = {}
        self.cache_max_size = 100
    
    def _extract_poi_text(self, poi: Dict[str, Any]) -> str:
        """
        Extract rich text representation of POI for embedding.
        
        Args:
            poi: POI dictionary
            
        Returns:
            Rich text string for embedding
        """
        text_parts = []
        
        # Name (most important)
        name = poi.get("name", "").strip()
        if name:
            text_parts.append(name)
        
        # Category
        category = poi.get("category", "").strip()
        if category:
            text_parts.append(category)
        
        # Tags
        tags = poi.get("tags", {})
        if isinstance(tags, dict):
            for tag_value in tags.values():
                if isinstance(tag_value, str) and tag_value.strip():
                    text_parts.append(tag_value.strip())
        
        # Description
        description = poi.get("description", "").strip()
        if description:
            text_parts.append(description)
        
        # City context
        city = poi.get("city", "").strip()
        if city:
            text_parts.append(f"in {city}")
        
        # Combine all parts
        combined_text = " ".join(text_parts)
        
        # Example: "Eiffel Tower landmark paris viewpoint historic monument"
        return combined_text.lower()
    
    def _encode_texts(self, texts: List[str]) -> np.ndarray:
        """
        Encode texts to semantic vectors.
        
        Args:
            texts: List of text strings
            
        Returns:
            Array of embeddings
        """
        if not self.model:
            # Fallback: use simple hash-based vectors
            print("⚠️ Using fallback hash-based encoding")
            return self._fallback_encode(texts)
        
        try:
            print(f"🔢 Encoding {len(texts)} texts...")
            start_time = time.time()
            
            # Batch encode for efficiency
            embeddings = self.model.encode(texts, show_progress_bar=False)
            
            encode_time = time.time() - start_time
            print(f"✅ Encoding complete in {encode_time:.2f}s")
            
            return embeddings
        except Exception as e:
            print(f"❌ Encoding failed: {e}")
            return self._fallback_encode(texts)
    
    def _fallback_encode(self, texts: List[str]) -> np.ndarray:
        """
        Fallback encoding using simple hash vectors.
        
        Args:
            texts: List of text strings
            
        Returns:
            Array of fallback embeddings
        """
        print(f"🔄 Using fallback encoding for {len(texts)} texts")
        
        # Create simple hash-based vectors
        vectors = []
        for text in texts:
            # Create hash-based vector
            hash_obj = hashlib.md5(text.encode())
            hash_hex = hash_obj.hexdigest()
            
            # Convert to numeric vector
            vector = []
            for i in range(0, len(hash_hex), 2):
                hex_pair = hash_hex[i:i+2]
                value = int(hex_pair, 16) / 255.0  # Normalize to [0,1]
                vector.append(value)
            
            vectors.append(vector)
        
        # Pad to consistent length
        max_len = 384  # Standard embedding size
        padded_vectors = []
        for vector in vectors:
            if len(vector) < max_len:
                vector.extend([0.0] * (max_len - len(vector)))
            else:
                vector = vector[:max_len]
            padded_vectors.append(vector)
        
        return np.array(padded_vectors)
    
    def build_vector_index(self, city: str, pois: List[Dict[str, Any]]) -> None:
        """
        Build semantic vector index for a city.
        
        Args:
            city: City name
            pois: List of POIs
        """
        print(f"🏗️ Building semantic vector index for {city}...")
        start_time = time.time()
        
        # Extract POI texts
        poi_texts = [self._extract_poi_text(poi) for poi in pois]
        
        # Generate embeddings
        poi_vectors = self._encode_texts(poi_texts)
        
        # Create index data
        index_data = {
            "city": city,
            "model_name": self.model_name,
            "vectors": poi_vectors,
            "metadata": pois.copy(),
            "updated_at": datetime.now().isoformat(),
            "poi_count": len(pois)
        }
        
        # Save to disk
        vector_file = os.path.join(self.vector_dir, f"{city.lower()}_semantic.pkl")
        with open(vector_file, 'wb') as f:
            pickle.dump(index_data, f)
        
        build_time = time.time() - start_time
        print(f"✅ Vector index built in {build_time:.2f}s")
        print(f"  Vectors shape: {poi_vectors.shape}")
        print(f"  Saved to: {vector_file}")
    
    def load_vector_index(self, city: str) -> bool:
        """
        Load vector index for a city.
        
        Args:
            city: City name
            
        Returns:
            True if loaded successfully
        """
        vector_file = os.path.join(self.vector_dir, f"{city.lower()}_semantic.pkl")
        
        if not os.path.exists(vector_file):
            return False
        
        try:
            print(f"📁 Loading vector index for {city}...")
            with open(vector_file, 'rb') as f:
                index_data = pickle.load(f)
            
            self.loaded_indices[city] = index_data
            print(f"✅ Loaded {index_data['poi_count']} POIs for {city}")
            return True
        except Exception as e:
            print(f"❌ Failed to load vector index: {e}")
            return False
    
    def semantic_search(
        self, 
        city: str, 
        query: str, 
        top_k: int = 30, 
        min_similarity: float = 0.1
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search for POIs.
        
        Args:
            city: City name
            query: Search query
            top_k: Number of results to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of POIs with similarity scores
        """
        # Check cache first
        cache_key = f"{city}_{query}_{top_k}_{min_similarity}"
        if cache_key in self.query_cache:
            print(f"🎯 Using cached query results for: {query}")
            return self.query_cache[cache_key]
        
        # Load index if not available
        if city not in self.loaded_indices:
            if not self.load_vector_index(city):
                print(f"❌ No vector index available for {city}")
                return []
        
        index_data = self.loaded_indices[city]
        
        # Encode query
        query_vector = self._encode_texts([query])[0]
        
        # Calculate similarities
        similarities = cosine_similarity(
            query_vector.reshape(1, -1), 
            index_data["vectors"]
        )[0]
        
        # Get top results
        top_indices = np.argsort(similarities)[::-1][:top_k]
        top_similarities = similarities[top_indices]
        
        # Filter and format results
        results = []
        for idx, similarity in zip(top_indices, top_similarities):
            if similarity >= min_similarity:
                poi = index_data["metadata"][idx].copy()
                poi["similarity_score"] = float(similarity)
                poi["rank"] = len(results) + 1
                results.append(poi)
        
        # Cache results
        if len(self.query_cache) >= self.cache_max_size:
            # Remove oldest entry
            oldest_key = next(iter(self.query_cache))
            del self.query_cache[oldest_key]
        
        self.query_cache[cache_key] = results
        
        search_time = time.time()
        print(f"🔍 Semantic search: {query} → {len(results)} results")
        
        return results
    
    def get_index_stats(self, city: str) -> Dict[str, Any]:
        """
        Get statistics about a city's vector index.
        
        Args:
            city: City name
            
        Returns:
            Index statistics
        """
        if city not in self.loaded_indices:
            return {"status": "not_loaded"}
        
        index_data = self.loaded_indices[city]
        return {
            "status": "loaded",
            "city": index_data["city"],
            "model_name": index_data["model_name"],
            "poi_count": index_data["poi_count"],
            "vector_dimensions": index_data["vectors"].shape,
            "updated_at": index_data["updated_at"]
        }

# Global retriever instance
_semantic_retriever = SemanticVectorRetriever()

# Global functions for easy import
def build_semantic_index(city: str, pois: List[Dict[str, Any]]) -> None:
    """Build semantic vector index for a city."""
    _semantic_retriever.build_vector_index(city, pois)

def load_semantic_index(city: str) -> bool:
    """Load semantic vector index for a city."""
    return _semantic_retriever.load_vector_index(city)

def semantic_search_pois(city: str, query: str, top_k: int = 30, min_similarity: float = 0.1) -> List[Dict[str, Any]]:
    """Perform semantic search for POIs."""
    return _semantic_retriever.semantic_search(city, query, top_k, min_similarity)

def get_semantic_index_stats(city: str) -> Dict[str, Any]:
    """Get semantic index statistics."""
    return _semantic_retriever.get_index_stats(city)
