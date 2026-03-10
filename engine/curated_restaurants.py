# ═══════════════════════════════════════════════════════════════
# Global Curated Restaurant Dataset
# Used when the restaurants table has no data for a city.
# Organized by city_name (lowercase).
# Covers major Indian cities + key international travel markets.
# ═══════════════════════════════════════════════════════════════

from typing import List, Dict, Any

_CURATED: Dict[str, List[Dict[str, Any]]] = {

    # ── INDIA ────────────────────────────────────────────────────

    "jaipur": [
        {"id": -101, "name": "Laxmi Mishthan Bhandar",        "cuisine": "Indian", "lat": 26.9124, "lon": 75.7873},
        {"id": -102, "name": "Chokhi Dhani",                   "cuisine": "Rajasthani", "lat": 26.7823, "lon": 75.8542},
        {"id": -103, "name": "Rawat Mishtan Bhandar",          "cuisine": "Indian", "lat": 26.9063, "lon": 75.7909},
        {"id": -104, "name": "Handi Restaurant",               "cuisine": "North Indian", "lat": 26.9085, "lon": 75.7969},
        {"id": -105, "name": "Bar Palladio",                   "cuisine": "Italian", "lat": 26.9015, "lon": 75.8057},
        {"id": -106, "name": "Peacock Rooftop Restaurant",     "cuisine": "Multi-cuisine", "lat": 26.9228, "lon": 75.8236},
        {"id": -107, "name": "Suvarna Mahal",                  "cuisine": "Rajasthani", "lat": 26.9132, "lon": 75.8139},
        {"id": -108, "name": "Four Seasons",                   "cuisine": "Indian", "lat": 26.9074, "lon": 75.7891},
    ],

    "delhi": [
        {"id": -201, "name": "Indian Accent",                  "cuisine": "Modern Indian", "lat": 28.5433, "lon": 77.1893},
        {"id": -202, "name": "Karim's Jama Masjid",           "cuisine": "Mughlai", "lat": 28.6505, "lon": 77.2331},
        {"id": -203, "name": "Bukhara at ITC Maurya",          "cuisine": "North-West Frontier", "lat": 28.5988, "lon": 77.1711},
        {"id": -204, "name": "Paranthe Wali Gali",             "cuisine": "Street Food", "lat": 28.6549, "lon": 77.2316},
        {"id": -205, "name": "Saravana Bhavan",                "cuisine": "South Indian", "lat": 28.6353, "lon": 77.2250},
        {"id": -206, "name": "Gudluck Restaurant",             "cuisine": "Indian", "lat": 28.6392, "lon": 77.2186},
        {"id": -207, "name": "The Spice Route",                "cuisine": "Asian", "lat": 28.6224, "lon": 77.2130},
        {"id": -208, "name": "Dilli Haat Foodcourt",           "cuisine": "Regional Indian", "lat": 28.5721, "lon": 77.2047},
    ],

    "new delhi": [
        {"id": -211, "name": "Indian Accent",                  "cuisine": "Modern Indian", "lat": 28.5433, "lon": 77.1893},
        {"id": -212, "name": "Karim's Jama Masjid",           "cuisine": "Mughlai", "lat": 28.6505, "lon": 77.2331},
        {"id": -213, "name": "Paranthe Wali Gali",             "cuisine": "Street Food", "lat": 28.6549, "lon": 77.2316},
        {"id": -214, "name": "Bukhara at ITC Maurya",          "cuisine": "North-West Frontier", "lat": 28.5988, "lon": 77.1711},
        {"id": -215, "name": "Saravana Bhavan Connaught Place","cuisine": "South Indian", "lat": 28.6329, "lon": 77.2197},
        {"id": -216, "name": "Diggin Cafe",                    "cuisine": "Continental", "lat": 28.5950, "lon": 77.2098},
    ],

    "mumbai": [
        {"id": -301, "name": "Trishna",                        "cuisine": "Seafood", "lat": 18.9329, "lon": 72.8350},
        {"id": -302, "name": "Khyber Restaurant",              "cuisine": "North Indian", "lat": 18.9249, "lon": 72.8316},
        {"id": -303, "name": "Leopold Cafe",                   "cuisine": "Continental", "lat": 18.9228, "lon": 72.8316},
        {"id": -304, "name": "Mohammad Ali Road Food Stalls",  "cuisine": "Street Food", "lat": 18.9630, "lon": 72.8350},
        {"id": -305, "name": "Bastian Worli",                  "cuisine": "Seafood", "lat": 19.0097, "lon": 72.8178},
        {"id": -306, "name": "Bademiya",                       "cuisine": "Mughlai", "lat": 18.9270, "lon": 72.8315},
        {"id": -307, "name": "The Table",                      "cuisine": "European", "lat": 18.9225, "lon": 72.8327},
        {"id": -308, "name": "Mahesh Lunch Home",              "cuisine": "Seafood", "lat": 18.9240, "lon": 72.8310},
    ],

    "agra": [
        {"id": -401, "name": "Pind Balluchi",                  "cuisine": "North Indian", "lat": 27.1767, "lon": 78.0081},
        {"id": -402, "name": "Esphahan at Oberoi Amarvilas",   "cuisine": "Indian", "lat": 27.1703, "lon": 78.0433},
        {"id": -403, "name": "Pinch of Spice",                 "cuisine": "North Indian", "lat": 27.1890, "lon": 78.0057},
        {"id": -404, "name": "Dasaprakash",                    "cuisine": "South Indian", "lat": 27.1786, "lon": 78.0051},
        {"id": -405, "name": "Mama Chicken Mama Franky",       "cuisine": "Indian", "lat": 27.1770, "lon": 78.0099},
        {"id": -406, "name": "Bon Ton Restaurant",             "cuisine": "Continental", "lat": 27.1805, "lon": 78.0052},
    ],

    "udaipur": [
        {"id": -501, "name": "Ambrai Ghat Restaurant",         "cuisine": "Rajasthani", "lat": 24.5764, "lon": 73.6855},
        {"id": -502, "name": "Natraj Dining Hall",             "cuisine": "Indian", "lat": 24.5854, "lon": 73.7129},
        {"id": -503, "name": "Millets of Mewar",               "cuisine": "Organic", "lat": 24.5767, "lon": 73.6837},
        {"id": -504, "name": "1559 AD Restaurant",             "cuisine": "Rajasthani", "lat": 24.5776, "lon": 73.6910},
        {"id": -505, "name": "Savage Garden",                  "cuisine": "Continental", "lat": 24.5787, "lon": 73.6893},
        {"id": -506, "name": "Upre by 1522",                   "cuisine": "Multi-cuisine", "lat": 24.5772, "lon": 73.6869},
    ],

    "jodhpur": [
        {"id": -601, "name": "On the Rocks",                   "cuisine": "Indian", "lat": 26.2938, "lon": 73.0340},
        {"id": -602, "name": "Indique Rooftop",                "cuisine": "Rajasthani", "lat": 26.2989, "lon": 73.0156},
        {"id": -603, "name": "Gypsy Restaurant",               "cuisine": "Indian", "lat": 26.2871, "lon": 73.0353},
        {"id": -604, "name": "Stepwell Cafe",                  "cuisine": "Cafe", "lat": 26.2951, "lon": 73.0289},
        {"id": -605, "name": "Nirvana Restaurant",             "cuisine": "Multi-cuisine", "lat": 26.2953, "lon": 73.0176},
    ],

    "varanasi": [
        {"id": -701, "name": "Baati Chokha",                   "cuisine": "Bihari-UP", "lat": 25.3176, "lon": 83.0066},
        {"id": -702, "name": "Aadha-Aadha Restaurant",         "cuisine": "Indian", "lat": 25.3121, "lon": 83.0054},
        {"id": -703, "name": "Kashi Chaat Bhandar",            "cuisine": "Street Food", "lat": 25.3198, "lon": 83.0023},
        {"id": -704, "name": "Megu Japanese Cuisine",          "cuisine": "Japanese", "lat": 25.3090, "lon": 82.9870},
        {"id": -705, "name": "Pizzeria Vatika Restaurant",     "cuisine": "Continental", "lat": 25.3085, "lon": 82.9869},
    ],

    "goa": [
        {"id": -801, "name": "Fisherman's Wharf",              "cuisine": "Goan Seafood", "lat": 15.2993, "lon": 74.1240},
        {"id": -802, "name": "Gunpowder Assagao",              "cuisine": "South Indian", "lat": 15.5493, "lon": 73.7663},
        {"id": -803, "name": "Thalassa Greek Taverna",         "cuisine": "Greek", "lat": 15.5997, "lon": 73.7414},
        {"id": -804, "name": "Baba Au Rhum",                   "cuisine": "Goan Fusion", "lat": 15.5486, "lon": 73.7687},
        {"id": -805, "name": "Calamari Beach Restaurant",      "cuisine": "Seafood", "lat": 15.5523, "lon": 73.7589},
        {"id": -806, "name": "Black Sheep Bistro",             "cuisine": "Contemporary", "lat": 15.4909, "lon": 73.8278},
    ],

    "bangalore": [
        {"id": -901, "name": "MTR Mavalli Tiffin Rooms",       "cuisine": "South Indian", "lat": 12.9516, "lon": 77.5857},
        {"id": -902, "name": "Vidyarthi Bhavan",               "cuisine": "South Indian", "lat": 12.9499, "lon": 77.5849},
        {"id": -903, "name": "Karavalli",                      "cuisine": "Coastal Indian", "lat": 12.9747, "lon": 77.6229},
        {"id": -904, "name": "Fatty Bao",                      "cuisine": "Asian", "lat": 12.9698, "lon": 77.6499},
        {"id": -905, "name": "Toit Brewpub",                   "cuisine": "Continental", "lat": 12.9895, "lon": 77.6418},
        {"id": -906, "name": "Brahmin's Coffee Bar",           "cuisine": "South Indian", "lat": 12.9667, "lon": 77.6001},
    ],

    "bengaluru": [
        {"id": -911, "name": "MTR Mavalli Tiffin Rooms",       "cuisine": "South Indian", "lat": 12.9516, "lon": 77.5857},
        {"id": -912, "name": "Vidyarthi Bhavan",               "cuisine": "South Indian", "lat": 12.9499, "lon": 77.5849},
        {"id": -913, "name": "Karavalli",                      "cuisine": "Coastal", "lat": 12.9747, "lon": 77.6229},
        {"id": -914, "name": "Toit Brewpub",                   "cuisine": "Continental", "lat": 12.9895, "lon": 77.6418},
    ],

    "hyderabad": [
        {"id": -1001, "name": "Chutneys",                      "cuisine": "South Indian", "lat": 17.4399, "lon": 78.4983},
        {"id": -1002, "name": "Paradise Restaurant",           "cuisine": "Biryani", "lat": 17.4450, "lon": 78.5050},
        {"id": -1003, "name": "Hotel Shadab",                  "cuisine": "Hyderabadi", "lat": 17.3613, "lon": 78.4834},
        {"id": -1004, "name": "Bawarchi",                      "cuisine": "Mughlai", "lat": 17.4416, "lon": 78.4956},
        {"id": -1005, "name": "Farzi Cafe",                    "cuisine": "Modern Indian", "lat": 17.4157, "lon": 78.4685},
        {"id": -1006, "name": "Jewel of Nizam",                "cuisine": "Hyderabadi", "lat": 17.4170, "lon": 78.4541},
    ],

    "chennai": [
        {"id": -1101, "name": "Saravana Bhavan",               "cuisine": "South Indian", "lat": 13.0560, "lon": 80.2460},
        {"id": -1102, "name": "Murugan Idli Shop",             "cuisine": "South Indian", "lat": 13.0476, "lon": 80.2185},
        {"id": -1103, "name": "Junior Kuppanna",               "cuisine": "Chettinad", "lat": 13.0674, "lon": 80.2614},
        {"id": -1104, "name": "The Great Kabab Factory",       "cuisine": "North Indian", "lat": 13.0076, "lon": 80.2627},
        {"id": -1105, "name": "Peshwari ITC Grand Chola",      "cuisine": "North-West Frontier", "lat": 13.0017, "lon": 80.2552},
    ],

    "kolkata": [
        {"id": -1201, "name": "Peter Cat",                     "cuisine": "Continental", "lat": 22.5558, "lon": 88.3484},
        {"id": -1202, "name": "Kewpie's",                      "cuisine": "Bengali", "lat": 22.5413, "lon": 88.3494},
        {"id": -1203, "name": "6 Ballygunge Place",            "cuisine": "Bengali", "lat": 22.5272, "lon": 88.3620},
        {"id": -1204, "name": "Arsalan",                       "cuisine": "Biryani", "lat": 22.5172, "lon": 88.4072},
        {"id": -1205, "name": "Oh! Calcutta",                  "cuisine": "Bengali Seafood", "lat": 22.5406, "lon": 88.3592},
        {"id": -1206, "name": "Mocambo",                       "cuisine": "Continental", "lat": 22.5614, "lon": 88.3544},
    ],

    "kochi": [
        {"id": -1301, "name": "The Rice Boat",                 "cuisine": "Seafood", "lat": 9.9677, "lon": 76.2745},
        {"id": -1302, "name": "Fort House Restaurant",         "cuisine": "Kerala", "lat": 9.9631, "lon": 76.2500},
        {"id": -1303, "name": "Kashi Art Cafe",                "cuisine": "Cafe", "lat": 9.9634, "lon": 76.2501},
        {"id": -1304, "name": "Dal Roti",                      "cuisine": "North Indian", "lat": 9.9789, "lon": 76.2988},
        {"id": -1305, "name": "Oceanos Restaurant",            "cuisine": "Seafood", "lat": 9.9618, "lon": 76.2488},
    ],

    "mysore": [
        {"id": -1401, "name": "Lalitha Mahal Palace Restaurant","cuisine": "Indian", "lat": 12.2993, "lon": 76.6812},
        {"id": -1402, "name": "Hotel Dasaprakash",             "cuisine": "South Indian", "lat": 12.3084, "lon": 76.6431},
        {"id": -1403, "name": "Tiger Trail",                   "cuisine": "Multi-cuisine", "lat": 12.3082, "lon": 76.6391},
    ],

    "mysuru": [
        {"id": -1411, "name": "Lalitha Mahal Palace Restaurant","cuisine": "Indian", "lat": 12.2993, "lon": 76.6812},
        {"id": -1412, "name": "Hotel Dasaprakash",             "cuisine": "South Indian", "lat": 12.3084, "lon": 76.6431},
        {"id": -1413, "name": "Tiger Trail",                   "cuisine": "Multi-cuisine", "lat": 12.3082, "lon": 76.6391},
    ],

    "amritsar": [
        {"id": -1501, "name": "Kesar Da Dhaba",                "cuisine": "Punjabi", "lat": 31.6340, "lon": 74.8723},
        {"id": -1502, "name": "Crystal Restaurant",            "cuisine": "Punjabi", "lat": 31.6340, "lon": 74.8719},
        {"id": -1503, "name": "Bharawan Da Dhaba",             "cuisine": "Punjabi", "lat": 31.6352, "lon": 74.8771},
        {"id": -1504, "name": "Brothers Dhaba",                "cuisine": "Punjabi", "lat": 31.6335, "lon": 74.8755},
    ],

    "shimla": [
        {"id": -1601, "name": "Cafe Simla Times",              "cuisine": "Continental", "lat": 31.1048, "lon": 77.1734},
        {"id": -1602, "name": "Ashiana Restaurant",            "cuisine": "Indian", "lat": 31.1028, "lon": 77.1697},
        {"id": -1603, "name": "Eighteen71 Cookhouse & Bar",    "cuisine": "Multi-cuisine", "lat": 31.1050, "lon": 77.1741},
    ],

    "manali": [
        {"id": -1701, "name": "Johnson Lodge Cafe",            "cuisine": "Continental", "lat": 32.2396, "lon": 77.1887},
        {"id": -1702, "name": "Drifters Inn",                  "cuisine": "Multi-cuisine", "lat": 32.2413, "lon": 77.1868},
        {"id": -1703, "name": "Cafe 1947",                     "cuisine": "Italian", "lat": 32.2407, "lon": 77.1894},
    ],

    "rishikesh": [
        {"id": -1801, "name": "Little Buddha Cafe",            "cuisine": "Continental", "lat": 30.1014, "lon": 78.3191},
        {"id": -1802, "name": "Beatles Cafe",                  "cuisine": "Cafe", "lat": 30.1028, "lon": 78.3178},
        {"id": -1803, "name": "Bhandari Swiss Cottage Restaurant","cuisine": "Indian", "lat": 30.0882, "lon": 78.3166},
    ],

    "haridwar": [
        {"id": -1901, "name": "Mohan Ji Ki Mashoor Dukaan",    "cuisine": "Satvik", "lat": 29.9457, "lon": 78.1642},
        {"id": -1902, "name": "Big Ben Restaurant",            "cuisine": "Indian", "lat": 29.9481, "lon": 78.1582},
        {"id": -1903, "name": "Chotiwala Restaurant",          "cuisine": "Indian", "lat": 29.9325, "lon": 78.1752},
    ],

    "pune": [
        {"id": -2001, "name": "Shabree Restaurant",            "cuisine": "Maharashtrian", "lat": 18.5204, "lon": 73.8567},
        {"id": -2002, "name": "Malaka Spice",                  "cuisine": "Asian", "lat": 18.5298, "lon": 73.8483},
        {"id": -2003, "name": "Cafe Peter",                    "cuisine": "Continental", "lat": 18.5189, "lon": 73.8553},
        {"id": -2004, "name": "Kayani Bakery",                 "cuisine": "Bakery", "lat": 18.5213, "lon": 73.8680},
    ],

    "ahmedabad": [
        {"id": -2101, "name": "Swati Snacks",                  "cuisine": "Gujarati", "lat": 23.0439, "lon": 72.5657},
        {"id": -2102, "name": "Agashiye",                      "cuisine": "Gujarati Thali", "lat": 23.0221, "lon": 72.5714},
        {"id": -2103, "name": "Green House Restaurant",        "cuisine": "Vegetarian", "lat": 23.0353, "lon": 72.5627},
        {"id": -2104, "name": "Vishalla",                      "cuisine": "Gujarati Village", "lat": 22.9945, "lon": 72.5696},
    ],

    # ── INTERNATIONAL ────────────────────────────────────────────

    "paris": [
        {"id": -3001, "name": "Le Comptoir du Relais",         "cuisine": "French Bistro", "lat": 48.8539, "lon": 2.3388},
        {"id": -3002, "name": "Septime",                       "cuisine": "Modern French", "lat": 48.8529, "lon": 2.3780},
        {"id": -3003, "name": "L'As du Fallafel",              "cuisine": "Middle Eastern", "lat": 48.8573, "lon": 2.3528},
        {"id": -3004, "name": "Bouillon Chartier",             "cuisine": "Classic French", "lat": 48.8727, "lon": 2.3449},
        {"id": -3005, "name": "Breizh Cafe",                   "cuisine": "Crepes", "lat": 48.8598, "lon": 2.3594},
        {"id": -3006, "name": "Au Passage",                    "cuisine": "Modern French", "lat": 48.8587, "lon": 2.3648},
    ],

    "london": [
        {"id": -3101, "name": "Dishoom King's Cross",          "cuisine": "Irani Cafe", "lat": 51.5359, "lon": -0.1218},
        {"id": -3102, "name": "Barrafina",                     "cuisine": "Spanish Tapas", "lat": 51.5136, "lon": -0.1256},
        {"id": -3103, "name": "Gymkhana",                      "cuisine": "Indian", "lat": 51.5083, "lon": -0.1421},
        {"id": -3104, "name": "Sketch",                        "cuisine": "Modern European", "lat": 51.5121, "lon": -0.1417},
        {"id": -3105, "name": "St. John Smithfield",           "cuisine": "British", "lat": 51.5200, "lon": -0.1014},
    ],

    "new york": [
        {"id": -3201, "name": "Katz's Delicatessen",           "cuisine": "Jewish Deli", "lat": 40.7223, "lon": -73.9873},
        {"id": -3202, "name": "Per Se",                        "cuisine": "Contemporary American", "lat": 40.7682, "lon": -73.9843},
        {"id": -3203, "name": "Juliana's Pizza",               "cuisine": "Pizza", "lat": 40.7027, "lon": -73.9895},
        {"id": -3204, "name": "Shake Shack Madison Square",    "cuisine": "American", "lat": 40.7418, "lon": -73.9881},
        {"id": -3205, "name": "Le Bernardin",                  "cuisine": "French Seafood", "lat": 40.7614, "lon": -73.9827},
    ],

    "tokyo": [
        {"id": -3301, "name": "Sukiyabashi Jiro Honten",       "cuisine": "Sushi", "lat": 35.6745, "lon": 139.7664},
        {"id": -3302, "name": "Ichiran Shinjuku",              "cuisine": "Ramen", "lat": 35.6938, "lon": 139.7015},
        {"id": -3303, "name": "Tsukiji Outer Market",          "cuisine": "Seafood", "lat": 35.6655, "lon": 139.7707},
        {"id": -3304, "name": "Tempura Kondo",                 "cuisine": "Tempura", "lat": 35.6719, "lon": 139.7337},
        {"id": -3305, "name": "Kyubey",                        "cuisine": "Sushi", "lat": 35.6789, "lon": 139.7598},
    ],

    "dubai": [
        {"id": -3401, "name": "Al Mahara at Burj Al Arab",     "cuisine": "Seafood", "lat": 25.1412, "lon": 55.1852},
        {"id": -3402, "name": "Ravi Restaurant",               "cuisine": "Pakistani", "lat": 25.2621, "lon": 55.2999},
        {"id": -3403, "name": "Zuma Dubai",                    "cuisine": "Japanese", "lat": 25.2109, "lon": 55.2793},
        {"id": -3404, "name": "Al Fanar Restaurant",           "cuisine": "Emirati", "lat": 25.2152, "lon": 55.2924},
        {"id": -3405, "name": "Nobu at Atlantis",              "cuisine": "Japanese-Peruvian", "lat": 25.1317, "lon": 55.1173},
    ],

    "singapore": [
        {"id": -3501, "name": "Hawker Chan",                   "cuisine": "Singaporean", "lat": 1.3011, "lon": 103.8404},
        {"id": -3502, "name": "Newton Food Centre",            "cuisine": "Hawker", "lat": 1.3065, "lon": 103.8374},
        {"id": -3503, "name": "Violet Oon Satay Bar",          "cuisine": "Nonya", "lat": 1.2834, "lon": 103.8607},
        {"id": -3504, "name": "Long Beach Seafood",            "cuisine": "Seafood", "lat": 1.2974, "lon": 103.8628},
    ],

    "bangkok": [
        {"id": -3601, "name": "Nahm",                          "cuisine": "Thai", "lat": 13.7255, "lon": 100.5310},
        {"id": -3602, "name": "Jay Fai",                       "cuisine": "Street Thai", "lat": 13.7512, "lon": 100.5018},
        {"id": -3603, "name": "Gaggan Anand",                  "cuisine": "Indian Progressive", "lat": 13.7500, "lon": 100.5360},
        {"id": -3604, "name": "Thipsamai Pad Thai",            "cuisine": "Thai", "lat": 13.7556, "lon": 100.5051},
    ],

    "bali": [
        {"id": -3701, "name": "Locavore",                      "cuisine": "Modern Indonesian", "lat": -8.5069, "lon": 115.2625},
        {"id": -3702, "name": "Naughty Nuri's Ubud",           "cuisine": "BBQ", "lat": -8.5069, "lon": 115.2611},
        {"id": -3703, "name": "Sardine Seminyak",              "cuisine": "Seafood", "lat": -8.6729, "lon": 115.1500},
        {"id": -3704, "name": "Merah Putih",                   "cuisine": "Indonesian", "lat": -8.6770, "lon": 115.1605},
    ],

    "rome": [
        {"id": -3801, "name": "Da Enzo al 29",                 "cuisine": "Roman", "lat": 41.8893, "lon": 12.4707},
        {"id": -3802, "name": "Tonnarello",                    "cuisine": "Roman", "lat": 41.8905, "lon": 12.4699},
        {"id": -3803, "name": "Supplì Roma",                   "cuisine": "Street Food", "lat": 41.8963, "lon": 12.4698},
        {"id": -3804, "name": "Borghese Gallery Cafe",         "cuisine": "Italian", "lat": 41.9139, "lon": 12.4920},
    ],

    "barcelona": [
        {"id": -3901, "name": "Bar Pinotxo",                   "cuisine": "Catalan", "lat": 41.3797, "lon": 2.1730},
        {"id": -3902, "name": "Tickets",                       "cuisine": "Modern Spanish", "lat": 41.3746, "lon": 2.1550},
        {"id": -3903, "name": "El Xampanyet",                  "cuisine": "Tapas", "lat": 41.3840, "lon": 2.1836},
        {"id": -3904, "name": "Bodega Sepúllveda",             "cuisine": "Spanish", "lat": 41.3813, "lon": 2.1524},
    ],

    "amsterdam": [
        {"id": -4001, "name": "Rijks Restaurant",              "cuisine": "Dutch Modern", "lat": 52.3600, "lon": 4.8852},
        {"id": -4002, "name": "De Kas",                        "cuisine": "Farm-to-Table", "lat": 52.3575, "lon": 4.9271},
        {"id": -4003, "name": "Foodhallen",                    "cuisine": "Food Market", "lat": 52.3629, "lon": 4.8687},
        {"id": -4004, "name": "Wil Graanstra Friteshuis",      "cuisine": "Dutch", "lat": 52.3743, "lon": 4.8977},
    ],

    "istanbul": [
        {"id": -4101, "name": "Çiya Sofrası",                  "cuisine": "Anatolian", "lat": 41.0079, "lon": 29.0163},
        {"id": -4102, "name": "Karaköy Güllüoğlu",            "cuisine": "Baklava & Turkish", "lat": 41.0210, "lon": 28.9731},
        {"id": -4103, "name": "Mikla Restaurant",              "cuisine": "Modern Turkish", "lat": 41.0322, "lon": 28.9786},
        {"id": -4104, "name": "Balıkçı Sabahattin",           "cuisine": "Seafood", "lat": 41.0015, "lon": 28.9733},
    ],

    "new york city": [
        {"id": -3211, "name": "Katz's Delicatessen",           "cuisine": "Jewish Deli", "lat": 40.7223, "lon": -73.9873},
        {"id": -3212, "name": "Per Se",                        "cuisine": "Contemporary American", "lat": 40.7682, "lon": -73.9843},
        {"id": -3213, "name": "Le Bernardin",                  "cuisine": "French Seafood", "lat": 40.7614, "lon": -73.9827},
        {"id": -3214, "name": "Shake Shack Madison Square",    "cuisine": "American", "lat": 40.7418, "lon": -73.9881},
    ],

    "hong kong": [
        {"id": -4201, "name": "Tim Ho Wan",                    "cuisine": "Dim Sum", "lat": 22.3193, "lon": 114.1694},
        {"id": -4202, "name": "Mak's Noodle",                  "cuisine": "Cantonese", "lat": 22.2799, "lon": 114.1588},
        {"id": -4203, "name": "Chicken HOF & Soju",            "cuisine": "Korean", "lat": 22.2820, "lon": 114.1635},
        {"id": -4204, "name": "Yat Lok Restaurant",            "cuisine": "Cantonese", "lat": 22.2840, "lon": 114.1564},
    ],

    "seoul": [
        {"id": -4301, "name": "Gwangjang Market",              "cuisine": "Korean Street Food", "lat": 37.5700, "lon": 126.9999},
        {"id": -4302, "name": "Jungsik",                       "cuisine": "Modern Korean", "lat": 37.5316, "lon": 127.0014},
        {"id": -4303, "name": "Tosokchon Samgyetang",          "cuisine": "Korean", "lat": 37.5842, "lon": 126.9742},
        {"id": -4304, "name": "Maple Tree House",              "cuisine": "Korean BBQ", "lat": 37.5385, "lon": 127.0025},
    ],

    "sydney": [
        {"id": -4401, "name": "Quay Restaurant",               "cuisine": "Modern Australian", "lat": -33.8584, "lon": 151.2070},
        {"id": -4402, "name": "The Rocks Markets Food Stalls", "cuisine": "Australian", "lat": -33.8592, "lon": 151.2083},
        {"id": -4403, "name": "Tetsuya's",                     "cuisine": "Japanese-French", "lat": -33.8767, "lon": 151.2069},
        {"id": -4404, "name": "Bennelong",                     "cuisine": "Australian", "lat": -33.8568, "lon": 151.2153},
    ],

    "cairo": [
        {"id": -4501, "name": "Koshary Abou Tarek",            "cuisine": "Egyptian", "lat": 30.0573, "lon": 31.2437},
        {"id": -4502, "name": "Nile Floating Restaurants",     "cuisine": "Egyptian", "lat": 30.0640, "lon": 31.2280},
        {"id": -4503, "name": "Sequoia",                       "cuisine": "Mediterranean", "lat": 30.0745, "lon": 31.2150},
    ],

    "nairobi": [
        {"id": -4601, "name": "Carnivore Restaurant",          "cuisine": "African BBQ", "lat": -1.3297, "lon": 36.7825},
        {"id": -4602, "name": "Tamarind Nairobi",              "cuisine": "Seafood", "lat": -1.2757, "lon": 36.8015},
        {"id": -4603, "name": "Talisman Restaurant",           "cuisine": "Fusion", "lat": -1.2868, "lon": 36.7844},
    ],

    "cape town": [
        {"id": -4701, "name": "The Test Kitchen",              "cuisine": "Modern South African", "lat": -33.9282, "lon": 18.4194},
        {"id": -4702, "name": "La Colombe",                    "cuisine": "French-Asian", "lat": -34.0255, "lon": 18.4150},
        {"id": -4703, "name": "Harbour House",                 "cuisine": "Seafood", "lat": -33.9080, "lon": 18.4168},
    ],

    "rio de janeiro": [
        {"id": -4801, "name": "Confeitaria Colombo",           "cuisine": "Brazilian", "lat": -22.9068, "lon": -43.1787},
        {"id": -4802, "name": "Churrascaria Palace",           "cuisine": "Brazilian BBQ", "lat": -22.9707, "lon": -43.1884},
        {"id": -4803, "name": "Aprazivel",                     "cuisine": "Brazilian", "lat": -22.9220, "lon": -43.1820},
    ],

    "mexico city": [
        {"id": -4901, "name": "Pujol",                         "cuisine": "Mexican Fine Dining", "lat": 19.4322, "lon": -99.1900},
        {"id": -4902, "name": "El Cardenal",                   "cuisine": "Mexican Traditional", "lat": 19.4326, "lon": -99.1319},
        {"id": -4903, "name": "Taqueria Los Parados",          "cuisine": "Tacos", "lat": 19.4222, "lon": -99.1534},
    ],
}


def get_curated_restaurants(city_name: str) -> List[Dict[str, Any]]:
    """Return curated restaurant list for a city, or empty list."""
    return _CURATED.get(city_name.strip().lower(), [])
