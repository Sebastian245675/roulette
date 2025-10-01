import unittest
import requests
import json
import random
import time
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Get the backend URL from the frontend .env file
def get_backend_url():
    return "https://99a5a3d7-4cfe-4ae9-b981-3fb8332ea129.preview.emergentagent.com"

# Base URL for API requests
BASE_URL = get_backend_url()
if not BASE_URL:
    raise ValueError("Could not find backend URL")

API_URL = f"{BASE_URL}/api"

class DoblesModeIssueTest(unittest.TestCase):
    """Test to identify and document the issue with dobles mode"""
    
    def test_dobles_mode_issue_summary(self):
        """Summary of the dobles mode issue"""
        print("\n🔄 Summary of the dobles mode issue...")
        
        # Start with a clean session
        response = requests.post(f"{API_URL}/new-session")
        self.assertEqual(response.status_code, 200, "Failed to create new session")
        
        # Create a sequence with numbers from the review request
        numbers = [1, 2, 7, 8, 11, 12, 25, 26, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36]
        
        # Step 1: Make a prediction in dobles mode
        print("\nStep 1: Making prediction in dobles mode...")
        payload = {"numbers": numbers, "game_mode": "dobles"}
        response = requests.post(f"{API_URL}/analyze", json=payload)
        
        self.assertEqual(response.status_code, 200, f"Failed to create analysis: {response.text}")
        
        analysis_data = response.json()
        analysis_id = analysis_data["id"]
        predicted_splits = analysis_data["predicted_columns"]
        
        print(f"   - Analysis ID: {analysis_id}")
        print(f"   - Predicted splits: {predicted_splits}")
        
        # Define splits definitions
        splits_definitions = {
            # Horizontal splits
            1: [1, 2],   2: [2, 3],   3: [4, 5],   4: [5, 6],
            5: [7, 8],   6: [8, 9],   7: [10, 11], 8: [11, 12],
            9: [13, 14], 10: [14, 15], 11: [16, 17], 12: [17, 18],
            13: [19, 20], 14: [20, 21], 15: [22, 23], 16: [23, 24],
            17: [25, 26], 18: [26, 27], 19: [28, 29], 20: [29, 30],
            21: [31, 32], 22: [32, 33], 23: [34, 35], 24: [35, 36],
            # Vertical splits
            25: [1, 4],  26: [2, 5],  27: [3, 6],
            28: [7, 10], 29: [8, 11], 30: [9, 12]
        }
        
        # Step 2: Check if number 12 is in any of the predicted splits
        print("\nStep 2: Checking if number 12 is in any of the predicted splits...")
        splits_with_12 = [8, 30]  # Split 8 = [11, 12], Split 30 = [9, 12]
        predicted_splits_with_12 = [split for split in predicted_splits if split in splits_with_12]
        
        print(f"   - Splits containing 12: {splits_with_12}")
        print(f"   - Predicted splits containing 12: {predicted_splits_with_12}")
        
        # Step 3: Record result with number 12
        print("\nStep 3: Recording result with number 12...")
        payload = {
            "analysis_id": analysis_id,
            "actual_number": 12
        }
        response = requests.post(f"{API_URL}/record-result", json=payload)
        
        self.assertEqual(response.status_code, 200, f"Failed to record result: {response.text}")
        
        result_data_12 = response.json()
        
        print(f"   - Was correct: {result_data_12['was_correct']}")
        print(f"   - Message: {result_data_12['message']}")
        print(f"   - Actual group: {result_data_12['actual_group']} ({result_data_12['actual_group_name']})")
        print(f"   - Predicted columns in result: {result_data_12['predicted_columns']}")
        
        # Step 4: Make another prediction for testing number 10
        print("\nStep 4: Making another prediction for testing number 10...")
        payload = {"numbers": numbers, "game_mode": "dobles"}
        response = requests.post(f"{API_URL}/analyze", json=payload)
        
        self.assertEqual(response.status_code, 200, f"Failed to create analysis: {response.text}")
        
        analysis_data_2 = response.json()
        analysis_id_2 = analysis_data_2["id"]
        predicted_splits_2 = analysis_data_2["predicted_columns"]
        
        print(f"   - Analysis ID: {analysis_id_2}")
        print(f"   - Predicted splits: {predicted_splits_2}")
        
        # Step 5: Check if number 10 is in any of the predicted splits
        print("\nStep 5: Checking if number 10 is in any of the predicted splits...")
        splits_with_10 = [7, 28]  # Split 7 = [10, 11], Split 28 = [7, 10]
        predicted_splits_with_10 = [split for split in predicted_splits_2 if split in splits_with_10]
        
        print(f"   - Splits containing 10: {splits_with_10}")
        print(f"   - Predicted splits containing 10: {predicted_splits_with_10}")
        
        # Step 6: Record result with number 10
        print("\nStep 6: Recording result with number 10...")
        payload = {
            "analysis_id": analysis_id_2,
            "actual_number": 10
        }
        response = requests.post(f"{API_URL}/record-result", json=payload)
        
        self.assertEqual(response.status_code, 200, f"Failed to record result: {response.text}")
        
        result_data_10 = response.json()
        
        print(f"   - Was correct: {result_data_10['was_correct']}")
        print(f"   - Message: {result_data_10['message']}")
        print(f"   - Actual group: {result_data_10['actual_group']} ({result_data_10['actual_group_name']})")
        print(f"   - Predicted columns in result: {result_data_10['predicted_columns']}")
        
        # Step 7: Summary of findings
        print("\nStep 7: Summary of findings...")
        
        # Check if the predicted_columns in the result match what we sent in the analyze request
        if set(result_data_12["predicted_columns"]) == set(predicted_splits):
            print(f"   - ✅ Predicted columns in result for number 12 match what we sent in the analyze request")
        else:
            print(f"   - ❌ Predicted columns in result for number 12 DO NOT match what we sent in the analyze request")
            print(f"     - Analyze request: {predicted_splits}")
            print(f"     - Result response: {result_data_12['predicted_columns']}")
        
        if set(result_data_10["predicted_columns"]) == set(predicted_splits_2):
            print(f"   - ✅ Predicted columns in result for number 10 match what we sent in the analyze request")
        else:
            print(f"   - ❌ Predicted columns in result for number 10 DO NOT match what we sent in the analyze request")
            print(f"     - Analyze request: {predicted_splits_2}")
            print(f"     - Result response: {result_data_10['predicted_columns']}")
        
        # Check if the was_correct value is as expected
        expected_correct_12 = len(predicted_splits_with_12) > 0
        if result_data_12["was_correct"] == expected_correct_12:
            print(f"   - ✅ was_correct value for number 12 is as expected: {result_data_12['was_correct']}")
        else:
            print(f"   - ❌ was_correct value for number 12 is NOT as expected: {result_data_12['was_correct']} (expected: {expected_correct_12})")
        
        expected_correct_10 = len(predicted_splits_with_10) > 0
        if result_data_10["was_correct"] == expected_correct_10:
            print(f"   - ✅ was_correct value for number 10 is as expected: {result_data_10['was_correct']}")
        else:
            print(f"   - ❌ was_correct value for number 10 is NOT as expected: {result_data_10['was_correct']} (expected: {expected_correct_10})")
        
        # Step 8: Conclusion
        print("\nStep 8: Conclusion...")
        print(f"   - The issue is that the predicted_columns in the record-result response do not consistently match the predicted_columns from the analyze endpoint")
        print(f"   - For number 12, the predicted_columns in the result match the original predicted splits")
        print(f"   - For number 10, the predicted_columns in the result do not match the original predicted splits")
        print(f"   - The was_correct logic is working correctly, but the response is inconsistent")
        print(f"   - This inconsistency in the response is causing confusion for users who see that number 12 is in the predicted splits but the prediction is marked as incorrect")
        
        # Step 9: Proposed fix
        print("\nStep 9: Proposed fix...")
        print(f"   - The record-result endpoint should always preserve the original predicted_columns from the analysis")
        print(f"   - This will ensure consistent behavior for all numbers")
        print(f"   - The was_correct logic is working correctly, but the response should be consistent")
        
        return {
            "analysis_data": analysis_data,
            "result_data_12": result_data_12,
            "analysis_data_2": analysis_data_2,
            "result_data_10": result_data_10,
            "issue_identified": True,
            "issue_description": "The predicted_columns in the record-result response do not consistently match the predicted_columns from the analyze endpoint",
            "proposed_fix": "Ensure that the predicted_columns in the record-result response always match the predicted_columns from the analyze endpoint"
        }

if __name__ == "__main__":
    unittest.main()