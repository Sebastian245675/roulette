#!/bin/bash

# Base URL for API requests
BASE_URL="https://99a5a3d7-4cfe-4ae9-b981-3fb8332ea129.preview.emergentagent.com/api"

echo "=== Testing Altos y Bajos Functionality ==="
echo ""

# Test 1: Analyze with highs_lows mode
echo "Test 1: POST /api/analyze with highs_lows mode"
echo "---------------------------------------------"
ANALYZE_RESPONSE=$(curl -s -X POST "$BASE_URL/analyze" \
  -H "Content-Type: application/json" \
  -d '{"numbers": [1,2,3,19,20,21,4,5,6,22,23,24,7,8,9,25,26,27,10,11], "game_mode": "highs_lows"}')

# Extract the analysis_id for later use
ANALYSIS_ID=$(echo $ANALYZE_RESPONSE | grep -o '"id":"[^"]*"' | cut -d'"' -f4)

echo "Analysis ID: $ANALYSIS_ID"
echo ""

# Check if predicted_columns contains values 1 (Bajos) and/or 2 (Altos)
PREDICTED_COLUMNS=$(echo $ANALYZE_RESPONSE | grep -o '"predicted_columns":\[[^]]*\]' | cut -d'[' -f2 | cut -d']' -f1)
echo "Predicted columns: $PREDICTED_COLUMNS (1=Bajos, 2=Altos)"

# Check if group_frequencies shows counts for groups 1 and 2
GROUP_COUNTS=$(echo $ANALYZE_RESPONSE | grep -o '"counts":{"[^}]*}' | cut -d'{' -f2 | cut -d'}' -f1)
echo "Group counts: $GROUP_COUNTS"

# Check if hot streak detection is working
HOT_STREAK=$(echo $ANALYZE_RESPONSE | grep -o '"hot_streak_detected":{[^}]*}' | cut -d'{' -f2 | cut -d'}' -f1)
echo "Hot streak detected: $HOT_STREAK"
echo ""

# Test 2: Record result with highs_lows
echo "Test 2: POST /api/record-result with highs_lows mode"
echo "--------------------------------------------------"
RECORD_RESPONSE=$(curl -s -X POST "$BASE_URL/record-result" \
  -H "Content-Type: application/json" \
  -d "{\"analysis_id\": \"$ANALYSIS_ID\", \"actual_number\": 15}")

# Check if actual_group = 1 (Bajos) and was_correct based on predictions
ACTUAL_GROUP=$(echo $RECORD_RESPONSE | grep -o '"actual_group":[^,]*' | cut -d':' -f2)
WAS_CORRECT=$(echo $RECORD_RESPONSE | grep -o '"was_correct":[^,]*' | cut -d':' -f2)
ACTUAL_GROUP_NAME=$(echo $RECORD_RESPONSE | grep -o '"actual_group_name":"[^"]*"' | cut -d'"' -f4)

echo "Actual group: $ACTUAL_GROUP ($ACTUAL_GROUP_NAME)"
echo "Was correct: $WAS_CORRECT"
echo ""

# Test 3: Verify columns mode still works
echo "Test 3: POST /api/analyze with columns mode"
echo "-----------------------------------------"
COLUMNS_RESPONSE=$(curl -s -X POST "$BASE_URL/analyze" \
  -H "Content-Type: application/json" \
  -d '{"numbers": [1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20], "game_mode": "columns"}')

# Check if predicted_columns contains values 1, 2, or 3
COLUMNS_PREDICTED=$(echo $COLUMNS_RESPONSE | grep -o '"predicted_columns":\[[^]]*\]' | cut -d'[' -f2 | cut -d']' -f1)
echo "Predicted columns: $COLUMNS_PREDICTED (1, 2, or 3)"
echo ""

# Test 4: Adaptive status with both modes
echo "Test 4: GET /api/adaptive-status"
echo "-------------------------------"
ADAPTIVE_RESPONSE=$(curl -s -X GET "$BASE_URL/adaptive-status")

# Check if hot_streak_detected contains both "columns" and "highs_lows"
echo "Hot streak detection for both modes:"
echo $ADAPTIVE_RESPONSE | grep -o '"hot_streak_detected":{[^}]*}' | grep -o '"columns":{[^}]*}' || echo "No hot streak for columns mode"
echo $ADAPTIVE_RESPONSE | grep -o '"hot_streak_detected":{[^}]*}' | grep -o '"highs_lows":{[^}]*}' || echo "No hot streak for highs_lows mode"

echo ""
echo "=== Testing Complete ==="