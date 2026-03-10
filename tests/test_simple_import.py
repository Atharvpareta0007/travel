#!/usr/bin/env python3

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

print("Testing V10.0 imports...")

try:
    from services.poi_id_preserver_v10 import preserve_pois_ids_batch
    print("✅ preserve_pois_ids_batch imported successfully")
    print(f"Function: {preserve_pois_ids_batch}")
except Exception as e:
    print(f"❌ Import failed: {e}")
    import traceback
    traceback.print_exc()
