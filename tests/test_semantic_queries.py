"""
V13.0 Semantic Search Quality Test
Tests semantic search relevance and quality.
"""

import asyncio
import sys
import os
import time
import json
from typing import Dict, List, Any, Tuple
import statistics

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.semantic_vector_retriever_v13 import semantic_search_pois, build_semantic_index, load_semantic_index
from services.poi_feature_extractor_v13 import extract_poi_features_batch

class SemanticSearchQualityTest:
    """
    Comprehensive semantic search quality testing.
    """
    
    def __init__(self):
        self.test_queries = [
            {
                "query": "romantic places",
                "expected_categories": ["landmark", "park", "viewpoint", "monument", "garden"],
                "expected_keywords": ["romantic", "scenic", "beautiful", "view", "sunset", "intimate"],
                "min_results": 3,
                "min_relevance": 0.3
            },
            {
                "query": "family attractions",
                "expected_categories": ["park", "museum", "zoo", "playground", "garden", "aquarium"],
                "expected_keywords": ["family", "kids", "children", "fun", "educational", "interactive"],
                "min_results": 4,
                "min_relevance": 0.4
            },
            {
                "query": "art museums",
                "expected_categories": ["museum", "gallery", "art", "exhibition", "cultural"],
                "expected_keywords": ["art", "museum", "gallery", "painting", "sculpture", "exhibition"],
                "min_results": 3,
                "min_relevance": 0.5
            },
            {
                "query": "street food",
                "expected_categories": ["restaurant", "market", "food", "cafe", "bistro"],
                "expected_keywords": ["food", "street", "market", "local", "authentic", "cuisine"],
                "min_results": 3,
                "min_relevance": 0.4
            },
            {
                "query": "hidden gems",
                "expected_categories": ["local", "unique", "special", "offbeat", "authentic"],
                "expected_keywords": ["hidden", "gem", "local", "secret", "unique", "authentic"],
                "min_results": 2,
                "min_relevance": 0.2
            }
        ]
        
        # Enhanced sample POI data for testing
        self.test_pois = [
            {
                "name": "Eiffel Tower",
                "category": "landmark",
                "tags": {"tourism": "attraction", "historic": "monument"},
                "description": "Iconic iron lattice tower with romantic views of Paris skyline",
                "city": "Paris",
                "lat": 48.8584,
                "lon": 2.2945
            },
            {
                "name": "Louvre Museum",
                "category": "museum",
                "tags": {"tourism": "museum", "art": "gallery"},
                "description": "World's largest art museum with famous paintings and sculptures",
                "city": "Paris",
                "lat": 48.8606,
                "lon": 2.3376
            },
            {
                "name": "Le Jardin du Luxembourg",
                "category": "park",
                "tags": {"leisure": "park", "tourism": "attraction"},
                "description": "Beautiful romantic garden perfect for families and couples",
                "city": "Paris",
                "lat": 48.8462,
                "lon": 2.3372
            },
            {
                "name": "Shakespeare and Company",
                "category": "bookstore",
                "tags": {"shop": "books", "tourism": "attraction"},
                "description": "Hidden gem English-language bookstore with literary history",
                "city": "Paris",
                "lat": 48.8530,
                "lon": 2.3430
            },
            {
                "name": "Montmartre",
                "category": "landmark",
                "tags": {"tourism": "attraction", "historic": "district"},
                "description": "Charming artistic neighborhood with romantic streets and hidden cafes",
                "city": "Paris",
                "lat": 48.8867,
                "lon": 2.3431
            },
            {
                "name": "Le Comptoir du Relais",
                "category": "restaurant",
                "tags": {"amenity": "restaurant", "cuisine": "french"},
                "description": "Authentic local bistro serving traditional French street food",
                "city": "Paris",
                "lat": 48.8529,
                "lon": 2.3387
            },
            {
                "name": "Parc des Buttes Chaumont",
                "category": "park",
                "tags": {"leisure": "park", "tourism": "attraction"},
                "description": "Romantic hilltop park with waterfall and temple perfect for families",
                "city": "Paris",
                "lat": 48.8789,
                "lon": 2.3775
            },
            {
                "name": "Musée d'Orsay",
                "category": "museum",
                "tags": {"tourism": "museum", "art": "impressionist"},
                "description": "Impressionist art museum in historic railway station",
                "city": "Paris",
                "lat": 48.8599,
                "lon": 2.3265
            },
            {
                "name": "Centre Pompidou",
                "category": "museum",
                "tags": {"tourism": "museum", "art": "modern"},
                "description": "Modern art museum with family-friendly interactive exhibitions",
                "city": "Paris",
                "lat": 48.8606,
                "lon": 2.3522
            },
            {
                "name": "Marché des Enfants Rouges",
                "category": "market",
                "tags": {"amenity": "market", "shop": "food"},
                "description": "Hidden gem local market with authentic street food stalls",
                "city": "Paris",
                "lat": 48.8566,
                "lon": 2.3634
            },
            {
                "name": "Pont des Arts",
                "category": "landmark",
                "tags": {"tourism": "attraction", "highway": "pedestrian"},
                "description": "Romantic bridge known for love locks and scenic views",
                "city": "Paris",
                "lat": 48.8568,
                "lon": 2.3376
            },
            {
                "name": "Jardin des Plantes",
                "category": "park",
                "tags": {"leisure": "park", "tourism": "attraction"},
                "description": "Botanical garden with zoo perfect for family outings",
                "city": "Paris",
                "lat": 48.8428,
                "lon": 2.3569
            }
        ]
        
        self.test_results = []
    
    async def setup_test_environment(self) -> bool:
        """
        Set up test environment with semantic index.
        
        Returns:
            True if setup successful
        """
        print("🏗️ Setting up semantic search test environment...")
        
        try:
            # Build semantic index
            print("🔍 Building semantic index...")
            build_semantic_index("TestCity", self.test_pois)
            
            # Load index to verify
            loaded = load_semantic_index("TestCity")
            
            if loaded:
                print(f"✅ Semantic index setup complete: {len(self.test_pois)} POIs indexed")
                return True
            else:
                print("❌ Failed to load semantic index")
                return False
                
        except Exception as e:
            print(f"❌ Test environment setup failed: {e}")
            return False
    
    async def test_single_query(self, query_test: Dict[str, Any]) -> Dict[str, Any]:
        """
        Test a single semantic search query.
        
        Args:
            query_test: Query test configuration
            
        Returns:
            Test result
        """
        query = query_test["query"]
        expected_categories = query_test["expected_categories"]
        expected_keywords = query_test["expected_keywords"]
        min_results = query_test["min_results"]
        min_relevance = query_test["min_relevance"]
        
        print(f"🔍 Testing semantic query: '{query}'")
        
        start_time = time.time()
        
        try:
            # Perform semantic search
            results = semantic_search_pois("TestCity", query, top_k=20, min_similarity=0.1)
            
            search_time = time.time() - start_time
            
            # Analyze results
            analysis = self._analyze_search_results(results, query_test)
            
            # Calculate quality metrics
            quality_metrics = self._calculate_quality_metrics(results, query_test)
            
            # Check performance
            performance_ok = search_time < 0.5  # 500ms limit
            
            test_result = {
                "query": query,
                "success": True,
                "results_count": len(results),
                "search_time": search_time,
                "performance_ok": performance_ok,
                "analysis": analysis,
                "quality_metrics": quality_metrics,
                "top_results": [poi.get("name", "") for poi in results[:5]],
                "detailed_results": results
            }
            
            print(f"  Results: {len(results)} POIs in {search_time:.3f}s")
            print(f"  Category relevance: {analysis['category_relevance']:.1%}")
            print(f"  Keyword relevance: {analysis['keyword_relevance']:.1%}")
            print(f"  Overall quality: {quality_metrics['overall_score']:.1%}")
            
            return test_result
            
        except Exception as e:
            search_time = time.time() - start_time
            
            test_result = {
                "query": query,
                "success": False,
                "error": str(e),
                "search_time": search_time,
                "performance_ok": False,
                "results_count": 0
            }
            
            print(f"  ❌ Search failed: {e}")
            return test_result
    
    def _analyze_search_results(self, results: List[Dict[str, Any]], query_test: Dict[str, Any]) -> Dict[str, Any]:
        """
        Analyze search results for relevance.
        
        Args:
            results: Search results
            query_test: Query test configuration
            
        Returns:
            Analysis results
        """
        expected_categories = query_test["expected_categories"]
        expected_keywords = query_test["expected_keywords"]
        
        if not results:
            return {
                "category_relevance": 0.0,
                "keyword_relevance": 0.0,
                "similarity_scores": [],
                "category_matches": [],
                "keyword_matches": []
            }
        
        # Extract result information
        result_categories = [poi.get("category", "").lower() for poi in results]
        result_names = [poi.get("name", "").lower() for poi in results]
        result_descriptions = [poi.get("description", "").lower() for poi in results]
        similarity_scores = [poi.get("similarity_score", 0) for poi in results]
        
        # Category relevance
        category_matches = 0
        for category in expected_categories:
            if any(category in result_cat for result_cat in result_categories):
                category_matches += 1
        
        category_relevance = category_matches / len(expected_categories)
        
        # Keyword relevance
        keyword_matches = 0
        total_keyword_checks = 0
        
        for keyword in expected_keywords:
            keyword_found = False
            for i, (name, desc) in enumerate(zip(result_names, result_descriptions)):
                if keyword in name or keyword in desc:
                    keyword_found = True
                    break
            if keyword_found:
                keyword_matches += 1
            total_keyword_checks += 1
        
        keyword_relevance = keyword_matches / total_keyword_checks if total_keyword_checks > 0 else 0
        
        return {
            "category_relevance": category_relevance,
            "keyword_relevance": keyword_relevance,
            "similarity_scores": similarity_scores,
            "category_matches": category_matches,
            "keyword_matches": keyword_matches,
            "avg_similarity": statistics.mean(similarity_scores) if similarity_scores else 0
        }
    
    def _calculate_quality_metrics(self, results: List[Dict[str, Any]], query_test: Dict[str, Any]) -> Dict[str, Any]:
        """
        Calculate comprehensive quality metrics.
        
        Args:
            results: Search results
            query_test: Query test configuration
            
        Returns:
            Quality metrics
        """
        min_results = query_test["min_results"]
        min_relevance = query_test["min_relevance"]
        
        # Basic metrics
        results_count = len(results)
        results_count_ok = results_count >= min_results
        
        # Similarity metrics
        similarity_scores = [poi.get("similarity_score", 0) for poi in results]
        avg_similarity = statistics.mean(similarity_scores) if similarity_scores else 0
        max_similarity = max(similarity_scores) if similarity_scores else 0
        
        # Relevance metrics
        analysis = self._analyze_search_results(results, query_test)
        category_relevance = analysis["category_relevance"]
        keyword_relevance = analysis["keyword_relevance"]
        
        # Overall quality score (weighted)
        overall_score = (
            (results_count_ok * 0.2) +
            (avg_similarity * 0.3) +
            (category_relevance * 0.3) +
            (keyword_relevance * 0.2)
        )
        
        # Pass/fail criteria
        passes_criteria = {
            "min_results_met": results_count_ok,
            "min_relevance_met": overall_score >= min_relevance,
            "has_valid_similarities": avg_similarity > 0.1,
            "category_relevance_ok": category_relevance >= 0.3,
            "keyword_relevance_ok": keyword_relevance >= 0.2
        }
        
        all_criteria_passed = all(passes_criteria.values())
        
        return {
            "overall_score": overall_score,
            "avg_similarity": avg_similarity,
            "max_similarity": max_similarity,
            "results_count_ok": results_count_ok,
            "passes_criteria": passes_criteria,
            "all_criteria_passed": all_criteria_passed
        }
    
    async def run_all_semantic_tests(self) -> Dict[str, Any]:
        """
        Run all semantic search quality tests.
        
        Returns:
            Test suite results
        """
        print("🚀 Starting Semantic Search Quality Test Suite...")
        
        # Setup test environment
        if not await self.setup_test_environment():
            return {"success": False, "error": "Failed to setup test environment"}
        
        # Run all query tests
        test_results = []
        for query_test in self.test_queries:
            result = await self.test_single_query(query_test)
            test_results.append(result)
        
        # Calculate overall statistics
        successful_tests = [r for r in test_results if r.get("success", False)]
        failed_tests = [r for r in test_results if not r.get("success", False)]
        
        # Performance statistics
        search_times = [r["search_time"] for r in successful_tests]
        avg_search_time = statistics.mean(search_times) if search_times else 0
        
        # Quality statistics
        quality_scores = [r["quality_metrics"]["overall_score"] for r in successful_tests]
        avg_quality_score = statistics.mean(quality_scores) if quality_scores else 0
        
        # Relevance statistics
        category_relevances = [r["analysis"]["category_relevance"] for r in successful_tests]
        keyword_relevances = [r["analysis"]["keyword_relevance"] for r in successful_tests]
        
        # Criteria pass rates
        all_criteria_passed = [r["quality_metrics"]["all_criteria_passed"] for r in successful_tests]
        
        suite_results = {
            "total_queries": len(self.test_queries),
            "successful_tests": len(successful_tests),
            "failed_tests": len(failed_tests),
            "success_rate": len(successful_tests) / len(test_results) if test_results else 0,
            "performance": {
                "avg_search_time": avg_search_time,
                "max_search_time": max(search_times) if search_times else 0,
                "min_search_time": min(search_times) if search_times else 0
            },
            "quality": {
                "avg_quality_score": avg_quality_score,
                "max_quality_score": max(quality_scores) if quality_scores else 0,
                "min_quality_score": min(quality_scores) if quality_scores else 0
            },
            "relevance": {
                "avg_category_relevance": statistics.mean(category_relevances) if category_relevances else 0,
                "avg_keyword_relevance": statistics.mean(keyword_relevances) if keyword_relevances else 0
            },
            "criteria_pass_rate": sum(all_criteria_passed) / len(all_criteria_passed) if all_criteria_passed else 0,
            "test_results": test_results
        }
        
        # Print summary
        print(f"\n📊 Semantic Search Quality Test Results:")
        print(f"  Total queries: {suite_results['total_queries']}")
        print(f"  Successful: {suite_results['successful_tests']} ({suite_results['success_rate']:.1%})")
        print(f"  Failed: {suite_results['failed_tests']}")
        print(f"  Avg search time: {suite_results['performance']['avg_search_time']:.3f}s")
        print(f"  Avg quality score: {suite_results['quality']['avg_quality_score']:.1%}")
        print(f"  Avg category relevance: {suite_results['relevance']['avg_category_relevance']:.1%}")
        print(f"  Avg keyword relevance: {suite_results['relevance']['avg_keyword_relevance']:.1%}")
        print(f"  Criteria pass rate: {suite_results['criteria_pass_rate']:.1%}")
        
        return suite_results
    
    def test_feature_extraction_quality(self) -> Dict[str, Any]:
        """
        Test POI feature extraction quality.
        
        Returns:
            Feature extraction test results
        """
        print("🔍 Testing POI feature extraction quality...")
        
        try:
            # Extract features from test POIs
            feature_texts = extract_poi_features_batch(self.test_pois)
            
            # Analyze feature quality
            feature_analysis = self._analyze_feature_quality(feature_texts, self.test_pois)
            
            print(f"  Avg feature length: {feature_analysis['avg_feature_length']:.1f} chars")
            print(f"  Names in features: {feature_analysis['name_in_features']}/{len(self.test_pois)}")
            print(f"  Categories in features: {feature_analysis['category_in_features']}/{len(self.test_pois)}")
            print(f"  Descriptions in features: {feature_analysis['description_in_features']}/{len(self.test_pois)}")
            
            return feature_analysis
            
        except Exception as e:
            print(f"❌ Feature extraction test failed: {e}")
            return {"success": False, "error": str(e)}
    
    def _analyze_feature_quality(self, feature_texts: List[str], pois: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyze quality of extracted features.
        
        Args:
            feature_texts: Extracted feature texts
            pois: Original POI data
            
        Returns:
            Feature quality analysis
        """
        if not feature_texts or len(feature_texts) != len(pois):
            return {"success": False, "error": "Feature extraction failed"}
        
        # Basic statistics
        feature_lengths = [len(text) for text in feature_texts]
        avg_feature_length = statistics.mean(feature_lengths)
        
        # Content analysis
        name_in_features = 0
        category_in_features = 0
        description_in_features = 0
        tags_in_features = 0
        
        for i, (feature_text, poi) in enumerate(zip(feature_texts, pois)):
            feature_lower = feature_text.lower()
            
            # Check name inclusion
            name = poi.get("name", "").lower()
            if name and name in feature_lower:
                name_in_features += 1
            
            # Check category inclusion
            category = poi.get("category", "").lower()
            if category and category in feature_lower:
                category_in_features += 1
            
            # Check description inclusion
            description = poi.get("description", "").lower()
            if description and any(word in feature_lower for word in description.split()[:5]):  # First 5 words
                description_in_features += 1
            
            # Check tags inclusion
            tags = poi.get("tags", {})
            if tags:
                tag_values = [str(v).lower() for v in tags.values() if isinstance(v, str)]
                if any(tag in feature_lower for tag in tag_values):
                    tags_in_features += 1
        
        return {
            "success": True,
            "total_pois": len(pois),
            "avg_feature_length": avg_feature_length,
            "min_feature_length": min(feature_lengths),
            "max_feature_length": max(feature_lengths),
            "name_in_features": name_in_features,
            "category_in_features": category_in_features,
            "description_in_features": description_in_features,
            "tags_in_features": tags_in_features,
            "feature_texts": feature_texts
        }
    
    async def run_comprehensive_tests(self) -> Dict[str, Any]:
        """
        Run comprehensive semantic search tests.
        
        Returns:
            Comprehensive test results
        """
        print("🚀 Starting Comprehensive Semantic Search Tests...")
        
        # Run semantic search tests
        search_results = await self.run_all_semantic_tests()
        
        # Run feature extraction tests
        feature_results = self.test_feature_extraction_quality()
        
        # Overall results
        comprehensive_results = {
            "timestamp": time.time(),
            "search_tests": search_results,
            "feature_extraction_tests": feature_results,
            "overall_success": (
                search_results.get("success_rate", 0) >= 0.8 and
                search_results.get("criteria_pass_rate", 0) >= 0.7 and
                feature_results.get("success", False)
            )
        }
        
        # Success criteria
        success_criteria = {
            "search_success_rate": search_results.get("success_rate", 0) >= 0.8,
            "avg_search_time": search_results.get("performance", {}).get("avg_search_time", 0) < 0.5,
            "avg_quality_score": search_results.get("quality", {}).get("avg_quality_score", 0) >= 0.6,
            "criteria_pass_rate": search_results.get("criteria_pass_rate", 0) >= 0.7,
            "feature_extraction": feature_results.get("success", False)
        }
        
        print(f"\n🎯 Success Criteria:")
        for criterion, passed in success_criteria.items():
            status = "✅" if passed else "❌"
            print(f"  {criterion}: {status}")
        
        all_passed = all(success_criteria.values())
        
        if all_passed:
            print(f"\n🎉 Semantic search tests PASSED!")
        else:
            print(f"\n⚠️ Some semantic search tests FAILED!")
        
        comprehensive_results["success_criteria"] = success_criteria
        comprehensive_results["all_passed"] = all_passed
        
        return comprehensive_results
    
    def save_test_results(self, results: Dict[str, Any]) -> None:
        """
        Save test results to file.
        
        Args:
            results: Test results
        """
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        results_file = f"semantic_search_quality_results_{timestamp}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            print(f"💾 Semantic search test results saved: {results_file}")
        except Exception as e:
            print(f"❌ Failed to save test results: {e}")

async def main():
    """Main test runner."""
    test_suite = SemanticSearchQualityTest()
    
    # Run comprehensive tests
    results = await test_suite.run_comprehensive_tests()
    
    # Save results
    test_suite.save_test_results(results)
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
