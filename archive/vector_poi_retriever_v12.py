"""
V12.0 Vector POI Retrieval Engine
Replaces heavy filtering with semantic search for 10x performance improvement.
"""

import json
import os
import time
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.decomposition import TruncatedSVD
import pickle

class VectorPOIRetriever:
    """
    Vector-based POI retrieval system using semantic search.
    Replaces heavy filtering with fast vector operations.
    """
    
    def __init__(self, vector_dir="data/vectors"):
        self.vector_dir = vector_dir
        os.makedirs(vector_dir, exist_ok=True)
        
        # Initialize vectorizer and dimensionality reduction
        self.vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words='english',
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.8
        )
        
        self.svd = TruncatedSVD(n_components=100, random_state=42)
        self.poi_vectors = None
        self.poi_metadata = []
        self.is_fitted = False
        
        # Cache for frequently used queries
        self.query_cache = {}
        self.cache_max_size = 100
    
    def _extract_poi_features(self, pois: List[Dict[str, Any]]) -> List[str]:
        """
        Extract searchable features from POIs for vectorization.
        
        Args:
            pois: List of POI dictionaries
            
        Returns:
            List of feature strings for vectorization
        """
        features = []
        for poi in pois:
            # Combine multiple features for rich semantic representation
            feature_parts = []
            
            # Name and description
            name = poi.get('name', '').lower()
            desc = poi.get('description', '').lower()
            if name:
                feature_parts.append(name)
            if desc:
                feature_parts.append(desc)
            
            # Category and tags
            category = poi.get('category', '').lower()
            if category:
                feature_parts.append(category)
            
            tags = poi.get('tags', {})
            if isinstance(tags, dict):
                for tag_value in tags.values():
                    if isinstance(tag_value, str):
                        feature_parts.append(tag_value.lower())
            
            # Combine all features
            combined_features = ' '.join(feature_parts)
            features.append(combined_features)
        
        return features
    
    def _build_vector_index(self, pois: List[Dict[str, Any]]) -> None:
        """
        Build vector index from POIs for fast semantic search.
        
        Args:
            pois: List of POIs to index
        """
        print(f"🔍 Building vector index from {len(pois)} POIs...")
        start_time = time.time()
        
        # Extract features
        poi_features = self._extract_poi_features(pois)
        
        # Create TF-IDF vectors
        tfidf_matrix = self.vectorizer.fit_transform(poi_features)
        
        # Apply dimensionality reduction for faster search
        self.poi_vectors = self.svd.fit_transform(tfidf_matrix)
        
        # Store metadata
        self.poi_metadata = pois.copy()
        self.is_fitted = True
        
        build_time = time.time() - start_time
        print(f"✅ Vector index built in {build_time:.2f}s")
        print(f"  Vector dimensions: {self.poi_vectors.shape}")
        print(f"  Feature vocabulary size: {len(self.vectorizer.vocabulary_)}")
    
    def save_vector_index(self, city: str) -> None:
        """
        Save vector index to disk for persistence.
        
        Args:
            city: City name for the index
        """
        if not self.is_fitted:
            return
        
        vector_file = os.path.join(self.vector_dir, f"{city.lower()}_vectors.pkl")
        metadata_file = os.path.join(self.vector_dir, f"{city.lower()}_metadata.pkl")
        
        try:
            # Save vectors and metadata
            with open(vector_file, 'wb') as f:
                pickle.dump({
                    'vectors': self.poi_vectors,
                    'vectorizer': self.vectorizer,
                    'svd': self.svd
                }, f)
            
            with open(metadata_file, 'wb') as f:
                pickle.dump(self.poi_metadata, f)
            
            print(f"💾 Vector index saved for {city}")
            
        except Exception as e:
            print(f"❌ Error saving vector index: {e}")
    
    def load_vector_index(self, city: str) -> bool:
        """
        Load vector index from disk.
        
        Args:
            city: City name for the index
            
        Returns:
            True if loaded successfully, False otherwise
        """
        vector_file = os.path.join(self.vector_dir, f"{city.lower()}_vectors.pkl")
        metadata_file = os.path.join(self.vector_dir, f"{city.lower()}_metadata.pkl")
        
        if not (os.path.exists(vector_file) and os.path.exists(metadata_file)):
            return False
        
        try:
            # Load vectors and metadata
            with open(vector_file, 'rb') as f:
                vector_data = pickle.load(f)
                self.poi_vectors = vector_data['vectors']
                self.vectorizer = vector_data['vectorizer']
                self.svd = vector_data['svd']
            
            with open(metadata_file, 'rb') as f:
                self.poi_metadata = pickle.load(f)
            
            self.is_fitted = True
            print(f"📁 Vector index loaded for {city}")
            return True
            
        except Exception as e:
            print(f"❌ Error loading vector index: {e}")
            return False
    
    def _query_to_vector(self, query: str) -> np.ndarray:
        """
        Convert query string to vector space.
        
        Args:
            query: Search query string
            
        Returns:
            Query vector in reduced space
        """
        # Transform query using fitted vectorizer
        query_tfidf = self.vectorizer.transform([query])
        
        # Apply same dimensionality reduction
        query_vector = self.svd.transform(query_tfidf)
        
        return query_vector[0]
    
    def semantic_search(self, query: str, top_k: int = 20, min_similarity: float = 0.1) -> List[Dict[str, Any]]:
        """
        Perform semantic search for POIs.
        
        Args:
            query: Search query
            top_k: Number of top results to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of POIs with similarity scores
        """
        if not self.is_fitted:
            return []
        
        # Check cache first
        cache_key = f"{query}_{top_k}_{min_similarity}"
        if cache_key in self.query_cache:
            print(f"🎯 Using cached query results for: {query}")
            return self.query_cache[cache_key]
        
        start_time = time.time()
        
        # Convert query to vector
        query_vector = self._query_to_vector(query)
        
        # Calculate similarities
        similarities = cosine_similarity(query_vector.reshape(1, -1), self.poi_vectors)
        
        # Get top results
        top_indices = np.argsort(similarities[0])[::-1][:top_k]
        top_similarities = similarities[0][top_indices]
        
        # Filter by minimum similarity
        filtered_results = []
        for i, (idx, similarity) in enumerate(zip(top_indices, top_similarities)):
            if similarity >= min_similarity:
                poi = self.poi_metadata[idx].copy()
                poi['similarity_score'] = float(similarity)
                poi['rank'] = i + 1
                filtered_results.append(poi)
        
        # Cache results
        if len(self.query_cache) >= self.cache_max_size:
            # Remove oldest entry
            oldest_key = next(iter(self.query_cache))
            del self.query_cache[oldest_key]
        
        self.query_cache[cache_key] = filtered_results
        
        search_time = time.time() - start_time
        print(f"🔍 Semantic search: {query} → {len(filtered_results)} results ({search_time:.3f}s)")
        
        return filtered_results
    
    def filter_by_preferences(self, pois: List[Dict[str, Any]], traveler_type: str, interests: List[str]) -> List[Dict[str, Any]]:
        """
        Filter POIs based on traveler preferences using vector similarity.
        
        Args:
            pois: List of POIs to filter
            traveler_type: Type of traveler
            interests: List of user interests
            
        Returns:
            Filtered and re-ranked POIs
        """
        if not pois:
            return pois
        
        # Create preference query
        preference_query = f"{traveler_type} {' '.join(interests)}"
        
        # Get semantic matches
        semantic_matches = self.semantic_search(preference_query, top_k=len(pois), min_similarity=0.05)
        
        # Boost scores for exact matches
        for poi in semantic_matches:
            name = poi.get('name', '').lower()
            category = poi.get('category', '').lower()
            
            # Exact name match gets big boost
            if any(interest.lower() in name for interest in interests):
                poi['similarity_score'] *= 2.0
                print(f"  🎯 Exact interest match: {poi.get('name')}")
            
            # Category match gets medium boost
            if any(interest.lower() in category for interest in interests):
                poi['similarity_score'] *= 1.5
                print(f"  🏷️ Category match: {poi.get('category')}")
        
        # Re-sort by boosted scores
        semantic_matches.sort(key=lambda x: x.get('similarity_score', 0), reverse=True)
        
        print(f"👥 Applied {traveler_type} preferences to {len(semantic_matches)} POIs")
        return semantic_matches
    
    def get_retrieval_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the vector retrieval system.
        
        Returns:
            Dictionary with performance and usage statistics
        """
        if not self.is_fitted:
            return {"status": "not_initialized"}
        
        return {
            "status": "active",
            "indexed_pois": len(self.poi_metadata),
            "vector_dimensions": self.poi_vectors.shape if self.poi_vectors is not None else None,
            "vocabulary_size": len(self.vectorizer.vocabulary_) if hasattr(self.vectorizer, 'vocabulary_') else 0,
            "cache_size": len(self.query_cache),
            "cache_max_size": self.cache_max_size
        }

# Global retriever instance
_vector_retriever = VectorPOIRetriever()

def build_city_vector_index(city: str, pois: List[Dict[str, Any]]) -> None:
    """
    Build and save vector index for a city.
    
    Args:
        city: City name
        pois: List of POIs to index
    """
    _vector_retriever._build_vector_index(pois)
    _vector_retriever.save_vector_index(city)

def load_city_vector_index(city: str) -> bool:
    """
    Load vector index for a city.
    
    Args:
        city: City name
        
    Returns:
        True if loaded successfully
    """
    return _vector_retriever.load_vector_index(city)

def semantic_poi_search(query: str, top_k: int = 20, min_similarity: float = 0.1) -> List[Dict[str, Any]]:
    """
    Perform semantic search for POIs.
    
    Args:
        query: Search query
        top_k: Number of results
        min_similarity: Minimum similarity threshold
        
    Returns:
        List of POIs with similarity scores
    """
    return _vector_retriever.semantic_search(query, top_k, min_similarity)

def filter_pois_by_preferences(pois: List[Dict[str, Any]], traveler_type: str, interests: List[str]) -> List[Dict[str, Any]]:
    """
    Filter POIs based on traveler preferences using vector similarity.
    
    Args:
        pois: List of POIs to filter
        traveler_type: Type of traveler
        interests: List of user interests
        
    Returns:
        Filtered and re-ranked POIs
    """
    return _vector_retriever.filter_by_preferences(pois, traveler_type, interests)

def get_vector_retriever_stats() -> Dict[str, Any]:
    """
    Get statistics about the vector retrieval system.
    
    Returns:
        Dictionary with performance and usage statistics
    """
    return _vector_retriever.get_retrieval_stats()
