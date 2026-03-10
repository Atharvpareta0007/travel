#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Testing V10.0 system...")

try:
    # Test basic functionality
    from services.poi_id_preserver_v10_fixed import preserve_poi_ids_batch, validate_poi_ids
    print("✅ poi_id_preserver_v10_fixed import successful")
    
    # Test main API function
    from api.main import generate_v4_itinerary
    print("✅ generate_v4_itinerary import successful")
    
    # Test basic request creation
    from api.main import V4GenerateRequest
    request = V4GenerateRequest(
        destination="Paris",
        days=2,
        interests=["culture", "heritage"],
        traveler_type="solo"
    )
    print("✅ V4GenerateRequest created successfully")
    
    # Test function
    import asyncio
    async def test_generate_v4_itinerary():
        result = await generate_v4_itinerary(request)
        print("✅ V10.0 system test completed successfully")
        print(f"Result type: {type(result)}")
    asyncio.run(test_generate_v4_itinerary())
    
except Exception as e:
    print(f"❌ Test failed: {e}")
    import traceback
    traceback.print_exc()
