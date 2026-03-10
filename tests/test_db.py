import sqlite3
conn = sqlite3.connect('hospitality_dataset.db')
c = conn.cursor()
c.execute("SELECT city, length(results_json), last_updated FROM overpass_cache ORDER BY last_updated DESC LIMIT 10")
for row in c.fetchall():
    print(row)
conn.close()
