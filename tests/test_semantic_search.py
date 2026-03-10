"""
V13.0 Semantic Search Testing
Tests semantic search functionality and relevance.
"""

import asyncio
import sys
import os
import time
from typing import Dict, List, Any, Optional

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.semantic_vector_retriever_v13 import semantic_search_pois, build_semantic_index, load_semantic_index
from services.poi_feature_extractor_v13 import extract_poi_features

class SemanticSearchTestSuite:
    """
    Test suite for semantic search functionality.
    """
    
    def __init__(self):
        self.test_queries = [
            {
                "query": "romantic places",
                "expected_categories": ["landmark", "park", "viewpoint", "monument"],
                "min_results": 5
            },
            {
                "query": "food tour",
                "expected_categories": ["restaurant", "cafe", "market", "food"],
                "min_results": 3
            },
            {
                "query": "family attractions",
                "expected_categories": ["park", "museum", "zoo", "playground"],
                "min_results": 4
            },
            {
                "query": "art museums",
                "expected_categories": ["museum", "gallery", "art", "exhibition"],
                "min_results": 3
            },
            {
                "query": "hidden gems",
                "expected_categories": ["local", "unique", "special", "offbeat"],
                "min_results": 2
            }
        ]
        
        # Sample POI data for testing
        self.sample_pois = [
            {
                "name": "Eiffel Tower",
                "category": "landmark",
                "tags": {"tourism": "attraction", "historic": "monument"},
                "description": "Iconic iron lattice tower and viewpoint",
                "city": "Paris",
                "lat": 48.8584,
                "lon": 2.2945
            },
            {
                "name": "Louvre Museum",
                "category": "museum",
                "tags": {"tourism": "museum", "art": "gallery"},
                "description": "World's largest art museum and historic monument",
                "city": "Paris",
                "lat": 48.8606,
                "lon": 2.3376
            },
            {
                "name": "Le Jardin du Luxembourg",
                "category": "park",
                "tags": {"leisure": "park", "tourism": "attraction"},
                "description": "Beautiful public garden perfect for families",
                "city": "Paris",
                "lat": 48.8462,
                "lon": 2.3372
            },
            {
                "name": "Le Comptoir du Relais",
                "category": "restaurant",
                "tags": {"amenity": "restaurant", "cuisine": "french"},
                "description": "Cozy French bistro with authentic local cuisine",
                "city": "Paris",
                "lat": 48.8529,
                "lon": 2.3387
            },
            {
                "name": "Montmartre",
                "category": "landmark",
                "tags": {"tourism": "attraction", "historic": "district"},
                "description": "Charming artistic neighborhood with hidden streets",
                "city": "Paris",
                "lat": 48.8867,
                "lon": 2.3431
            },
            {
                "name": "Shakespeare and Company",
                "category": "bookstore",
                "tags": {"shop": "books", "tourism": "attraction"},
                "description": "Iconic English-language bookstore near Notre Dame",
                "city": "Paris",
                "lat": 48.8530,
                "lon": 2.3430
            },
            {
                "name": "Parc des Buttes Chaumont",
                "category": "park",
                "tags": {"leisure": "park", "tourism": "attraction"},
                "description": "Romantic hilltop park with waterfall and temple",
                "city": "Paris",
                "lat": 48.8789,
                "lon": 2.3775
            },
            {
                "name": "Musée d'Orsay",
                "category": "museum",
                "tags": {"tourism": "museum", "art": "impressionist"},
                "description": "Impressionist art museum in former railway station",
                "city": "Paris",
                "lat": 48.8599,
                "lon": 2.3265
            }
        ]
    
    async def setup_test_index(self) -> bool:
        """
        Set up test vector index.
        
        Returns:
            True if setup successful
        """
        print("🏗️ Setting up test vector index...")
        
        try:
            # Build semantic index
            build_semantic_index("TestCity", self.sample_pois)
            
            # Load index to verify
            loaded = load_semantic_index("TestCity")
            
            if loaded:
                print(f"✅ Test index setup complete: {len(self.sample_pois)} POIs indexed")
                return True
            else:
                print("❌ Failed to load test index")
                return False
                
        except Exception as e:
            print(f"❌ Test index setup failed: {e}")
            return False
    
    async def test_semantic_search(self, query_test: Dict[str, Any]) -> Dict[str, Any]:
        """
        Test a single semantic search query.
        
        Args:
            query_test: Query test configuration
            
        Returns:
            Test result
        """
        query = query_test["query"]
        expected_categories = query_test["expected_categories"]
        min_results = query_test["min_results"]
        
        print(f"🔍 Testing query: '{query}'")
        
        start_time = time.time()
        
        try:
            # Perform semantic search
            results = semantic_search_pois("TestCity", query, top_k=20, min_similarity=0.1)
            
            search_time = time.time() - start_time
            
            # Analyze results
            result_categories = [poi.get("category", "").lower() for poi in results]
            result_names = [poi.get("name", "") for poi in results]
            
            # Check category relevance
            category_matches = 0
            for category in expected_categories:
                if any(category in result_cat for result_cat in result_categories):
                    category_matches += 1
            
            category_relevance = category_matches / len(expected_categories)
            
            # Check result count
            result_count_ok = len(results) >= min_results
            
            # Check performance
            performance_ok = search_time < 0.5  # 500ms limit
            
            # Check similarity scores
            similarity_scores = [poi.get("similarity_score", 0) for poi in results]
            avg_similarity = sum(similarity_scores) / len(similarity_scores) if similarity_scores else 0
            
            test_result = {
                "query": query,
                "success": True,
                "results_count": len(results),
                "result_count_ok": result_count_ok,
                "search_time": search_time,
                "performance_ok": performance_ok,
                "category_relevance": category_relevance,
                "avg_similarity": avg_similarity,
                "expected_categories": expected_categories,
                "actual_categories": result_categories,
                "top_results": result_names[:5],
                "detailed_results": results
            }
            
            print(f"  Results: {len(results)} POIs in {search_time:.3f}s")
            print(f"  Category relevance: {category_relevance:.1%}")
            print(f"  Avg similarity: {avg_similarity:.3f}")
            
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
    
    async def run_all_semantic_tests(self) -> Dict[str, Any]:
        """
        Run all semantic search tests.
        
        Returns:
            Test suite results
        """
        print("🚀 Starting semantic search test suite...")
        
        # Setup test index
        if not await self.setup_test_index():
            return {"success": False, "error": "Failed to setup test index"}
        
        # Run all query tests
        test_results = []
        for query_test in self.test_queries:
            result = await self.test_semantic_search(query_test)
            test_results.append(result)
        
        # Calculate overall statistics
        successful_tests = [r for r in test_results if r.get("success", False)]
        failed_tests = [r for r in test_results if not r.get("success", False)]
        
        # Performance statistics
        search_times = [r["search_time"] for r in successful_tests]
        avg_search_time = sum(search_times) / len(search_times) if search_times else 0
        
        # Relevance statistics
        category_relevances = [r["category_relevance"] for r in successful_tests]
        avg_category_relevance = sum(category_relevances) / len(category_relevances) if category_relevances else 0
        
        # Similarity statistics
        avg_similarities = [r["avg_similarity"] for r in successful_tests]
        overall_avg_similarity = sum(avg_similarities) / len(avg_similarities) if avg_similarities else 0
        
        suite_results = {
            "total_tests": len(test_results),
            "successful_tests": len(successful_tests),
            "failed_tests": len(failed_tests),
            "success_rate": len(successful_tests) / len(test_results) if test_results else 0,
            "performance": {
                "avg_search_time": avg_search_time,
                "max_search_time": max(search_times) if search_times else 0,
                "min_search_time": min(search_times) if search_times else 0
            },
            "relevance": {
                "avg_category_relevance": avg_category_relevance,
                "overall_avg_similarity": overall_avg_similarity
            },
            "test_results": test_results
        }
        
        # Print summary
        print(f"\n📊 Semantic Search Test Results:")
        print(f"  Total tests: {suite_results['total_tests']}")
        print(f"  Successful: {suite_results['successful_tests']} ({suite_results['success_rate']:.1%})")
        print(f"  Failed: {suite_results['failed_tests']}")
        print(f"  Avg search time: {suite_results['performance']['avg_search_time']:.3f}s")
        print(f"  Avg category relevance: {suite_results['relevance']['avg_category_relevance']:.1%}")
        print(f"  Avg similarity: {suite_results['relevance']['overall_avg_similarity']:.3f}")
        
        return suite_results
    
    def test_feature_extraction(self) -> Dict[str, Any]:
        """
        Test POI feature extraction.
        
        Returns:
            Feature extraction test results
        """
        print("🔍 Testing POI feature extraction...")
        
        feature_results = []
        
        for poi in self.sample_pois[:3]:  # Test first 3 POIs
            features = extract_poi_features(poi)
            
            feature_result = {
                "poi_name": poi.get("name", ""),
                "raw_features": features,
                "feature_length": len(features),
                "contains_name": poi.get("name", "").lower() in features.lower(),
                "contains_category": poi.get("category", "").lower() in features.lower()
            }
            
            feature_results.append(feature_result)
            
            print(f"  {poi.get('name', '')}: {len(features)} chars")
        
        # Calculate statistics
        avg_feature_length = sum(r["feature_length"] for r in feature_results) / len(feature_results)
        name_in_features = sum(1 for r in feature_results if r["contains_name"])
        category_in_features = sum(1 for r in feature_results if r["contains_category"])
        
        extraction_results = {
            "total_pois_tested": len(feature_results),
            "avg_feature_length": avg_feature_length,
            "name_in_features": name_in_features,
            "category_in_features": category_in_features,
            "feature_results": feature_results
        }
        
        print(f"  Average feature length: {avg_feature_length:.1f} chars")
        print(f"  Names in features: {name_in_features}/{len(feature_results)}")
        print(f"  Categories in features: {category_in_features}/{len(feature_results)}")
        
        return extraction_results
    
    async def run_comprehensive_tests(self) -> Dict[str, Any]:
        """
        Run comprehensive semantic search tests.
        
        Returns:
            Comprehensive test results
        """
        print("🚀 Starting comprehensive semantic search tests...")
        
        # Run semantic search tests
        search_results = await self.run_all_semantic_tests()
        
        # Run feature extraction tests
        feature_results = self.test_feature_extraction()
        
        # Overall results
        comprehensive_results = {
            "timestamp": time.time(),
            "search_tests": search_results,
            "feature_extraction_tests": feature_results,
            "overall_success": search_results.get("success_rate", 0) >= 0.8
        }
        
        # Success criteria
        success_criteria = {
            "search_success_rate": search_results.get("success_rate", 0) >= 0.8,
            "avg_search_time": search_results.get("performance", {}).get("avg_search_time", 0) < 0.5,
            "category_relevance": search_results.get("relevance", {}).get("avg_category_relevance", 0) >= 0.5,
            "feature_extraction": feature_results.get("name_in_features", 0) >= 2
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

async def main():
    """Main test runner."""
    test_suite = SemanticSearchTestSuite()
    
    # Run comprehensive tests
    results = await test_suite.run_comprehensive_tests()
    
    # Save results
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    results_file = f"semantic_search_test_results_{timestamp}.json"
    
    try:
        import json
        with open(results_file, 'w') as f:
            json.dump(results, f, indent=2)
        
        print(f"\n💾 Semantic search test results saved: {results_file}")
    except Exception as e:
        print(f"❌ Failed to save test results: {e}")
    
    return results

if __name__ == "__main__":
    asyncio.run(main())
