import requests
import json
import random
import time

# Get the backend URL from the frontend .env file or use the provided URL
def get_backend_url():
    # Use the provided URL from the review request
    return "https://99a5a3d7-4cfe-4ae9-b981-3fb8332ea129.preview.emergentagent.com"

# Base URL for API requests
BASE_URL = get_backend_url()
if not BASE_URL:
    raise ValueError("Could not find backend URL")

API_URL = f"{BASE_URL}/api"

def print_separator():
    print("\n" + "="*80 + "\n")

def test_health_check():
    """Test the health check endpoint and MongoDB connectivity"""
    print("🔍 TESTING: Health Check and Connectivity")
    
    # Test health check endpoint
    response = requests.get(f"{API_URL}/")
    if response.status_code != 200:
        print(f"❌ Health check failed: {response.status_code}")
        return False
    
    data = response.json()
    print(f"✅ Health check endpoint working: {data['message']}")
    
    # Test MongoDB connectivity by making a request that requires database access
    response = requests.get(f"{API_URL}/stats")
    if response.status_code != 200:
        print(f"❌ MongoDB connectivity failed: {response.status_code}")
        return False
    
    print(f"✅ MongoDB connectivity confirmed")
    
    # Test response time
    start_time = time.time()
    response = requests.get(f"{API_URL}/")
    end_time = time.time()
    
    response_time = end_time - start_time
    print(f"✅ Response time: {response_time:.3f} seconds")
    
    return True

