from utils.normalization import normalize_name

def test():
    cases = [
        ("Musée des Arts Décoratifs", "musee des arts decoratifs"),
        ("Sainte-Chapelle", "sainte chapelle"),
        ("Avenue des Champs-Élysées", "avenue des champs elysees"),
        ("   Extra   Spaces   ", "extra spaces"),
        ("Special! @#$% Characters", "special characters"),
        ("UPPER CASE", "upper case"),
        ("Multiple Words in Indore", "multiple words in indore"),
    ]
    
    for input_str, expected in cases:
        result = normalize_name(input_str)
        print(f"Input:    {input_str}")
        print(f"Expected: {expected}")
        print(f"Result:   {result}")
        assert result == expected, f"Failed for {input_str}"
        print("Success!")
        print("-" * 20)

if __name__ == "__main__":
    test()
