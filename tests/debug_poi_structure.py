#!/usr/bin/env python3

import asyncio
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

async def debug_poi_structure():
    print("🔍 Debugging POI Structure for Archetype Detection")
    print("=" * 60)
    
    try:
        from services.overpass_provider import fetch_osm_pois
        from services.poi_intelligence import segregate_and_filter_pois
        
        # Fetch Varanasi POIs
        city = "Varanasi"
        raw_pois = await fetch_osm_pois(city)
        print(f"Raw POIs fetched: {len(raw_pois)}")
        
        # Clean them
        cleaned_pois, _ = segregate_and_filter_pois(raw_pois)
        print(f"Cleaned POIs: {len(cleaned_pois)}")
        
        # Examine first few POIs
        print("\n📋 First 5 POI structures:")
        for i, poi in enumerate(cleaned_pois[:5]):
            print(f"\nPOI {i+1}: {poi.get('name', 'Unknown')}")
            print(f"  Category: {poi.get('category', 'None')}")
            print(f"  Tags keys: {list(poi.get('tags', {}).keys())}")
            print(f"  OSM Tags keys: {list(poi.get('osm_tags', {}).keys())}")
            
            # Check for religious indicators
            tags = poi.get('tags', {})
            osm_tags = poi.get('osm_tags', {})
            
            religious_indicators = []
            if tags.get('amenity') == 'place_of_worship':
                religious_indicators.append('tags.amenity=place_of_worship')
            if 'religion' in tags:
                religious_indicators.append(f'tags.religion={tags.get("religion")}')
            if tags.get('historic') in ['temple', 'monument']:
                religious_indicators.append(f'tags.historic={tags.get("historic")}')
            if osm_tags.get('amenity') == 'place_of_worship':
                religious_indicators.append('osm_tags.amenity=place_of_worship')
            if 'religion' in osm_tags:
                religious_indicators.append(f'osm_tags.religion={osm_tags.get("religion")}')
            if osm_tags.get('historic') in ['temple', 'monument']:
                religious_indicators.append(f'osm_tags.historic={osm_tags.get("historic")}')
                
            if religious_indicators:
                print(f"  🛕 Religious indicators: {religious_indicators}")
            else:
                print(f"  ❌ No religious indicators found")
        
        # Count religious POIs manually
        religious_count = 0
        heritage_count = 0
        market_count = 0
        
        for poi in cleaned_pois:
            tags = poi.get('tags', {})
            osm_tags = poi.get('osm_tags', {})
            
            # Check religious
            if (tags.get('amenity') == 'place_of_worship' or 'religion' in tags or 
                tags.get('historic') in ['temple', 'monument'] or
                osm_tags.get('amenity') == 'place_of_worship' or 'religion' in osm_tags or
                osm_tags.get('historic') in ['temple', 'monument']):
                religious_count += 1
                
            # Check heritage
            if (tags.get('tourism') == 'museum' or tags.get('historic') in ['castle', 'fort', 'monument'] or
                osm_tags.get('tourism') == 'museum' or osm_tags.get('historic') in ['castle', 'fort', 'monument']):
                heritage_count += 1
                
            # Check market
            name_lower = poi.get('name', '').lower()
            if 'market' in name_lower or 'bazaar' in name_lower:
                market_count += 1
        
        print(f"\n📊 Manual counts:")
        print(f"  Religious POIs: {religious_count}/{len(cleaned_pois)} ({religious_count/len(cleaned_pois):.2%})")
        print(f"  Heritage POIs: {heritage_count}/{len(cleaned_pois)} ({heritage_count/len(cleaned_pois):.2%})")
        print(f"  Market POIs: {market_count}/{len(cleaned_pois)} ({market_count/len(cleaned_pois):.2%})")
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(debug_poi_structure())