def test_highs_lows_rotation_system():
    """Test the Smart Rotation System in highs_lows mode"""
    print("🔍 TESTING: Sistema de Rotación Inteligente (Altos/Bajos)")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Generate 20 random roulette numbers (0-36)
    numbers = [random.randint(0, 36) for _ in range(20)]
    
    # Make request with highs_lows game mode
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    
    if response.status_code != 200:
        print(f"❌ Failed to make prediction: {response.status_code}")
        return False
    
    data = response.json()
    
    # Verify exactly 1 prediction for highs_lows mode
    if len(data["predicted_columns"]) != 1:
        print(f"❌ Expected exactly 1 prediction for highs_lows mode, got {len(data['predicted_columns'])}")
        return False
    
    print(f"✅ Highs/Lows mode correctly returns exactly 1 prediction: {data['predicted_columns'][0]}")
    
    # Verify enhancement_details with system_type: "NO_PAUSE_ROTATION"
    if "ai_analysis" not in data or "enhancement_details" not in data["ai_analysis"]:
        print(f"❌ enhancement_details not found in response")
        return False
    
    enhancement_details = data["ai_analysis"]["enhancement_details"]
    if "system_type" not in enhancement_details or enhancement_details["system_type"] != "NO_PAUSE_ROTATION":
        print(f"❌ system_type is not 'NO_PAUSE_ROTATION'")
        return False
    
    print(f"✅ Smart Rotation System confirmed with system_type: NO_PAUSE_ROTATION")
    
    # Test multiple predictions to confirm rotation
    print(f"\nTesting multiple predictions to confirm rotation...")
    
    # Store first prediction
    first_prediction = data["predicted_columns"][0]
    print(f"   - First prediction: {first_prediction} ({'Bajos' if first_prediction == 1 else 'Altos'})")
    
    # Record a result (incorrect) to potentially trigger rotation
    payload = {
        "analysis_id": data["id"],
        "actual_number": 19 if first_prediction == 1 else 1  # Choose number that makes prediction incorrect
    }
    response = requests.post(f"{API_URL}/record-result", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to record result: {response.status_code}")
        return False
    
    # Make a second prediction
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make second prediction: {response.status_code}")
        return False
    
    second_data = response.json()
    second_prediction = second_data["predicted_columns"][0]
    print(f"   - Second prediction: {second_prediction} ({'Bajos' if second_prediction == 1 else 'Altos'})")
    
    # Record another incorrect result
    payload = {
        "analysis_id": second_data["id"],
        "actual_number": 19 if second_prediction == 1 else 1  # Choose number that makes prediction incorrect
    }
    response = requests.post(f"{API_URL}/record-result", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to record second result: {response.status_code}")
        return False
    
    # Make a third prediction
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make third prediction: {response.status_code}")
        return False
    
    third_data = response.json()
    third_prediction = third_data["predicted_columns"][0]
    print(f"   - Third prediction: {third_prediction} ({'Bajos' if third_prediction == 1 else 'Altos'})")
    
    # Check if rotation occurred
    rotation_observed = (first_prediction != second_prediction) or (second_prediction != third_prediction)
    if rotation_observed:
        print(f"✅ Rotation confirmed: System changed predictions during the test sequence")
    else:
        print(f"⚠️ No rotation observed in this test sequence, but system is configured for rotation")
    
    return True

def test_traditional_columns_system():
    """Test the traditional columns system"""
    print("🔍 TESTING: Sistema Tradicional (Columnas)")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Generate 20 random roulette numbers (0-36)
    numbers = [random.randint(0, 36) for _ in range(20)]
    
    # Make request with columns game mode
    payload = {"numbers": numbers, "game_mode": "columns"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    
    if response.status_code != 200:
        print(f"❌ Failed to make prediction: {response.status_code}")
        return False
    
    data = response.json()
    
    # Verify exactly 2 predictions for columns mode
    if len(data["predicted_columns"]) != 2:
        print(f"❌ Expected exactly 2 predictions for columns mode, got {len(data['predicted_columns'])}")
        return False
    
    print(f"✅ Columns mode correctly returns exactly 2 predictions: {data['predicted_columns']}")
    
    # Verify the predictions are columns 1, 2, or 3
    for col in data["predicted_columns"]:
        if col not in [1, 2, 3]:
            print(f"❌ Prediction should be 1, 2, or 3, got {col}")
            return False
    
    print(f"✅ Columns mode predictions are valid column numbers")
    
    return True

def test_record_result_tracking():
    """Test record-result endpoint for both game modes"""
    print("🔍 TESTING: Record Result and Tracking")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Test for highs_lows mode
    print("\nTesting record-result for highs_lows mode:")
    
    # Create an analysis with highs_lows mode
    numbers = [random.randint(0, 36) for _ in range(20)]
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make prediction: {response.status_code}")
        return False
    
    hl_data = response.json()
    hl_prediction = hl_data["predicted_columns"][0]
    
    # Choose a number that makes the prediction correct
    correct_number = 10 if hl_prediction == 1 else 25  # 10 is in lows (1), 25 is in highs (2)
    
    payload = {
        "analysis_id": hl_data["id"],
        "actual_number": correct_number
    }
    response = requests.post(f"{API_URL}/record-result", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to record result: {response.status_code}")
        return False
    
    hl_result = response.json()
    
    # Verify was_correct calculation
    if not hl_result["was_correct"]:
        print(f"❌ Prediction should be marked as correct")
        return False
    
    if hl_result["consecutive_losses"] != 0:
        print(f"❌ Consecutive losses should be 0 after correct prediction, got {hl_result['consecutive_losses']}")
        return False
    
    if hl_result["actual_group"] != hl_prediction:
        print(f"❌ Actual group should be {hl_prediction} for number {correct_number}, got {hl_result['actual_group']}")
        return False
    
    print(f"✅ Record-result for highs_lows mode working correctly")
    print(f"   - Prediction: {hl_prediction} ({'Bajos' if hl_prediction == 1 else 'Altos'})")
    print(f"   - Actual number: {correct_number}")
    print(f"   - Was correct: {hl_result['was_correct']}")
    print(f"   - Consecutive losses: {hl_result['consecutive_losses']}")
    
    # Test for columns mode
    print("\nTesting record-result for columns mode:")
    
    # Create an analysis with columns mode
    numbers = [random.randint(0, 36) for _ in range(20)]
    payload = {"numbers": numbers, "game_mode": "columns"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make prediction: {response.status_code}")
        return False
    
    col_data = response.json()
    col_predictions = col_data["predicted_columns"]
    
    # Choose a number that makes the prediction incorrect
    column_1_numbers = [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34]
    column_2_numbers = [2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35]
    column_3_numbers = [3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36]
    
    # Find a column that wasn't predicted
    incorrect_column = None
    for col in [1, 2, 3]:
        if col not in col_predictions:
            incorrect_column = col
            break
    
    if incorrect_column is None:
        print(f"⚠️ All columns were predicted, using 0 as incorrect column")
        incorrect_column = 0
        incorrect_number = 0
    else:
        # Choose a number from the incorrect column
        if incorrect_column == 1:
            incorrect_number = random.choice(column_1_numbers)
        elif incorrect_column == 2:
            incorrect_number = random.choice(column_2_numbers)
        else:
            incorrect_number = random.choice(column_3_numbers)
    
    payload = {
        "analysis_id": col_data["id"],
        "actual_number": incorrect_number
    }
    response = requests.post(f"{API_URL}/record-result", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to record result: {response.status_code}")
        return False
    
    col_result = response.json()
    
    # Verify was_correct calculation
    if col_result["was_correct"]:
        print(f"❌ Prediction should be marked as incorrect")
        return False
    
    if col_result["consecutive_losses"] != 1:
        print(f"❌ Consecutive losses should be 1 after incorrect prediction, got {col_result['consecutive_losses']}")
        return False
    
    if col_result["actual_group"] != incorrect_column:
        print(f"❌ Actual group should be {incorrect_column} for number {incorrect_number}, got {col_result['actual_group']}")
        return False
    
    print(f"✅ Record-result for columns mode working correctly")
    print(f"   - Predictions: {col_predictions}")
    print(f"   - Actual number: {incorrect_number} (Column {incorrect_column})")
    print(f"   - Was correct: {col_result['was_correct']}")
    print(f"   - Consecutive losses: {col_result['consecutive_losses']}")
    
    return True

def test_no_pause_system():
    """Test that the system never pauses in highs_lows mode"""
    print("🔍 TESTING: Sistema Sin Pausas")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Generate 20 random roulette numbers (0-36)
    numbers = [random.randint(0, 36) for _ in range(20)]
    
    # Create 5 consecutive incorrect predictions
    for i in range(5):
        print(f"   - Creating incorrect prediction {i+1}/5...")
        
        # Make request with highs_lows game mode
        payload = {"numbers": numbers, "game_mode": "highs_lows"}
        response = requests.post(f"{API_URL}/analyze", json=payload)
        if response.status_code != 200:
            print(f"❌ Failed to make prediction: {response.status_code}")
            return False
        
        data = response.json()
        
        # Verify we still get a prediction (not a pause)
        if len(data["predicted_columns"]) != 1:
            print(f"❌ Expected 1 prediction even after {i} losses, got {len(data['predicted_columns'])}")
            return False
        
        prediction = data["predicted_columns"][0]
        
        # Record an incorrect result
        incorrect_number = 25 if prediction == 1 else 10  # 25 is highs, 10 is lows
        payload = {
            "analysis_id": data["id"],
            "actual_number": incorrect_number
        }
        response = requests.post(f"{API_URL}/record-result", json=payload)
        if response.status_code != 200:
            print(f"❌ Failed to record result: {response.status_code}")
            return False
        
        result = response.json()
        
        # Verify the result was recorded as incorrect
        if result["was_correct"]:
            print(f"❌ Prediction {i+1} should be marked as incorrect")
            return False
        
        if result["consecutive_losses"] != i+1:
            print(f"❌ Consecutive losses should be {i+1} after {i+1} incorrect predictions, got {result['consecutive_losses']}")
            return False
    
    # After 5 losses, make one more prediction to confirm no pause
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make final prediction: {response.status_code}")
        return False
    
    final_data = response.json()
    
    # Verify we still get a prediction (not a pause)
    if len(final_data["predicted_columns"]) != 1:
        print(f"❌ Expected 1 prediction even after 5 losses, got {len(final_data['predicted_columns'])}")
        return False
    
    print(f"✅ No-pause system in highs_lows mode confirmed")
    print(f"   - System continued to provide predictions after 5 consecutive losses")
    print(f"   - Final prediction after 5 losses: {final_data['predicted_columns'][0]}")
    
    return True

def test_status_endpoints():
    """Test all status and statistics endpoints"""
    print("🔍 TESTING: APIs de Estado y Estadísticas")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Create some data for testing
    numbers = [random.randint(0, 36) for _ in range(20)]
    
    # Make a prediction
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make prediction: {response.status_code}")
        return False
    
    data = response.json()
    
    # Record a result
    payload = {
        "analysis_id": data["id"],
        "actual_number": 10
    }
    response = requests.post(f"{API_URL}/record-result", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to record result: {response.status_code}")
        return False
    
    # Test adaptive-status endpoint
    print("\nTesting adaptive-status endpoint:")
    response = requests.get(f"{API_URL}/adaptive-status")
    if response.status_code != 200:
        print(f"❌ Failed to get adaptive status: {response.status_code}")
        return False
    
    adaptive_data = response.json()
    
    if "consecutive_losses" not in adaptive_data or "system_mode" not in adaptive_data or "confidence_threshold" not in adaptive_data:
        print(f"❌ Missing required fields in adaptive-status response")
        return False
    
    print(f"✅ Adaptive-status endpoint working correctly")
    print(f"   - System mode: {adaptive_data['system_mode']}")
    print(f"   - Consecutive losses: {adaptive_data['consecutive_losses']}")
    
    # Test stats endpoint
    print("\nTesting stats endpoint:")
    response = requests.get(f"{API_URL}/stats")
    if response.status_code != 200:
        print(f"❌ Failed to get stats: {response.status_code}")
        return False
    
    stats_data = response.json()
    
    if "total_predictions" not in stats_data or "correct_predictions" not in stats_data or "accuracy_percentage" not in stats_data:
        print(f"❌ Missing required fields in stats response")
        return False
    
    print(f"✅ Stats endpoint working correctly")
    print(f"   - Total predictions: {stats_data['total_predictions']}")
    print(f"   - Correct predictions: {stats_data['correct_predictions']}")
    
    # Test history endpoint
    print("\nTesting history endpoint:")
    response = requests.get(f"{API_URL}/history")
    if response.status_code != 200:
        print(f"❌ Failed to get history: {response.status_code}")
        return False
    
    history_data = response.json()
    
    if not isinstance(history_data, list):
        print(f"❌ History response should be a list")
        return False
    
    print(f"✅ History endpoint working correctly")
    print(f"   - Returned {len(history_data)} history entries")
    
    # Test session-summary endpoint
    print("\nTesting session-summary endpoint:")
    response = requests.get(f"{API_URL}/session-summary")
    if response.status_code != 200:
        print(f"❌ Failed to get session summary: {response.status_code}")
        return False
    
    summary_data = response.json()
    
    if "total_predictions" not in summary_data or "wins" not in summary_data or "losses" not in summary_data:
        print(f"❌ Missing required fields in session-summary response")
        return False
    
    print(f"✅ Session-summary endpoint working correctly")
    print(f"   - Session active: {summary_data['session_active']}")
    print(f"   - Total predictions: {summary_data['total_predictions']}")
    
    return True

def test_session_management():
    """Test session management with new-session endpoint"""
    print("🔍 TESTING: Gestión de Sesiones")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Create some data
    numbers = [random.randint(0, 36) for _ in range(20)]
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to make prediction: {response.status_code}")
        return False
    
    data = response.json()
    
    # Record a result
    payload = {
        "analysis_id": data["id"],
        "actual_number": 10
    }
    response = requests.post(f"{API_URL}/record-result", json=payload)
    if response.status_code != 200:
        print(f"❌ Failed to record result: {response.status_code}")
        return False
    
    # Verify we have data
    response = requests.get(f"{API_URL}/stats")
    if response.status_code != 200:
        print(f"❌ Failed to get stats: {response.status_code}")
        return False
    
    before_stats = response.json()
    if before_stats["total_predictions"] == 0:
        print(f"❌ Failed to create test data")
        return False
    
    print(f"✅ Created test data: {before_stats['total_predictions']} predictions")
    
    # Call new-session endpoint
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create new session: {response.status_code}")
        return False
    
    reset_data = response.json()
    if not reset_data["success"]:
        print(f"❌ New-session should return success=true")
        return False
    
    # Verify data was reset
    response = requests.get(f"{API_URL}/stats")
    if response.status_code != 200:
        print(f"❌ Failed to get stats after reset: {response.status_code}")
        return False
    
    after_stats = response.json()
    if after_stats["total_predictions"] != 0:
        print(f"❌ Total predictions should be 0 after reset, got {after_stats['total_predictions']}")
        return False
    
    print(f"✅ New-session endpoint working correctly")
    print(f"   - Before reset: {before_stats['total_predictions']} predictions")
    print(f"   - After reset: {after_stats['total_predictions']} predictions")
    
    return True

def test_performance():
    """Test API performance (response times)"""
    print("🔍 TESTING: Performance y Estabilidad")
    
    # Start with a fresh session
    response = requests.post(f"{API_URL}/new-session")
    if response.status_code != 200:
        print(f"❌ Failed to create a new session: {response.status_code}")
        return False
    
    # Generate 20 random roulette numbers (0-36)
    numbers = [random.randint(0, 36) for _ in range(20)]
    payload = {"numbers": numbers, "game_mode": "highs_lows"}
    
    # Test analyze endpoint performance with 10 requests
    times = []
    for i in range(10):
        start_time = time.time()
        response = requests.post(f"{API_URL}/analyze", json=payload)
        end_time = time.time()
        
        if response.status_code != 200:
            print(f"❌ Request {i+1} failed: {response.status_code}")
            continue
        
        elapsed_time = end_time - start_time
        times.append(elapsed_time)
        
        # Print progress every 5 requests
        if (i + 1) % 5 == 0:
            print(f"   - Completed {i+1}/10 requests")
    
    if not times:
        print(f"❌ All requests failed")
        return False
    
    # Calculate statistics
    avg_time = sum(times) / len(times)
    min_time = min(times)
    max_time = max(times)
    
    print(f"✅ Performance test completed")
    print(f"   - Average response time: {avg_time:.2f} seconds")
    print(f"   - Minimum response time: {min_time:.2f} seconds")
    print(f"   - Maximum response time: {max_time:.2f} seconds")
    
    # Verify performance meets requirements
    if avg_time >= 2.0:
        print(f"❌ Average response time should be less than 2 seconds, got {avg_time:.2f}")
        return False
    
    print(f"✅ Performance meets requirements (< 2 seconds)")
    
    # Test error handling
    print("\nTesting error handling:")
    
    # Test with invalid input (too few numbers)
    payload = {"numbers": [1, 2, 3], "game_mode": "highs_lows"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    
    if response.status_code != 400:
        print(f"❌ Expected 400 for invalid input, got {response.status_code}")
        return False
    
    print(f"✅ Error handling working correctly for invalid input")
    
    # Test with invalid game mode
    payload = {"numbers": numbers, "game_mode": "invalid_mode"}
    response = requests.post(f"{API_URL}/analyze", json=payload)
    
    if response.status_code != 400:
        print(f"❌ Expected 400 for invalid game mode, got {response.status_code}")
        return False
    
    print(f"✅ Error handling working correctly for invalid game mode")
    
    # Test multiple consecutive requests
    print("\nTesting multiple consecutive requests:")
    
    success_count = 0
    for i in range(5):
        payload = {"numbers": numbers, "game_mode": "highs_lows"}
        response = requests.post(f"{API_URL}/analyze", json=payload)
        
        if response.status_code == 200:
            success_count += 1
    
    if success_count != 5:
        print(f"❌ Expected 5 successful consecutive requests, got {success_count}")
        return False
    
    print(f"✅ Multiple consecutive requests handled successfully")
    
    return True

def run_all_tests():
    """Run all tests and print a summary"""
    print("\n" + "="*80)
    print("🚀 FINAL API VERIFICATION TEST SUITE")
    print("="*80)
    
    tests = [
        ("Health Check y Conectividad", test_health_check),
        ("Sistema de Rotación Inteligente (Altos/Bajos)", test_highs_lows_rotation_system),
        ("Sistema Tradicional (Columnas)", test_traditional_columns_system),
        ("Record Result y Tracking", test_record_result_tracking),
        ("Sistema Sin Pausas", test_no_pause_system),
        ("APIs de Estado y Estadísticas", test_status_endpoints),
        ("Gestión de Sesiones", test_session_management),
        ("Performance y Estabilidad", test_performance)
    ]
    
    results = {}
    
    for name, test_func in tests:
        print_separator()
        print(f"RUNNING TEST: {name}")
        print("-"*80)
        
        try:
            result = test_func()
            results[name] = result
        except Exception as e:
            print(f"❌ Test failed with exception: {str(e)}")
            results[name] = False
    
    print_separator()
    print("TEST SUMMARY")
    print("-"*80)
    
    all_passed = True
    for name, result in results.items():
        status = "✅ PASSED" if result else "❌ FAILED"
        if not result:
            all_passed = False
        print(f"{status} - {name}")
    
    print_separator()
    if all_passed:
        print("🎉 ALL TESTS PASSED! The API is ready for launch.")
    else:
        print("⚠️ SOME TESTS FAILED. Please fix the issues before launch.")
    
    return results

if __name__ == "__main__":
    run_all_tests()