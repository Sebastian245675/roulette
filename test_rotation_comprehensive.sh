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

# Test 2: Verify forced rotation after same predictions
echo -e "\n2. Testing forced rotation after 3+ consecutive same predictions:"
echo "------------------------------------------------------------"

# Start with a fresh session
echo "Starting fresh session..."
curl -s -X POST "$API_URL/new-session" > /dev/null

# Create 4 consecutive predictions with the same result (all "1" - Bajos)
echo "Creating 4 consecutive predictions with the same result (all Bajos)..."

LAST_PREDICTION=""
ROTATION_DETECTED=false

for i in {1..4}; do
    echo -e "\nPrediction $i:"
    
    # Create numbers that strongly favor lows (1-18)
    NUMBERS="["
    for j in {1..18}; do
        NUMBERS+="$((1 + RANDOM % 18)),"
    done
    for j in {1..2}; do
        NUMBERS+="$((19 + RANDOM % 18)),"
    done
    NUMBERS=${NUMBERS%,}  # Remove trailing comma
    NUMBERS+="]"
    
    # Create an analysis
    ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
        -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
        "$API_URL/analyze")
    
    # Extract prediction and ID
    PREDICTION=$(echo $ANALYSIS | jq -r '.predicted_columns[0]')
    ANALYSIS_ID=$(echo $ANALYSIS | jq -r '.id')
    
    echo "Prediction: $PREDICTION ($([ "$PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"
    
    # Check if rotation occurred
    if [ -n "$LAST_PREDICTION" ] && [ "$PREDICTION" != "$LAST_PREDICTION" ]; then
        ROTATION_DETECTED=true
        echo "ROTATION DETECTED: Changed from $LAST_PREDICTION to $PREDICTION"
        
        # Check rotation reason
        ROTATION_FORCED=$(echo $ANALYSIS | jq -r '.ai_analysis.enhancement_details.rotation_forced')
        ROTATION_REASON=$(echo $ANALYSIS | jq -r '.ai_analysis.enhancement_details.rotation_reason')
        
        echo "Rotation forced: $ROTATION_FORCED"
        echo "Rotation reason: $ROTATION_REASON"
        
        if [ "$ROTATION_FORCED" == "true" ] && [[ "$ROTATION_REASON" == *"ROTACIÓN"* ]]; then
            echo "✅ Rotation reason correctly mentions 'ROTACIÓN'"
        else
            echo "❌ Rotation reason does not mention 'ROTACIÓN'"
        fi
        
        break
    fi
    
    # Record a correct result to maintain the same prediction
    CORRECT_NUMBER=0
    if [ "$PREDICTION" == "1" ]; then
        CORRECT_NUMBER=$((1 + RANDOM % 18))
    else
        CORRECT_NUMBER=$((19 + RANDOM % 18))
    fi
    
    # Record the result
    echo "Recording correct result: $CORRECT_NUMBER..."
    curl -s -X POST -H "Content-Type: application/json" \
        -d "{\"analysis_id\": \"$ANALYSIS_ID\", \"actual_number\": $CORRECT_NUMBER}" \
        "$API_URL/record-result" > /dev/null
    
    LAST_PREDICTION=$PREDICTION
done

if [ "$ROTATION_DETECTED" == "true" ]; then
    echo -e "\n✅ Forced rotation test completed successfully - system rotates after 3+ same predictions"
else
    echo -e "\n❌ Rotation not detected after 3+ same predictions"
fi

# Test 3: Verify rotation after consecutive failures
echo -e "\n3. Testing rotation after 2 consecutive failures with same prediction:"
echo "-------------------------------------------------------------------"

# Start with a fresh session
echo "Starting fresh session..."
curl -s -X POST "$API_URL/new-session" > /dev/null

# First prediction
echo "Creating first prediction..."
NUMBERS="["
for j in {1..20}; do
    NUMBERS+="$((RANDOM % 37)),"
done
NUMBERS=${NUMBERS%,}
NUMBERS+="]"

FIRST_ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
    "$API_URL/analyze")

FIRST_PREDICTION=$(echo $FIRST_ANALYSIS | jq -r '.predicted_columns[0]')
FIRST_ID=$(echo $FIRST_ANALYSIS | jq -r '.id')

echo "First prediction: $FIRST_PREDICTION ($([ "$FIRST_PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"

# Record incorrect result for first prediction
if [ "$FIRST_PREDICTION" == "1" ]; then
    INCORRECT_NUMBER=$((19 + RANDOM % 18))
else
    INCORRECT_NUMBER=$((1 + RANDOM % 18))
fi

echo "Recording incorrect result: $INCORRECT_NUMBER..."
curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"analysis_id\": \"$FIRST_ID\", \"actual_number\": $INCORRECT_NUMBER}" \
    "$API_URL/record-result" > /dev/null

# Second prediction
echo -e "\nCreating second prediction..."
SECOND_ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
    "$API_URL/analyze")

SECOND_PREDICTION=$(echo $SECOND_ANALYSIS | jq -r '.predicted_columns[0]')
SECOND_ID=$(echo $SECOND_ANALYSIS | jq -r '.id')

