"""
V13.0 POI Feature Extractor
Enhanced feature extraction for better semantic embeddings.
"""

from typing import Dict, List, Any, Optional
import re

class POIFeatureExtractor:
    """
    Enhanced POI feature extraction for semantic embeddings.
    """
    
    def __init__(self):
        # Category mappings for better semantic understanding
        self.category_mappings = {
            "museum": ["museum", "art gallery", "exhibition", "gallery"],
            "landmark": ["landmark", "monument", "memorial", "statue"],
            "restaurant": ["restaurant", "cafe", "bistro", "eatery"],
            "park": ["park", "garden", "square", "plaza"],
            "religious": ["church", "mosque", "temple", "cathedral", "synagogue"],
            "shopping": ["shop", "store", "mall", "market"],
            "entertainment": ["theater", "cinema", "venue", "club"],
            "transport": ["station", "airport", "port", "terminal"],
            "education": ["university", "school", "library", "college"],
            "sports": ["stadium", "gym", "sports center", "arena"]
        }
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize text.
        
        Args:
            text: Raw text
            
        Returns:
            Cleaned text
        """
        if not text:
            return ""
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Convert to lowercase and strip
        return text.lower().strip()
    
    def _extract_name_features(self, poi: Dict[str, Any]) -> List[str]:
        """
        Extract features from POI name.
        
        Args:
            poi: POI dictionary
            
        Returns:
            List of name-based features
        """
        features = []
        name = poi.get("name", "")
        
        if name:
            clean_name = self._clean_text(name)
            features.append(clean_name)
            
            # Add common name patterns
            if "tower" in clean_name.lower():
                features.append("tower")
            if "bridge" in clean_name.lower():
                features.append("bridge")
            if "palace" in clean_name.lower():
                features.append("palace")
            if "museum" in clean_name.lower():
                features.append("museum")
            if "church" in clean_name.lower():
                features.append("church")
            if "park" in clean_name.lower():
                features.append("park")
        
        return features
    
    def _extract_category_features(self, poi: Dict[str, Any]) -> List[str]:
        """
        Extract features from POI category.
        
        Args:
            poi: POI dictionary
            
        Returns:
            List of category-based features
        """
        features = []
        category = poi.get("category", "")
        
        if category:
            clean_category = self._clean_text(category)
            features.append(clean_category)
            
            # Map to semantic categories
            for semantic_cat, keywords in self.category_mappings.items():
                if any(keyword in clean_category for keyword in keywords):
                    features.append(semantic_cat)
        
        return features
    
    def _extract_tag_features(self, poi: Dict[str, Any]) -> List[str]:
        """
        Extract features from POI tags.
        
        Args:
            poi: POI dictionary
            
        Returns:
            List of tag-based features
        """
        features = []
        tags = poi.get("tags", {})
        
        if isinstance(tags, dict):
            for tag_key, tag_value in tags.items():
                if isinstance(tag_value, str):
                    clean_tag = self._clean_text(tag_value)
                    if clean_tag:
                        features.append(clean_tag)
                
                # Also use tag keys as features
                clean_key = self._clean_text(tag_key)
                if clean_key:
                    features.append(clean_key)
        
        return features
    
    def _extract_description_features(self, poi: Dict[str, Any]) -> List[str]:
        """
        Extract features from POI description.
        
        Args:
            poi: POI dictionary
            
        Returns:
            List of description-based features
        """
        features = []
        description = poi.get("description", "")
        
        if description:
            clean_desc = self._clean_text(description)
            
            # Split into words and filter meaningful ones
            words = clean_desc.split()
            meaningful_words = [
                word for word in words 
                if len(word) > 2 and word not in ["the", "and", "for", "with", "has", "have"]
            ]
            
            features.extend(meaningful_words[:20])  # Limit to prevent too long text
        
        return features
    
    def _extract_context_features(self, poi: Dict[str, Any]) -> List[str]:
        """
        Extract context-based features.
        
        Args:
            poi: POI dictionary
            
        Returns:
            List of context-based features
        """
        features = []
        
        # City context
        city = poi.get("city", "")
        if city:
            clean_city = self._clean_text(city)
            features.append(f"in {clean_city}")
        
        # Geographic context
        lat = poi.get("lat", poi.get("latitude"))
        lon = poi.get("lon", poi.get("longitude"))
        
        if lat and lon:
            # Add geographic context
            if abs(lat) < 0.1:  # Near equator
                features.append("tropical")
            elif abs(lat) > 60:  # Near poles
                features.append("arctic")
            elif abs(lat) > 45:  # Temperate
                features.append("temperate")
            
            # Add hemisphere
            if lat > 0:
                features.append("northern hemisphere")
            else:
                features.append("southern hemisphere")
        
        return features
    
    def _extract_activity_features(self, poi: Dict[str, Any]) -> List[str]:
        """
        Extract activity-based features.
        
        Args:
            poi: POI dictionary
            
        Returns:
            List of activity-based features
        """
        features = []
        tags = poi.get("tags", {})
        
        if isinstance(tags, dict):
            # Tourism activities
            tourism = tags.get("tourism", "")
            if tourism:
                features.append(f"tourism {tourism}")
            
            # Amenity activities
            amenity = tags.get("amenity", "")
            if amenity:
                features.append(f"amenity {amenity}")
            
            # Historic activities
            historic = tags.get("historic", "")
            if historic:
                features.append(f"historic {historic}")
            
            # Shop activities
            shop = tags.get("shop", "")
            if shop:
                features.append(f"shop {shop}")
            
            # Sport activities
            sport = tags.get("sport", "")
            if sport:
                features.append(f"sport {sport}")
        
        return features
    
    def extract_rich_features(self, poi: Dict[str, Any]) -> str:
        """
        Extract rich semantic features from POI.
        
        Args:
            poi: POI dictionary
            
        Returns:
            Rich feature string for embedding
        """
        # Extract all feature types
        name_features = self._extract_name_features(poi)
        category_features = self._extract_category_features(poi)
        tag_features = self._extract_tag_features(poi)
        description_features = self._extract_description_features(poi)
        context_features = self._extract_context_features(poi)
        activity_features = self._extract_activity_features(poi)
        
        # Combine all features
        all_features = []
        all_features.extend(name_features)
        all_features.extend(category_features)
        all_features.extend(tag_features)
        all_features.extend(description_features)
        all_features.extend(context_features)
        all_features.extend(activity_features)
        
        # Remove duplicates while preserving order
        seen = set()
        unique_features = []
        for feature in all_features:
            if feature not in seen:
                seen.add(feature)
                unique_features.append(feature)
        
        # Join into rich text
        rich_text = " ".join(unique_features)
        
        # Example: "eiffel tower landmark paris viewpoint historic monument in paris northern hemisphere tourism attraction"
        return rich_text
    
    def extract_features_batch(self, pois: List[Dict[str, Any]]) -> List[str]:
        """
        Extract rich features from a batch of POIs.
        
        Args:
            pois: List of POI dictionaries
            
        Returns:
            List of rich feature strings
        """
        print(f"🔍 Extracting rich features from {len(pois)} POIs...")
        
        feature_texts = []
        for poi in pois:
            rich_features = self.extract_rich_features(poi)
            feature_texts.append(rich_features)
        
        print(f"✅ Feature extraction complete")
        return feature_texts
    
    def get_feature_statistics(self, pois: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Get statistics about extracted features.
        
        Args:
            pois: List of POI dictionaries
            
        Returns:
            Feature statistics
        """
        all_features = []
        feature_lengths = []
        
        for poi in pois:
            features = self.extract_rich_features(poi)
            feature_lengths.append(len(features))
            all_features.extend(features.split())
        
        unique_features = set(all_features)
        
        return {
            "total_pois": len(pois),
            "total_features": len(all_features),
            "unique_features": len(unique_features),
            "avg_features_per_poi": sum(feature_lengths) / len(feature_lengths) if feature_lengths else 0,
            "max_features_per_poi": max(feature_lengths) if feature_lengths else 0,
            "min_features_per_poi": min(feature_lengths) if feature_lengths else 0
        }

# Global feature extractor instance
_feature_extractor = POIFeatureExtractor()

# Global functions for easy import
def extract_poi_features(poi: Dict[str, Any]) -> str:
    """Extract rich features from a single POI."""
    return _feature_extractor.extract_rich_features(poi)

def extract_poi_features_batch(pois: List[Dict[str, Any]]) -> List[str]:
    """Extract rich features from a batch of POIs."""
    return _feature_extractor.extract_features_batch(pois)

def get_feature_extraction_stats(pois: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Get feature extraction statistics."""
    return _feature_extractor.get_feature_statistics(pois)
