#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Testing direct imports...")

try:
    from services.poi_id_preserver_v10_simple import preserve_poi_ids_batch
    print("✅ Import successful")
    
    # Test function
    test_pois = [{"name": "Test POI", "poi_id": "test123"}]
    result = preserve_poi_ids_batch(test_pois)
    print(f"✅ Function test successful: {len(result)} POIs")
    
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()
