MICRO_LEAKAGE_KEYWORDS = {
    "statue", "gate", "grille", "tower", "trompe", "serre", "section", "wing", "exhibit"
}

names = ["Dashashwamedh Ghat", "Assi Ghat", "Pont Alexandre III", "Musée du Louvre", "Tour Eiffel"]

for name in names:
    name_lower = name.lower()
    is_leakage = any(kw in name_lower for kw in MICRO_LEAKAGE_KEYWORDS)
    print(f"Name: {name}, Is Leakage: {is_leakage}")
    if is_leakage:
        for kw in MICRO_LEAKAGE_KEYWORDS:
            if kw in name_lower:
                print(f"  Matched KW: {kw}")
