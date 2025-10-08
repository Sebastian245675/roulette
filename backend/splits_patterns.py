from typing import List

def analyze_splits_patterns(numbers: List[int]) -> dict:
    """Advanced pattern analysis for splits prediction"""
    
    # Define splits groups
    splits_numbers = {
        "zero": [0],
        "once": [11], 
        "veintidos": [22],
        "treinta_tres": [33]
    }
    
    # Count occurrences of each split
    split_counts = {"zero": 0, "once": 0, "veintidos": 0, "treinta_tres": 0}
    last_positions = {"zero": -1, "once": -1, "veintidos": -1, "treinta_tres": -1}
    
    # Analyze recent patterns with different time windows
    windows = {
        "recent_10": numbers[-10:] if len(numbers) >= 10 else numbers,
        "recent_20": numbers[-20:] if len(numbers) >= 20 else numbers,
        "recent_50": numbers[-50:] if len(numbers) >= 50 else numbers,
        "all": numbers
    }
    
    # Calculate frequency and gaps for each split
    split_analysis = {}
    total_numbers = len(numbers)
    
    for split_name, split_nums in splits_numbers.items():
        split_num = split_nums[0]
        
        # Count total occurrences and find last position
        count = numbers.count(split_num)
        try:
            last_pos = len(numbers) - 1 - numbers[::-1].index(split_num)
        except ValueError:
            last_pos = -1
        
        # Calculate gap since last occurrence
        gap_since_last = len(numbers) - 1 - last_pos if last_pos >= 0 else total_numbers
        
        # Calculate frequency in different windows
        window_frequencies = {}
        for window_name, window_numbers in windows.items():
            window_count = window_numbers.count(split_num)
            window_freq = window_count / len(window_numbers) if window_numbers else 0
            window_frequencies[window_name] = window_freq
        
        # Calculate trend score (more recent = higher weight)
        trend_score = (window_frequencies["recent_10"] * 3 + 
                      window_frequencies["recent_20"] * 2 + 
                      window_frequencies["recent_50"] * 1) / 6
        
        # Calculate "heat" based on frequency and recency
        heat_score = trend_score * 10  # Scale to 0-10
        if gap_since_last <= 5:
            heat_score *= 1.5  # Boost if recent
        elif gap_since_last >= 20:
            heat_score *= 0.7  # Reduce if very old
        
        split_analysis[split_name] = {
            "number": split_num,
            "total_count": count,
            "frequency": count / total_numbers if total_numbers > 0 else 0,
            "gap_since_last": gap_since_last,
            "last_position": last_pos,
            "trend_score": trend_score,
            "heat_score": heat_score,
            "window_frequencies": window_frequencies
        }
    
    # Sort splits by heat score (hottest first) to predict next 8
    sorted_splits = sorted(split_analysis.items(), key=lambda x: x[1]["heat_score"], reverse=True)
    
    # Create prediction sequence of 8 splits based on patterns
    prediction_sequence = []
    
    # Add splits based on heat score and pattern analysis
    for split_name, analysis in sorted_splits:
        if analysis["number"] == 0:
            split_id = 1  # Zero
        elif analysis["number"] == 11:
            split_id = 2  # 11
        elif analysis["number"] == 22:
            split_id = 3  # 22
        elif analysis["number"] == 33:
            split_id = 4  # 33
        
        # Add to sequence (can repeat based on strength)
        prediction_sequence.append(split_id)
    
    # Fill sequence to 8 predictions by repeating hottest splits
    while len(prediction_sequence) < 8:
        # Add the hottest split again
        hottest_split = sorted_splits[0][1]
        if hottest_split["number"] == 0:
            prediction_sequence.append(1)
        elif hottest_split["number"] == 11:
            prediction_sequence.append(2)
        elif hottest_split["number"] == 22:
            prediction_sequence.append(3)
        elif hottest_split["number"] == 33:
            prediction_sequence.append(4)
    
    # Calculate overall confidence
    total_heat = sum(analysis["heat_score"] for _, analysis in split_analysis.items())
    confidence = min(0.95, total_heat / 40) if total_heat > 0 else 0.5
    
    # Create reasoning
    hottest = sorted_splits[0]
    reasoning = f"SPLITS TREND: {hottest[0].replace('_', ' ').title()} es el más caliente (heat: {hottest[1]['heat_score']:.1f})"
    if hottest[1]["gap_since_last"] <= 5:
        reasoning += f" + apareció recientemente (hace {hottest[1]['gap_since_last']} números)"
    
    return {
        "prediction_sequence": prediction_sequence[:8],  # Top 8 splits in order
        "confidence": confidence,
        "reasoning": reasoning,
        "split_analysis": split_analysis,
        "sorted_ranking": [(name, data["heat_score"]) for name, data in sorted_splits]
    }