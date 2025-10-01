"""
This file contains a fix for the MongoDB document format issue in the roulette prediction API.
The issue is that MongoDB doesn't accept documents with numeric keys, but the column_frequencies
and ai_analysis dictionaries contain numeric keys.

This utility function can be used to convert all numeric keys in a dictionary to strings recursively.
"""

def convert_numeric_keys_to_strings(obj):
    """
    Recursively convert all numeric keys in a dictionary to strings.
    This is necessary for MongoDB which requires all keys to be strings.
    
    Args:
        obj: The object to convert (dict, list, or other)
        
    Returns:
        The converted object with all numeric keys as strings
    """
    if isinstance(obj, dict):
        new_dict = {}
        for k, v in obj.items():
            # Convert numeric keys to strings
            if isinstance(k, (int, float)):
                k = str(k)
            # Recursively convert values
            new_dict[k] = convert_numeric_keys_to_strings(v)
        return new_dict
    elif isinstance(obj, list):
        return [convert_numeric_keys_to_strings(item) for item in obj]
    else:
        return obj

# Example usage in server.py:
"""
# Before inserting into MongoDB, convert all numeric keys to strings
analysis_dict = convert_numeric_keys_to_strings(analysis.dict())
await db.roulette_analyses.insert_one(analysis_dict)
"""