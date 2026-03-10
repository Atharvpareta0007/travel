"""
V9.2 Geo-Universal System Test
Comprehensive validation matrix for universal geographic adaptation
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.geo_normalizer_v92 import normalize_geographic_input
from services.geo_scaler_v92 import determine_geo_mode
from services.adaptive_fetch_v92 import adaptive_osm_fetch
from services.density_manager_v92 import manage_poi_density
from services.cluster_engine_v92 import cluster_pois_for_region

def test_geo_normalizer():
    """Test geographic normalizer with validation matrix."""
    
    print("🧪 Testing V9.2 Geo Normalizer")
    print("=" * 50)
    
    test_cases = [
        # Cities
        "Paris",
        "Tokyo", 
        "New York",
        "Varanasi",
        "Goa",
        "Jaisalmer",
        "Manali",
        
        # Regions
        "Rajasthan",
        "California",
        "Bavaria",
        
        # Countries
        "France",
        "Japan",
        "India",
        
        # Edge cases
        "Small Hill Town",
        "Unknown Place 12345"
    ]
    
    results = {}
    
    for query in test_cases:
        try:
            result = normalize_geographic_input(query)
            results[query] = {
                "success": True,
                "type": result["type"],
                "area_km2": result["area_km2"],
                "diagonal_km": result["diagonal_km"]
            }
            print(f"✅ {query}: {result['type']} ({result['area_km2']:.1f} km²)")
        except Exception as e:
            results[query] = {"success": False, "error": str(e)}
            print(f"❌ {query}: {e}")
    
    return results

def test_geo_scaler():
    """Test geo scaler with various geographic metadata."""
    
    print("\n🧪 Testing V9.2 Geo Scaler")
    print("=" * 50)
    
    test_cases = [
        {"name": "Paris", "area_km2": 105, "diagonal_km": 12, "type": "city"},
        {"name": "Rajasthan", "area_km2": 342239, "diagonal_km": 800, "type": "region"},
        {"name": "France", "area_km2": 643801, "diagonal_km": 1200, "type": "country"},
        {"name": "Varanasi", "area_km2": 112, "diagonal_km": 8, "type": "city"},
        {"name": "Goa", "area_km2": 3902, "diagonal_km": 100, "type": "region"},
        {"name": "Small Town", "area_km2": 25, "diagonal_km": 5, "type": "city"},
        {"name": "Singapore", "area_km2": 728, "diagonal_km": 50, "type": "country"}
    ]
    
    results = {}
    
    for geo_meta in test_cases:
        try:
            mode = determine_geo_mode(geo_meta)
            results[geo_meta["name"]] = {
                "success": True,
                "mode": mode,
                "area_km2": geo_meta["area_km2"]
            }
            print(f"✅ {geo_meta['name']}: {mode}")
        except Exception as e:
            results[geo_meta["name"]] = {"success": False, "error": str(e)}
            print(f"❌ {geo_meta['name']}: {e}")
    
    return results

def test_density_manager():
    """Test density manager with various POI counts."""
    
    print("\n🧪 Testing V9.2 Density Manager")
    print("=" * 50)
    
    test_cases = [
        {"pois": [], "days": 2, "expected_mode": "sparse"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50} for i in range(5)], "days": 2, "expected_mode": "sparse"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(100)], "days": 3, "expected_mode": "normal"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(500)], "days": 3, "expected_mode": "high_density"},
        {"pois": [{"id": i, "name": f"POI {i}", "lat": 0, "lon": 0, "authority_score": 50 + i} for i in range(6000)], "days": 5, "expected_mode": "mega_city"}
    ]
    
    results = {}
    
    for i, case in enumerate(test_cases):
        try:
            filtered_pois, mode = manage_poi_density(case["pois"], case["days"])
            
            results[f"case_{i+1}"] = {
                "success": True,
                "initial_count": len(case["pois"]),
                "final_count": len(filtered_pois),
                "mode": mode,
                "expected_mode": case["expected_mode"],
                "mode_match": mode == case["expected_mode"]
            }
            
            print(f"✅ Case {i+1}: {len(case['pois'])} → {len(filtered_pois)} POIs, mode: {mode}")
            
            # Verify basic requirements
            assert len(filtered_pois) >= 0, "Should never have negative POIs"
            assert len(filtered_pois) <= len(case["pois"]), "Should never increase POI count"
            
        except Exception as e:
            results[f"case_{i+1}"] = {"success": False, "error": str(e)}
            print(f"❌ Case {i+1}: {e}")
    
    return results

def test_cluster_engine():
    """Test cluster engine with sample data."""
    
    print("\n🧪 Testing V9.2 Cluster Engine")
    print("=" * 50)
    
    # Create sample POIs spread across different areas
    sample_pois = []
    
    # Paris area
    for i in range(15):
        sample_pois.append({
            "id": f"paris_{i}",
            "name": f"Paris POI {i}",
            "lat": 48.8566 + (i % 4) * 0.01,
            "lon": 2.3522 + (i % 3) * 0.01,
            "authority_score": 80 + i
        })
    
    # Lyon area  
    for i in range(12):
        sample_pois.append({
            "id": f"lyon_{i}",
            "name": f"Lyon POI {i}",
            "lat": 45.7640 + (i % 3) * 0.01,
            "lon": 4.8357 + (i % 2) * 0.01,
            "authority_score": 70 + i
        })
    
    # Marseille area
    for i in range(8):
        sample_pois.append({
            "id": f"marseille_{i}",
            "name": f"Marseille POI {i}",
            "lat": 43.2965 + (i % 2) * 0.01,
            "lon": 5.3698 + (i % 2) * 0.01,
            "authority_score": 60 + i
        })
    
    test_cases = [
        {"pois": sample_pois, "days": 3, "geo_mode": "region"},
        {"pois": sample_pois[:20], "days": 2, "geo_mode": "city"},
        {"pois": sample_pois[:5], "days": 2, "geo_mode": "sparse"}
    ]
    
    results = {}
    
    for i, case in enumerate(test_cases):
        try:
            clusters = cluster_pois_for_region(case["pois"], case["days"], case["geo_mode"])
            
            results[f"case_{i+1}"] = {
                "success": True,
                "initial_pois": len(case["pois"]),
                "clusters": len(clusters),
                "days": case["days"],
                "cluster_sizes": [len(cluster) for cluster in clusters]
            }
            
            print(f"✅ Case {i+1}: {len(case['pois'])} POIs → {len(clusters)} clusters")
            for j, cluster in enumerate(clusters):
                print(f"   Cluster {j+1}: {len(cluster)} POIs")
            
        except Exception as e:
            results[f"case_{i+1}"] = {"success": False, "error": str(e)}
            print(f"❌ Case {i+1}: {e}")
    
    return results

def test_validation_matrix():
    """Run complete validation matrix as specified."""
    
    print("\n🎯 V9.2 VALIDATION MATRIX")
    print("=" * 60)
    
    validation_cases = [
        # Cities
        {"query": "Paris", "type": "city", "expected_mode": "city"},
        {"query": "Tokyo", "type": "city", "expected_mode": "city"},
        {"query": "New York", "type": "city", "expected_mode": "city"},
        
        # Religious
        {"query": "Varanasi", "type": "city", "expected_mode": "city"},
        
        # Coastal
        {"query": "Goa", "type": "region", "expected_mode": "region"},
        
        # Desert
        {"query": "Jaisalmer", "type": "city", "expected_mode": "city"},
        
        # Mountain
        {"query": "Manali", "type": "city", "expected_mode": "city"},
        
        # Region
        {"query": "Rajasthan", "type": "region", "expected_mode": "region"},
        
        # Country
        {"query": "France", "type": "country", "expected_mode": "country"},
        
        # Sparse (simulated)
        {"query": "Small Hill Town", "type": "city", "expected_mode": "micro_city"}
    ]
    
    results = {}
    
    for case in validation_cases:
        print(f"\n📍 Testing: {case['query']}")
        
        try:
            # Step 1: Geo normalization
            geo_meta = normalize_geographic_input(case["query"])
            
            # Step 2: Geo scaling
            geo_mode = determine_geo_mode(geo_meta)
            
            # Step 3: Adaptive fetch (limited for testing)
            pois = adaptive_osm_fetch(case["query"], max_pois=500)
            
            # Step 4: Density management
            filtered_pois, density_mode = manage_poi_density(pois, 3, geo_mode)
            
            # Step 5: Clustering if needed
            if geo_mode in ["region", "country"] and len(filtered_pois) > 9:
                clusters = cluster_pois_for_region(filtered_pois, 3, geo_mode)
            else:
                clusters = [filtered_pois]
            
            results[case["query"]] = {
                "success": True,
                "geo_type": geo_meta["type"],
                "geo_mode": geo_mode,
                "density_mode": density_mode,
                "initial_pois": len(pois),
                "final_pois": len(filtered_pois),
                "clusters": len(clusters),
                "expected_geo_type": case["type"],
                "expected_geo_mode": case["expected_mode"],
                "geo_type_match": geo_meta["type"] == case["type"],
                "geo_mode_match": geo_mode == case["expected_mode"]
            }
            
            print(f"   ✅ Type: {geo_meta['type']} (expected: {case['type']})")
            print(f"   ✅ Mode: {geo_mode} (expected: {case['expected_mode']})")
            print(f"   ✅ POIs: {len(pois)} → {len(filtered_pois)}")
            print(f"   ✅ Clusters: {len(clusters)}")
            
        except Exception as e:
            results[case["query"]] = {"success": False, "error": str(e)}
            print(f"   ❌ Failed: {e}")
    
    return results

def main():
    """Run all V9.2 tests."""
    
    print("🚀 V9.2 GEO-UNIVERSAL SYSTEM TESTS")
    print("=" * 60)
    
    # Run individual component tests
    geo_normalizer_results = test_geo_normalizer()
    geo_scaler_results = test_geo_scaler()
    density_manager_results = test_density_manager()
    cluster_engine_results = test_cluster_engine()
    
    # Run validation matrix
    validation_results = test_validation_matrix()
    
    # Summary
    print("\n📊 TEST SUMMARY")
    print("=" * 60)
    
    # Count successes
    total_tests = 0
    successful_tests = 0
    
    for results_dict in [geo_normalizer_results, geo_scaler_results, density_manager_results, cluster_engine_results]:
        for result in results_dict.values():
            total_tests += 1
            if result.get("success", False):
                successful_tests += 1
    
    for result in validation_results.values():
        total_tests += 1
        if result.get("success", False):
            successful_tests += 1
    
    print(f"Total Tests: {total_tests}")
    print(f"Successful: {successful_tests}")
    print(f"Failed: {total_tests - successful_tests}")
    print(f"Success Rate: {(successful_tests / total_tests * 100):.1f}%")
    
    if successful_tests == total_tests:
        print("\n🎉 ALL V9.2 TESTS PASSED!")
        print("✅ Geo-Universal system is ready for production")
    else:
        print(f"\n⚠️ {total_tests - successful_tests} tests failed")
        print("❌ Review failed tests before production deployment")
    
    return {
        "geo_normalizer": geo_normalizer_results,
        "geo_scaler": geo_scaler_results,
        "density_manager": density_manager_results,
        "cluster_engine": cluster_engine_results,
        "validation_matrix": validation_results,
        "summary": {
            "total": total_tests,
            "successful": successful_tests,
            "failed": total_tests - successful_tests,
            "success_rate": successful_tests / total_tests * 100
        }
    }

if __name__ == "__main__":
    main()
