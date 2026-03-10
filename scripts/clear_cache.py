import sqlite3

try:
    conn = sqlite3.connect('hospitality_dataset.db')
    c = conn.cursor()
    c.execute("SELECT city, length(results_json) FROM overpass_cache WHERE results_json='[]'")
    rows = c.fetchall()
    print("Empty cache entries found:", rows)
    
    c.execute("DELETE FROM overpass_cache WHERE results_json='[]'")
    conn.commit()
    print("Cleared empty cache entries.")
    
    c.execute("SELECT city, length(results_json) FROM overpass_cache")
    all_rows = c.fetchall()
    print("Remaining cache entries:", all_rows)
    conn.close()
except Exception as e:
    print("Error:", e)
