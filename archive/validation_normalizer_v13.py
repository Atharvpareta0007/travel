"""
V13.0 Validation Normalizer
Ensures consistent itinerary structure for validation.
"""

from typing import Dict, List, Any, Union

def normalize_itinerary(result: Union[Dict[str, Any], List[Dict[str, Any]]], city: str) -> Dict[str, Any]:
    """
    Normalize itinerary structure for validation.
    
    Ensures the result has the expected format:
    {
        "city": "...",
        "days": [
            {
                "day": 1,
                "activities": [...]
            }
        ]
    }
    
    Args:
        result: Itinerary result (dict or list)
        city: City name for normalization
        
    Returns:
        Normalized itinerary dictionary
    """
    print(f" Normalizing itinerary structure for {city}")
    
    # Case 1: Result is a list (days only)
    if isinstance(result, list):
        print(f"  Converting list to dict format")
        normalized_days = []
        for i, day in enumerate(result, 1):
            if isinstance(day, dict):
                normalized_day = day.copy()
                normalized_day["day"] = i
                if "activities" not in normalized_day:
                    normalized_day["activities"] = day.get("activities", [])
                normalized_days.append(normalized_day)
            else:
                # Create day structure from non-dict
                normalized_days.append({
                    "day": i,
                    "activities": []
                })
        
        normalized = {
            "city": city,
            "days": normalized_days
        }
        return normalized
    
    # Case 2: Result is already a dict
    if isinstance(result, dict):
        print(f"  Ensuring dict has required fields")
        normalized = result.copy()
        
        # Ensure city field exists
        if "city" not in normalized:
            normalized["city"] = city
        
        # Ensure days field exists and is properly formatted
        if "days" not in normalized:
            normalized["days"] = []
        
        days_data = normalized["days"]
        if not isinstance(days_data, list):
            print(f"  Converting days field to list")
            days_data = [days_data]
        
        # Normalize each day
        normalized_days = []
        for i, day in enumerate(days_data, 1):
            if isinstance(day, dict):
                normalized_day = day.copy()
                
                # Ensure day number
                if "day" not in normalized_day:
                    normalized_day["day"] = i
                
                # Ensure activities field exists
                if "activities" not in normalized_day:
                    # Try to extract activities from other fields
                    activities = []
                    
                    # Check for common activity field names
                    for field in ["activities", "pois", "items", "schedule"]:
                        if field in normalized_day and isinstance(normalized_day[field], list):
                            activities = normalized_day[field]
                            break
                    
                    normalized_day["activities"] = activities
                
                normalized_days.append(normalized_day)
            else:
                # Create day structure from non-dict
                normalized_days.append({
                    "day": i,
                    "activities": []
                })
        
        normalized["days"] = normalized_days
        return normalized
    
    # Case 3: Invalid format
    print(f"  Invalid result format, creating default structure")
    return {
        "city": city,
        "days": []
    }

def validate_itinerary_structure(itinerary: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate that itinerary has the correct structure.
    
    Args:
        itinerary: Itinerary dictionary
        
    Returns:
        Validation result
    """
    issues = []
    
    # Check required fields
    if "city" not in itinerary:
        issues.append("Missing 'city' field")
    
    if "days" not in itinerary:
        issues.append("Missing 'days' field")
    elif not isinstance(itinerary["days"], list):
        issues.append("'days' field must be a list")
    
    # Check day structure
    if "days" in itinerary and isinstance(itinerary["days"], list):
        for i, day in enumerate(itinerary["days"]):
            if not isinstance(day, dict):
                issues.append(f"Day {i+1} must be a dictionary")
                continue
            
            if "day" not in day:
                issues.append(f"Day {i+1} missing 'day' field")
            
            if "activities" not in day:
                issues.append(f"Day {i+1} missing 'activities' field")
            elif not isinstance(day["activities"], list):
                issues.append(f"Day {i+1} 'activities' must be a list")
    
    return {
        "valid": len(issues) == 0,
        "issues": issues
    }

def normalize_and_validate(result: Union[Dict[str, Any], List[Dict[str, Any]]], city: str) -> Dict[str, Any]:
    """
    Normalize and validate itinerary in one step.
    
    Args:
        result: Itinerary result
        city: City name
        
    Returns:
        Normalized and validated itinerary
    """
    # Normalize structure
    normalized = normalize_itinerary(result, city)
    
    # Validate structure
    validation = validate_itinerary_structure(normalized)
    
    if not validation["valid"]:
        print(f"  ⚠️ Validation issues: {validation['issues']}")
    
    return normalized

# Global functions for easy import
def ensure_valid_itinerary_structure(result: Union[Dict[str, Any], List[Dict[str, Any]]], city: str) -> Dict[str, Any]:
    """Ensure itinerary has valid structure."""
    return normalize_and_validate(result, city)
