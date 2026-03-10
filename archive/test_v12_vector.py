#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.main import generate_v4_itinerary, V4GenerateRequest
import json

async def test_v12_vector():
    print("🚀 Testing V12.0-VECTOR System")
    print("=" * 60)
    
    # Test Paris with vector retrieval
    request = V4GenerateRequest(
        destination="Paris",
        days=2,
        interests=["culture", "heritage"],
        traveler_type="solo"
    )
    
    try:
        print("📍 Testing V12.0-VECTOR with Paris...")
        result = await generate_v4_itinerary(request)
        
        print("✅ V12.0-VECTOR test completed successfully")
        print(f"Result type: {type(result)}")
        
        # Check for new V12.0 features
        if isinstance(result, dict):
            version = result.get("version", "unknown")
            print(f"🏷️ Version: {version}")
            
            # Check for vector retrieval stats
            vector_stats = result.get("_vector_retrieval", {})
            if vector_stats:
                print("🧠 Vector Retrieval Stats:")
                for key, value in vector_stats.items():
                    print(f"  {key}: {value}")
            
            # Check for caching improvements
            performance = result.get("performance", {})
            if performance:
                print("📊 Performance Metrics:")
                for key, value in performance.items():
                    print(f"  {key}: {value}")
        
        return result
        
    except Exception as e:
        print(f"❌ V12.0-VECTOR test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_v12_vector())
