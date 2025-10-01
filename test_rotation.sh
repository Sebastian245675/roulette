#!/bin/bash

# Base URL for API requests
API_URL="https://99a5a3d7-4cfe-4ae9-b981-3fb8332ea129.preview.emergentagent.com/api"

echo "🔄 Testing the new rotation system without pauses"
echo "================================================="

# Test 1: Verify elimination of pauses
echo -e "\n1. Testing elimination of pauses with consecutive losses:"
echo "----------------------------------------------------"

# Start with a fresh session
echo "Starting fresh session..."
curl -s -X POST "$API_URL/new-session" > /dev/null

# Create 4 consecutive incorrect predictions
echo "Creating 4 consecutive incorrect predictions in highs_lows mode..."

for i in {1..4}; do
    echo -e "\nAttempt $i:"
    
    # Create random numbers (favoring lows for predictability)
    NUMBERS="["
    for j in {1..15}; do
        NUMBERS+="$((1 + RANDOM % 18)),"
    done
    for j in {1..5}; do
        NUMBERS+="$((19 + RANDOM % 18)),"
    done
    NUMBERS=${NUMBERS%,}  # Remove trailing comma
    NUMBERS+="]"
    
    # Create an analysis
    echo "Creating prediction..."
    ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
        -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
        "$API_URL/analyze")
    
    # Extract prediction and ID
    PREDICTION=$(echo $ANALYSIS | jq -r '.predicted_columns[0]')
    ANALYSIS_ID=$(echo $ANALYSIS | jq -r '.id')
    
    echo "Prediction: $PREDICTION ($([ "$PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"
    
    # Find an incorrect number
    if [ "$PREDICTION" == "1" ]; then
        # If prediction is lows (1-18), choose a high number (19-36)
        INCORRECT_NUMBER=$((19 + RANDOM % 18))
    else
        # If prediction is highs (19-36), choose a low number (1-18)
        INCORRECT_NUMBER=$((1 + RANDOM % 18))
    fi
    
    # Record the incorrect result
    echo "Recording incorrect result: $INCORRECT_NUMBER..."
    RESULT=$(curl -s -X POST -H "Content-Type: application/json" \
        -d "{\"analysis_id\": \"$ANALYSIS_ID\", \"actual_number\": $INCORRECT_NUMBER}" \
        "$API_URL/record-result")
    
    WAS_CORRECT=$(echo $RESULT | jq -r '.was_correct')
    echo "Was correct: $WAS_CORRECT"
    
    # Check adaptive status
    echo "Checking adaptive status..."
    STATUS=$(curl -s "$API_URL/adaptive-status")
    
    CONSECUTIVE_LOSSES=$(echo $STATUS | jq -r '.consecutive_losses')
    SYSTEM_MODE=$(echo $STATUS | jq -r '.system_mode')
    SHOULD_PAUSE=$(echo $STATUS | jq -r '.should_pause')
    
    echo "Consecutive losses: $CONSECUTIVE_LOSSES"
    echo "System mode: $SYSTEM_MODE"
    echo "Should pause: $SHOULD_PAUSE"
done

# After 4 consecutive losses, verify we can still get predictions
echo -e "\nAfter 4 consecutive losses, verifying we can still get predictions..."

# Create random numbers
NUMBERS="["
for j in {1..20}; do
    NUMBERS+="$((RANDOM % 37)),"
done
NUMBERS=${NUMBERS%,}  # Remove trailing comma
NUMBERS+="]"

# Create a final prediction
FINAL_ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
    "$API_URL/analyze")

FINAL_PREDICTION=$(echo $FINAL_ANALYSIS | jq -r '.predicted_columns[0]')

if [ -n "$FINAL_PREDICTION" ]; then
    echo "✅ System still provides predictions after 4 consecutive losses (no pause)"
    echo "Final prediction: $FINAL_PREDICTION ($([ "$FINAL_PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"
else
    echo "❌ System returned empty prediction after 4 consecutive losses"
fi

# Test 2: Verify source and enhancement details
echo -e "\n2. Testing new source and enhancement details:"
echo "--------------------------------------------"

# Create a prediction
NUMBERS="["
for j in {1..20}; do
    NUMBERS+="$((RANDOM % 37)),"
done
NUMBERS=${NUMBERS%,}  # Remove trailing comma
NUMBERS+="]"

ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
    "$API_URL/analyze")

SOURCE=$(echo $ANALYSIS | jq -r '.ai_analysis.source')
SYSTEM_TYPE=$(echo $ANALYSIS | jq -r '.ai_analysis.enhancement_details.system_type')

echo "Source: $SOURCE"
echo "System type: $SYSTEM_TYPE"

if [ "$SOURCE" == "Sistema de Rotación Inteligente (Sin Pausas)" ] && [ "$SYSTEM_TYPE" == "NO_PAUSE_ROTATION" ]; then
    echo "✅ Source and enhancement details are correct"
else
    echo "❌ Source or enhancement details are incorrect"
fi

echo -e "\nTesting completed!"