import traceback
import sys
import numpy as np
from sklearn.cluster import KMeans

def test_kmeans():
    import json
    import asyncio
    from services.overpass_provider import fetch_osm_pois
    
    pois = asyncio.run(fetch_osm_pois("Paris"))
    print(f"Total POIs: {len(pois)}")
    
    coords = np.array([[p["lat"], p["lon"]] for p in pois])
    
    kmeans = KMeans(n_clusters=3, n_init=10, random_state=42)
    labels = kmeans.fit_predict(coords)
    
    from collections import Counter
    counts = Counter(labels)
    print(f"Cluster sizes: {counts}")

    for k, v in counts.items():
        if v < 4:
            outliers = [pois[i] for i, label in enumerate(labels) if label == k]
            print(f"Outliers in cluster {k}:")
            for o in outliers:
                print(f"  {o['name']} - lat: {o['lat']}, lon: {o['lon']}")

test_kmeans()
