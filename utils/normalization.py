import unicodedata
import re

def normalize_name(name: str) -> str:
    """
    Canonical Name Normalization:
    - Unicode NFKD normalize (decomposes characters)
    - Strip accents
    - Lowercase
    - Remove non-alphanumeric characters
    - Collapse multiple spaces into one
    """
    if not name:
        return ""
    
    # Decompose unicode characters (e.g., é -> e + ´)
    name = unicodedata.normalize('NFKD', name)
    
    # Strip non-spacing marks (accents)
    name = "".join([c for c in name if not unicodedata.combining(c)])
    
    # Lowercase
    name = name.lower()
    
    # Replace non-alphanumeric with space
    name = re.sub(r'[^a-z0-9]', ' ', name)
    
    # Collapse spaces and strip
    name = " ".join(name.split())
    
    return name
