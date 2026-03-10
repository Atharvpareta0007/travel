#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from api.main import V4GenerateRequest
import json

async def test_v10_2_scalable():
    print("🚀 Testing V10.2-SCALABLE System")
    print("=" * 60)
    
    # Test Varanasi directly
    request = V4GenerateRequest(
        destination="Paris",
        days=2,
        interests=["culture", "heritage"],
        traveler_type="solo"
    )
    
    try:
        print("📍 Testing V10.2-SCALABLE with Paris...")
        result = await request.generate_v4_itinerary()
        
        print("✅ V10.2-SCALABLE test completed successfully")
        print(f"Result type: {type(result)}")
        
        # Check for new V11.0 features
        if isinstance(result, dict):
            version = result.get("version", "unknown")
            print(f"🏷️ Version: {version}")
            
            # Check for new features
            v11_features = result.get("_v11_features", {})
            if v11_features:
                print("🆕 V11.0 Features:")
                for feature, value in v11_features.items():
                    print(f"  ✅ {feature}: {value}")
        
        return result
        
    except Exception as e:
        print(f"❌ V10.2-SCALABLE test failed: {e}")
        import traceback
        traceback.print_exc()
        return None

if __name__ == "__main__":
    asyncio.run(test_v10_2_scalable())
