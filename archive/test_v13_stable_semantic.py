#!/usr/bin/env python3

import asyncio
import sys
import os
import time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.main_v13 import generate_v4_itinerary, V4GenerateRequest
import json

async def test_v13_stable_semantic():
    print("🚀 Testing V13.0-Stable-Semantic System")
    print("=" * 60)
    
    # Test Paris with semantic search
    request = V4GenerateRequest(
        destination="Paris",
        days=2,
        interests=["culture", "heritage"],
        traveler_type="solo"
    )
    
    try:
        print("📍 Testing V13.0-Stable-Semantic with Paris...")
        start_time = time.time()
        
        result = await generate_v4_itinerary(request)
        
        end_time = time.time()
        duration = end_time - start_time
        
        print("✅ V13.0-Stable-Semantic test completed successfully")
        print(f"⏱️ Generation time: {duration:.2f}s")
        print(f"Result type: {type(result)}")
        
        # Check for V13.0 features
        if isinstance(result, dict):
            version = result.get("version", "unknown")
            print(f"🏷️ Version: {version}")
            
            # Check for semantic features
            if "v13" in version.lower():
                print("✅ V13.0 features detected")
            
            # Check performance metrics
            performance = result.get("performance", {})
            if performance:
                print("📊 Performance Metrics:")
                for key, value in performance.items():
                    if isinstance(value, dict):
                        print(f"  {key}:")
                        for sub_key, sub_value in value.items():
                            print(f"    {sub_key}: {sub_value}")
                    else:
                        print(f"  {key}: {value}")
            
            # Check validation
            validation = result.get("validation", {})
            if validation:
                print(f"🔍 Validation: {validation}")
            
            # Check structure
            if "days" in result:
                days = result["days"]
                print(f"📅 Days: {len(days)}")
                for i, day in enumerate(days):
                    activities = day.get("activities", [])
                    print(f"  Day {i+1}: {len(activities)} activities")
            
            # Check POI IDs
            all_pois = []
            for day in result.get("days", []):
                for activity in day.get("activities", []):
                    if activity.get("poi_id"):
                        all_pois.append(activity["poi_id"])
            
            unique_poi_ids = set(all_pois)
            print(f"📍 POI IDs: {len(unique_poi_ids)} unique POIs")
            
            # Check for stable IDs
            stable_ids = sum(1 for poi_id in unique_poi_ids if poi_id.startswith(("osm_", "poi_")))
            print(f"🔧 Stable IDs: {stable_ids}/{len(unique_poi_ids)} ({stable_ids/len(unique_poi_ids)*100:.1f}%)")
        
        # Success criteria
        success_criteria = {
            "version_check": "v13" in version.lower(),
            "performance_ok": duration < 2.0,
            "has_days": isinstance(result.get("days"), list) and len(result["days"]) > 0,
            "has_activities": all(len(day.get("activities", [])) > 0 for day in result.get("days", [])),
            "has_poi_ids": len(unique_poi_ids) > 0,
            "stable_ids": stable_ids / len(unique_poi_ids) > 0.8 if unique_pois_ids else False
        }
        
        print(f"\n🎯 Success Criteria:")
        for criterion, passed in success_criteria.items():
            status = "✅" if passed else "❌"
            print(f"  {criterion}: {status}")
        
        all_passed = all(success_criteria.values())
        
        if all_passed:
            print(f"\n🎉 All success criteria met! V13.0-Stable-Semantic is working correctly!")
        else:
            print(f"\n⚠️ Some success criteria not met. System needs attention.")
        
        return result
        
    except Exception as e:
        print(f"❌ V13.0-Stable-Semantic test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_v13_stable_semantic())