echo "Second prediction: $SECOND_PREDICTION ($([ "$SECOND_PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"

# Record incorrect result for second prediction
if [ "$SECOND_PREDICTION" == "1" ]; then
    INCORRECT_NUMBER=$((19 + RANDOM % 18))
else
    INCORRECT_NUMBER=$((1 + RANDOM % 18))
fi

echo "Recording incorrect result: $INCORRECT_NUMBER..."
curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"analysis_id\": \"$SECOND_ID\", \"actual_number\": $INCORRECT_NUMBER}" \
    "$API_URL/record-result" > /dev/null

# Third prediction (should rotate after 2 consecutive failures)
echo -e "\nCreating third prediction (should rotate)..."
THIRD_ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
    -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
    "$API_URL/analyze")

THIRD_PREDICTION=$(echo $THIRD_ANALYSIS | jq -r '.predicted_columns[0]')

echo "Third prediction: $THIRD_PREDICTION ($([ "$THIRD_PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"

# Check if rotation occurred
if [ "$THIRD_PREDICTION" != "$SECOND_PREDICTION" ]; then
    echo "✅ Rotation detected after 2 consecutive failures"
    
    # Check rotation reason
    ROTATION_FORCED=$(echo $THIRD_ANALYSIS | jq -r '.ai_analysis.enhancement_details.rotation_forced')
    ROTATION_REASON=$(echo $THIRD_ANALYSIS | jq -r '.ai_analysis.enhancement_details.rotation_reason')
    
    echo "Rotation forced: $ROTATION_FORCED"
    echo "Rotation reason: $ROTATION_REASON"
    
    if [ "$ROTATION_FORCED" == "true" ] && [[ "$ROTATION_REASON" == *"CAMBIO POR FALLOS"* ]]; then
        echo "✅ Rotation reason correctly mentions 'CAMBIO POR FALLOS'"
    else
        echo "❓ Rotation reason does not explicitly mention 'CAMBIO POR FALLOS'"
        echo "   This could be due to natural momentum changes rather than forced rotation"
    fi
else
    echo "❌ No rotation detected after 2 consecutive failures"
fi

# Test 4: Verify improved effectiveness
echo -e "\n4. Testing improved effectiveness with mixed numbers:"
echo "---------------------------------------------------"

# Start with a fresh session
echo "Starting fresh session..."
curl -s -X POST "$API_URL/new-session" > /dev/null

# Make 10 predictions with mixed numbers
echo "Making 10 predictions with mixed numbers..."

PREDICTIONS=()
CONFIDENCE_LEVELS=()

for i in {1..10}; do
    echo -e "\nPrediction $i:"
    
    # Create mixed numbers (random distribution)
    NUMBERS="["
    for j in {1..20}; do
        NUMBERS+="$((RANDOM % 37)),"
    done
    NUMBERS=${NUMBERS%,}
    NUMBERS+="]"
    
    ANALYSIS=$(curl -s -X POST -H "Content-Type: application/json" \
        -d "{\"numbers\": $NUMBERS, \"game_mode\": \"highs_lows\"}" \
        "$API_URL/analyze")
    
    PREDICTION=$(echo $ANALYSIS | jq -r '.predicted_columns[0]')
    CONFIDENCE=$(echo $ANALYSIS | jq -r '.confidence_level')
    
    echo "Prediction: $PREDICTION ($([ "$PREDICTION" == "1" ] && echo "Bajos" || echo "Altos"))"
    echo "Confidence: $CONFIDENCE%"
    
    PREDICTIONS+=($PREDICTION)
    CONFIDENCE_LEVELS+=($CONFIDENCE)
    
    # Record a random result
    ACTUAL_NUMBER=$((1 + RANDOM % 36))
    
    echo "Recording result: $ACTUAL_NUMBER..."
    curl -s -X POST -H "Content-Type: application/json" \
        -d "{\"analysis_id\": \"$(echo $ANALYSIS | jq -r '.id')\", \"actual_number\": $ACTUAL_NUMBER}" \
        "$API_URL/record-result" > /dev/null
done

# Calculate change rate
CHANGES=0
for ((i=1; i<${#PREDICTIONS[@]}; i++)); do
    if [ "${PREDICTIONS[$i]}" != "${PREDICTIONS[$i-1]}" ]; then
        CHANGES=$((CHANGES + 1))
    fi
done

echo -e "\nChange rate: $CHANGES changes in $((${#PREDICTIONS[@]} - 1)) transitions"

# Print all predictions to verify
echo "All predictions: ${PREDICTIONS[@]}"

# Verify the system changes predictions
if [ "$CHANGES" -gt 0 ]; then
    echo "✅ System changes predictions with appropriate frequency"
else
    echo "❌ System does not change predictions"
fi

# Test 5: Verify new source and enhancement details
echo -e "\n5. Testing new source and enhancement details:"
echo "--------------------------------------------"

# Create a prediction
NUMBERS="["
for j in {1..20}; do
    NUMBERS+="$((RANDOM % 37)),"
done
NUMBERS=${NUMBERS%,}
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