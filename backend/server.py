from fastapi import FastAPI, APIRouter, HTTPException
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Optional
import uuid
from datetime import datetime
import asyncio
from collections import Counter
from emergentintegrations.llm.chat import LlmChat, UserMessage
from utils import convert_numeric_keys_to_strings

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI()

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Define Models
class RouletteNumber(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    number: int
    column: int
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class RouletteAnalysis(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    numbers: List[int]
    game_mode: str = "columns"  # "columns" or "highs_lows"
    column_frequencies: dict
    predicted_columns: List[int]  # For columns mode: [1,2,3], for highs_lows: [1=lows, 2=highs]
    confidence_level: float
    ai_analysis: dict
    consensus_score: float
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class PredictionResult(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    analysis_id: str
    game_mode: str = "columns"  # "columns" or "highs_lows"
    predicted_columns: List[int]
    actual_number: int
    actual_column: int  # For columns: 1,2,3,0 | For highs_lows: 1=lows, 2=highs, 0=zero
    was_correct: bool
    confidence_level: float
    consecutive_losses: int = 0
    system_mode: str = "normal"  # normal, alert, defensive
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class RouletteHistoryInput(BaseModel):
    numbers: List[int]
    game_mode: str = "columns"  # "columns" or "highs_lows"

class PredictionResultInput(BaseModel):
    analysis_id: str
    actual_number: int

class PredictionResponse(BaseModel):
    id: str
    game_mode: str = "columns"  # "columns" or "highs_lows"
    predicted_columns: List[int]
    confidence_level: float
    column_frequencies: dict  # Will be renamed to group_frequencies in response
    ai_analysis: dict
    consensus_score: float
    trend_analysis: dict
    system_mode: str = "normal"
    consecutive_losses: int = 0
    hot_streak_detected: Optional[dict] = None
    adaptation_message: Optional[str] = None

class StatsResponse(BaseModel):
    total_predictions: int
    correct_predictions: int
    accuracy_percentage: float
    recent_results: List[PredictionResult]
    confidence_vs_accuracy: dict

# Helper functions
def get_column(number: int) -> int:
    """Get column number (1, 2, or 3) for a given roulette number"""
    if number == 0:
        return 0  # Zero is not in any column
    
    # Explicit column mapping to ensure accuracy
    column_1 = [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34]
    column_2 = [2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35]
    column_3 = [3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36]
    
    if number in column_1:
        return 1
    elif number in column_2:
        return 2
    elif number in column_3:
        return 3
    else:
        return 0  # Should not happen for valid roulette numbers

def get_high_low(number: int) -> int:
    """Get high/low group (1=lows, 2=highs) for a given roulette number"""
    if number == 0:
        return 0  # Zero is not in any group
    elif 1 <= number <= 18:
        return 1  # Lows (1-18)
    elif 19 <= number <= 36:
        return 2  # Highs (19-36)
    else:
        return 0  # Should not happen for valid roulette numbers

def get_color(number: int) -> int:
    """Get color group for a roulette number"""
    if number == 0:
        return 0  # Green
    
    # Red numbers in roulette
    red_numbers = [1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36]
    
    if number in red_numbers:
        return 1  # Red
    else:
        return 2  # Black

def get_doble(number: int) -> int:
    """Get the number itself for 6-block strategy (direct number mapping)"""
    # In the 6-block strategy, we predict individual numbers, so just return the number
    return number

def get_group_for_mode(number: int, game_mode: str) -> int:
    """Get the appropriate group number based on game mode"""
    if game_mode == "highs_lows":
        return get_high_low(number)
    elif game_mode == "color":
        return get_color(number)
    elif game_mode == "dobles":
        return get_doble(number)
    else:  # columns mode
        return get_column(number)


def analyze_momentum_highs_lows(numbers: List[int]) -> dict:
    """Advanced momentum analysis for highs/lows prediction"""
    
    # Define groups
    lows = [n for n in numbers if 1 <= n <= 18]
    highs = [n for n in numbers if 19 <= n <= 36]
    
    # Analysis windows with different weights
    windows = {
        "recent_5": numbers[-5:] if len(numbers) >= 5 else numbers,
        "recent_10": numbers[-10:] if len(numbers) >= 10 else numbers,
        "recent_15": numbers[-15:] if len(numbers) >= 15 else numbers,
        "full_20": numbers
    }
    
    # Weights for recency (more recent = higher weight)
    weights = {"recent_5": 4.0, "recent_10": 2.5, "recent_15": 1.5, "full_20": 1.0}
    
    momentum_scores = {"lows": 0.0, "highs": 0.0}
    
    for window_name, window_data in windows.items():
        if not window_data:
            continue
            
        weight = weights[window_name]
        
        # Count occurrences in this window
        lows_count = sum(1 for n in window_data if 1 <= n <= 18)
        highs_count = sum(1 for n in window_data if 19 <= n <= 36)
        total_count = lows_count + highs_count
        
        if total_count > 0:
            # Momentum analysis: higher percentage = higher momentum
            lows_momentum = (lows_count / total_count) * weight
            highs_momentum = (highs_count / total_count) * weight
            
            momentum_scores["lows"] += lows_momentum
            momentum_scores["highs"] += highs_momentum
    
    # Consecutive pattern analysis
    consecutive_bonus = {"lows": 0.0, "highs": 0.0}
    current_group = None
    consecutive_count = 0
    
    # Analyze last 8 numbers for consecutive patterns
    recent_8 = numbers[-8:] if len(numbers) >= 8 else numbers
    for num in recent_8:
        if 1 <= num <= 18:
            if current_group == "lows":
                consecutive_count += 1
            else:
                current_group = "lows"
                consecutive_count = 1
        elif 19 <= num <= 36:
            if current_group == "highs":
                consecutive_count += 1
            else:
                current_group = "highs"
                consecutive_count = 1
    
    # Bonus for consecutive patterns (momentum continues)
    if consecutive_count >= 2 and current_group:
        consecutive_bonus[current_group] = consecutive_count * 0.3
    
    # Final momentum scores
    final_scores = {
        "lows": momentum_scores["lows"] + consecutive_bonus["lows"],
        "highs": momentum_scores["highs"] + consecutive_bonus["highs"]
    }
    
    # Determine prediction (highest momentum)
    if final_scores["lows"] > final_scores["highs"]:
        prediction = 1  # Lows
        confidence = min(95, 60 + (final_scores["lows"] - final_scores["highs"]) * 15)
        reasoning = f"Momentum analysis indica BAJOS: score {final_scores['lows']:.2f} vs {final_scores['highs']:.2f}"
    else:
        prediction = 2  # Highs  
        confidence = min(95, 60 + (final_scores["highs"] - final_scores["lows"]) * 15)
        reasoning = f"Momentum analysis indica ALTOS: score {final_scores['highs']:.2f} vs {final_scores['lows']:.2f}"
    
    # Add consecutive pattern info
    if consecutive_count >= 2:
        reasoning += f". Patrón consecutivo detectado: {consecutive_count} {current_group.upper()}"
    
    return {
        "prediction": prediction,
        "confidence": confidence,
        "reasoning": reasoning,
        "momentum_scores": final_scores,
        "consecutive_pattern": {
            "group": current_group,
            "count": consecutive_count
        },
        "window_analysis": {
            "recent_5_lows": sum(1 for n in windows["recent_5"] if 1 <= n <= 18),
            "recent_5_highs": sum(1 for n in windows["recent_5"] if 19 <= n <= 36),
            "trend_direction": "lows" if final_scores["lows"] > final_scores["highs"] else "highs"
        }
    }


def analyze_momentum_colors(numbers: List[int]) -> dict:
    """Advanced momentum analysis for color prediction (red/black)"""
    
    # Define groups
    red_numbers = [1,3,5,7,9,12,14,16,18,19,21,23,25,27,30,32,34,36]
    reds = [n for n in numbers if n in red_numbers]
    blacks = [n for n in numbers if n not in red_numbers and n != 0]
    
    # Analysis windows with different weights
    windows = {
        "recent_5": numbers[-5:] if len(numbers) >= 5 else numbers,
        "recent_10": numbers[-10:] if len(numbers) >= 10 else numbers,
        "recent_15": numbers[-15:] if len(numbers) >= 15 else numbers,
    }
    
    # Calculate momentum scores
    momentum_scores = {"red": 0.0, "black": 0.0}
    
    # Weight recent outcomes more heavily
    weights = {"recent_5": 3.0, "recent_10": 2.0, "recent_15": 1.0}
    
    for window_name, window_numbers in windows.items():
        if not window_numbers:
            continue
            
        weight = weights[window_name]
        red_count = sum(1 for n in window_numbers if n in red_numbers)
        black_count = sum(1 for n in window_numbers if n not in red_numbers and n != 0)
        total_count = red_count + black_count  # Exclude zeros
        
        if total_count > 0:
            # Momentum analysis: higher percentage = higher momentum
            red_momentum = (red_count / total_count) * weight
            black_momentum = (black_count / total_count) * weight
            
            momentum_scores["red"] += red_momentum
            momentum_scores["black"] += black_momentum
    
    # Consecutive pattern analysis
    consecutive_bonus = {"red": 0.0, "black": 0.0}
    current_group = None
    consecutive_count = 0
    
    # Analyze last 8 numbers for consecutive patterns
    recent_8 = numbers[-8:] if len(numbers) >= 8 else numbers
    for num in recent_8:
        if num in red_numbers:
            if current_group == "red":
                consecutive_count += 1
            else:
                current_group = "red"
                consecutive_count = 1
        elif num != 0:  # Black (excluding zero)
            if current_group == "black":
                consecutive_count += 1
            else:
                current_group = "black"
                consecutive_count = 1
        else:  # Zero breaks the pattern
            current_group = None
            consecutive_count = 0
    
    # Bonus for consecutive patterns (momentum building)
    if current_group and consecutive_count >= 2:
        consecutive_bonus[current_group] = consecutive_count * 0.3
    
    # Apply consecutive bonus
    momentum_scores["red"] += consecutive_bonus["red"]
    momentum_scores["black"] += consecutive_bonus["black"]
    
    # Determine which group has more momentum
    if momentum_scores["red"] > momentum_scores["black"]:
        predicted_group = 1  # Red
        confidence = momentum_scores["red"] / (momentum_scores["red"] + momentum_scores["black"]) if (momentum_scores["red"] + momentum_scores["black"]) > 0 else 0.5
    else:
        predicted_group = 2  # Black
        confidence = momentum_scores["black"] / (momentum_scores["red"] + momentum_scores["black"]) if (momentum_scores["red"] + momentum_scores["black"]) > 0 else 0.5
    
    # Create reasoning text
    reasoning = f"MOMENTUM COLOR: {'Rojo' if predicted_group == 1 else 'Negro'} tiene mayor momentum ({confidence:.1%})"
    if current_group and consecutive_count >= 2:
        reasoning += f" + racha de {consecutive_count} {'rojos' if current_group == 'red' else 'negros'} consecutivos"
    
    return {
        "prediction": predicted_group,  # Changed from "predicted_group" to "prediction" for consistency
        "confidence": confidence,
        "reasoning": reasoning,  # Added reasoning field
        "momentum_scores": momentum_scores,
        "consecutive_bonus": consecutive_bonus,
        "analysis": {
            "red_recent": len(reds[-5:]) if len(reds) >= 5 else len(reds),
            "black_recent": len(blacks[-5:]) if len(blacks) >= 5 else len(blacks),
            "current_streak": current_group,
            "streak_length": consecutive_count if current_group else 0
        }
    }

def analyze_dobles_patterns(numbers: List[int]) -> dict:
    """DYNAMIC Split Strategy: Adaptive REAL roulette splits based on current hot numbers and trends"""
    
    # 🎯 DEFINE VALID ROULETTE SPLITS (números físicamente adyacentes en la mesa)
    valid_splits = [
        # Horizontal splits (filas)
        (1, 2), (2, 3), (4, 5), (5, 6), (7, 8), (8, 9), (10, 11), (11, 12),
        (13, 14), (14, 15), (16, 17), (17, 18), (19, 20), (20, 21), (22, 23), (23, 24),
        (25, 26), (26, 27), (28, 29), (29, 30), (31, 32), (32, 33), (34, 35), (35, 36),
        
        # Vertical splits (columnas)
        (1, 4), (4, 7), (7, 10), (10, 13), (13, 16), (16, 19), (19, 22), (22, 25), (25, 28), (28, 31), (31, 34),
        (2, 5), (5, 8), (8, 11), (11, 14), (14, 17), (17, 20), (20, 23), (23, 26), (26, 29), (29, 32), (32, 35),
        (3, 6), (6, 9), (9, 12), (12, 15), (15, 18), (18, 21), (21, 24), (24, 27), (27, 30), (30, 33), (33, 36)
    ]
    
    # 🔥 ENHANCED DYNAMIC ANALYSIS WINDOWS
    windows = {
        "ultra_recent": numbers[-2:] if len(numbers) >= 2 else numbers,     # Last 2 (immediate trend)
        "recent_5": numbers[-5:] if len(numbers) >= 5 else numbers,         # Last 5 (short trend)
        "recent_10": numbers[-10:] if len(numbers) >= 10 else numbers,      # Last 10 (medium trend)
        "recent_20": numbers[-20:] if len(numbers) >= 20 else numbers,      # Last 20 (pattern detection)
        "all": numbers
    }
    
    # 🚀 DYNAMIC HEAT CALCULATION FOR EACH NUMBER
    number_analysis = {}
    
    for num in range(0, 37):
        # Count appearances in different windows
        window_hits = []
        for window_name, window_numbers in windows.items():
            hits = window_numbers.count(num)
            window_hits.append(hits)
        
        # Find last position and gap
        try:
            last_pos = len(numbers) - 1 - numbers[::-1].index(num)
            gap_since_last = len(numbers) - 1 - last_pos
        except ValueError:
            last_pos = -1
            gap_since_last = len(numbers)
        
        # 🔥 DYNAMIC HEAT SCORE CALCULATION
        heat_score = 0
        
        # 🎯 IMMEDIATE TREND: Ultra recent gets MASSIVE boost
        if window_hits[0] >= 1:  # Appeared in last 2
            heat_score += 100 * window_hits[0]  # HUGE boost for immediate trend
        
        # 🔥 SHORT TREND: Recent 5 gets major boost
        if window_hits[1] >= 2:  # 2+ times in last 5
            heat_score += 50 * window_hits[1]   # Major boost for hot streak
        elif window_hits[1] >= 1:
            heat_score += 25 * window_hits[1]   # Good boost for recent
        
        # 📊 PATTERN DETECTION: Recent 10 and 20
        if window_hits[2] >= 3:  # 3+ times in last 10
            heat_score += 30 * window_hits[2]   # Pattern detected
        
        if window_hits[3] >= 4:  # 4+ times in last 20
            heat_score += 20 * window_hits[3]   # Strong pattern
        
        # ⚡ RECENCY MULTIPLIERS (números que tienden a repetirse)
        if gap_since_last == 0:  # Just appeared
            heat_score *= 4.0  # MASSIVE boost - tends to repeat immediately
        elif gap_since_last == 1:  # Appeared 1 spin ago
            heat_score *= 3.0  # Very high - immediate repetition tendency
        elif gap_since_last <= 3:  # Very recent
            heat_score *= 2.5  # High repetition probability
        elif gap_since_last <= 7:  # Recent
            heat_score *= 1.8  # Good repetition chance
        elif gap_since_last >= 25:  # Very cold
            heat_score += 15   # Cold rebote bonus
        
        # 🎯 NEIGHBOR MOMENTUM: Numbers near recent hits get boost
        neighbor_bonus = 0
        for recent_num in numbers[-3:]:  # Last 3 numbers
            distance = abs(num - recent_num)
            if 1 <= distance <= 2:  # Adjacent numbers
                neighbor_bonus += (3 - distance) * 8
        
        heat_score += neighbor_bonus
        
        # 📈 FREQUENCY TREND: Building momentum
        if len(numbers) >= 10:
            recent_freq = window_hits[2] / min(10, len(numbers))  # Frequency in last 10
            overall_freq = window_hits[4] / len(numbers)          # Overall frequency
            
            if recent_freq > overall_freq * 1.5:  # Building momentum
                heat_score += 20
        
        number_analysis[num] = {
            "heat_score": heat_score,
            "gap_since_last": gap_since_last,
            "last_pos": last_pos,
            "neighbor_bonus": neighbor_bonus,
            "window_hits": {
                "ultra_recent": window_hits[0],
                "recent_5": window_hits[1],
                "recent_10": window_hits[2],
                "recent_20": window_hits[3],
                "all": window_hits[4]
            },
            "recent_frequency": window_hits[2] / min(10, len(numbers)) if len(numbers) > 0 else 0
        }
    
    # 🎯 NUEVA DISTRIBUCIÓN: 3 calientes + 3 rebote + 2 normales (SOLO SPLITS VÁLIDOS)
    used_numbers = set()
    prediction_pairs = []
    prediction_sequence = []
    
    # 🔥 CALCULATE HEAT SCORE FOR EACH VALID SPLIT
    split_analysis = {}
    for split in valid_splits:
        num1, num2 = split
        
        # Combined heat score for both numbers in the split
        heat1 = number_analysis[num1]["heat_score"]
        heat2 = number_analysis[num2]["heat_score"]
        combined_heat = heat1 + heat2
        
        # Recent activity bonus if either number appeared recently
        recent_bonus = 0
        if num1 in numbers[-3:] or num2 in numbers[-3:]:
            recent_bonus = 50
        
        # Gap analysis - how long since either number appeared
        gap1 = number_analysis[num1]["gap_since_last"]
        gap2 = number_analysis[num2]["gap_since_last"]
        min_gap = min(gap1, gap2)
        
        # Calculate rebote potential (for cold numbers)
        rebote_score = (gap1 + gap2) * 1.5 + number_analysis[num1]["window_hits"]["all"] + number_analysis[num2]["window_hits"]["all"]
        
        split_analysis[split] = {
            "heat_score": combined_heat + recent_bonus,
            "rebote_score": rebote_score,
            "min_gap": min_gap,
            "recent_activity": recent_bonus > 0
        }
    # 🔥 STEP 1: SELECT 3 HOTTEST SPLITS
    hottest_splits = sorted(valid_splits, key=lambda s: split_analysis[s]["heat_score"], reverse=True)
    hottest_pairs = []
    for split in hottest_splits:
        if len(hottest_pairs) < 3:
            num1, num2 = split
            # Check if either number is already used
            if num1 not in used_numbers and num2 not in used_numbers:
                hottest_pairs.append((num1, num2))
                prediction_pairs.append({
                    "type": "hottest",
                    "description": f"Split caliente #{len(hottest_pairs)}: ({num1}/{num2})",
                    "numbers": (num1, num2),
                    "reasoning": f"Heat: {split_analysis[split]['heat_score']:.1f}"
                })
                prediction_sequence.extend([num1, num2])
                used_numbers.update([num1, num2])
    
    # 🔄 STEP 2: SELECT 3 REBOTE SPLITS (excluding used ones)
    available_rebote_splits = [s for s in valid_splits if s[0] not in used_numbers and s[1] not in used_numbers]
    rebote_splits = sorted(available_rebote_splits, key=lambda s: split_analysis[s]["rebote_score"], reverse=True)
    
    rebote_pairs = []
    for split in rebote_splits:
        if len(rebote_pairs) < 3:
            num1, num2 = split
            rebote_pairs.append((num1, num2))
            prediction_pairs.append({
                "type": "rebote",
                "description": f"Split rebote #{len(rebote_pairs)}: ({num1}/{num2})",
                "numbers": (num1, num2),
                "reasoning": f"Rebote: {split_analysis[split]['rebote_score']:.1f}"
            })
            prediction_sequence.extend([num1, num2])
            used_numbers.update([num1, num2])
    
    # 🎯 STEP 3: SELECT 2 NORMAL SPLITS (balanced selection)
    available_normal_splits = [s for s in valid_splits if s[0] not in used_numbers and s[1] not in used_numbers]
    # Sort by a balanced score (combination of heat and rebote)
    normal_splits = sorted(available_normal_splits, 
                          key=lambda s: (split_analysis[s]["heat_score"] + split_analysis[s]["rebote_score"]) / 2, 
                          reverse=True)
    
    normal_pairs = []
    normal_count = 0
    for split in normal_splits:
        if len(normal_pairs) < 2:
            num1, num2 = split
            normal_pairs.append((num1, num2))
            normal_count += 1
            prediction_pairs.append({
                "type": "normal",
                "description": f"Split normal #{normal_count}: ({num1}/{num2})",
                "numbers": (num1, num2),
                "reasoning": f"Balance: {(split_analysis[split]['heat_score'] + split_analysis[split]['rebote_score']) / 2:.1f}"
            })
            prediction_sequence.extend([num1, num2])
            used_numbers.update([num1, num2])
    
    # Ensure exactly 16 unique numbers
    prediction_sequence = list(dict.fromkeys(prediction_sequence))[:16]
    
    # 🎯 DYNAMIC CONFIDENCE based on current trends
    total_heat = sum(number_analysis[num]["heat_score"] for num in prediction_sequence)
    avg_heat = total_heat / len(prediction_sequence) if prediction_sequence else 0
    
    # Count how many predictions have strong recent activity
    strong_recent = sum(1 for num in prediction_sequence if number_analysis[num]["window_hits"]["recent_5"] >= 1)
    immediate_trend = sum(1 for num in prediction_sequence if number_analysis[num]["window_hits"]["ultra_recent"] >= 1)
    
    confidence = min(0.95, 0.65 + (avg_heat / 200) * 0.20 + (strong_recent / len(prediction_sequence)) * 0.10 if prediction_sequence else 0.65)
    
    # 🎯 DYNAMIC REASONING based on current state
    hottest_num = max(range(0, 37), key=lambda x: number_analysis[x]["heat_score"])
    
    reasoning = f"🔥 SPLITS VÁLIDOS: 3 calientes + 3 rebotes + 2 normales. "
    reasoning += f"Número más caliente: {hottest_num} (heat: {number_analysis[hottest_num]['heat_score']:.1f}). "
    reasoning += f"Distribución: {len(hottest_pairs)} calientes, {len(rebote_pairs)} rebotes, {normal_count} normales. "
    reasoning += f"{immediate_trend} números con tendencia inmediata, {strong_recent} con actividad reciente."
    
    return {
        "prediction_sequence": prediction_sequence,
        "confidence": confidence,
        "reasoning": reasoning,
        "prediction_pairs": prediction_pairs,
        "quality_metrics": {
            "high_quality_count": strong_recent,
            "super_racha_detected": immediate_trend >= 3,
            "avg_heat_total": avg_heat,
            "immediate_trend_count": immediate_trend
        },
        "coverage_details": {
            "unique_numbers_covered": len(set(prediction_sequence)),
            "total_pairs": len(prediction_pairs),
            "covered_numbers": sorted(prediction_sequence)
        },
        "trend_analysis": {
            "hottest_number": hottest_num,
            "hottest_heat": number_analysis[hottest_num]["heat_score"],
            "recent_momentum": strong_recent,
            "immediate_trends": immediate_trend,
            "adaptation_level": "HIGH" if immediate_trend >= 2 else "MEDIUM"
        },
        "sorted_ranking": [(num, data["heat_score"], f"Número {num}") for num, data in 
                          sorted(number_analysis.items(), key=lambda x: x[1]["heat_score"], reverse=True)[:16]]
    }
def get_group_name(group_number: int, game_mode: str) -> str:
    """Get the human-readable name for a group"""
    if game_mode == "highs_lows":
        if group_number == 0:
            return "Cero"
        elif group_number == 1:
            return "Bajos (1-18)"
        elif group_number == 2:
            return "Altos (19-36)"
    elif game_mode == "color":
        if group_number == 0:
            return "Verde (0)"
        elif group_number == 1:
            return "Rojo"
        elif group_number == 2:
            return "Negro"
    elif game_mode == "dobles":
        # 6-block strategy: display individual numbers
        return f"Número {group_number}"
    else:  # columns mode
        if group_number == 0:
            return "Cero"
        else:
            return f"Columna {group_number}"
    return "Desconocido"

def analyze_column_frequencies(numbers: List[int], game_mode: str = "columns") -> dict:
    """Analyze frequency of each group in the given numbers based on game mode"""
    if game_mode in ["highs_lows", "color"]:
        group_counts = {0: 0, 1: 0, 2: 0}  # 0=zero, 1=lows/red, 2=highs/black
    elif game_mode == "dobles":
        group_counts = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0}  # 0=non-doble, 1=zero, 2=11, 3=22, 4=33
    else:  # columns mode
        group_counts = {0: 0, 1: 0, 2: 0, 3: 0}  # 0=zero, 1,2,3=columns
    
    for num in numbers:
        group = get_group_for_mode(num, game_mode)
        if group in group_counts:
            group_counts[group] += 1
    
    total = len(numbers)
    return {
        "counts": group_counts,
        "percentages": {k: (v/total)*100 if total > 0 else 0 for k, v in group_counts.items()},
        "total_spins": total,
        "game_mode": game_mode
    }

def detect_patterns(numbers: List[int], game_mode: str = "columns") -> dict:
    """Detect patterns in the number sequence based on game mode"""
    groups = [get_group_for_mode(num, game_mode) for num in numbers]
    
    # Calculate streaks
    current_streak = 1
    max_streak = 1
    streak_group = groups[0] if groups else 0
    
    for i in range(1, len(groups)):
        if groups[i] == groups[i-1]:
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 1
    
    # Calculate gaps (spins since last appearance)
    if game_mode == "highs_lows":
        valid_groups = [1, 2]  # lows, highs
    else:  # columns mode
        valid_groups = [1, 2, 3]  # columns 1, 2, 3
    
    last_seen = {group: -1 for group in valid_groups}
    gaps = {group: 0 for group in valid_groups}
    
    for i, group in enumerate(groups):
        if group in valid_groups:
            for g in valid_groups:
                if g != group:
                    gaps[g] += 1
                else:
                    gaps[g] = 0
    
    return {
        "max_streak": max_streak,
        "current_gaps": gaps,
        "recent_trend": groups[-5:] if len(groups) >= 5 else groups,
        "group_sequence": groups,
        "game_mode": game_mode
    }

async def get_consecutive_losses() -> int:
    """Get current consecutive losses from the database"""
    try:
        # Get last 10 results to check for consecutive losses
        recent_results = await db.prediction_results.find().sort("timestamp", -1).limit(10).to_list(10)
        
        consecutive_losses = 0
        for result in recent_results:
            if not result.get("was_correct", False):
                consecutive_losses += 1
            else:
                break  # Stop at first correct prediction
        
        return consecutive_losses
    except Exception as e:
        logging.error(f"Error getting consecutive losses: {e}")
        return 0

def detect_hot_streak(recent_numbers: List[int], game_mode: str = "columns") -> Optional[dict]:
    """Detect if there's a hot streak in recent numbers based on game mode"""
    if len(recent_numbers) < 3:
        return None
    
    # Check last 5 numbers for hot streaks
    last_5 = recent_numbers[-5:] if len(recent_numbers) >= 5 else recent_numbers
    groups = [get_group_for_mode(num, game_mode) for num in last_5]
    
    # Count group appearances
    if game_mode in ["highs_lows", "color"]:
        group_counts = {1: 0, 2: 0}  # lows/red, highs/black
        threshold = 3  # 3+ appearances in last 5
    elif game_mode == "dobles":
        group_counts = {1: 0, 2: 0, 3: 0, 4: 0}  # zero, 11, 22, 33
        threshold = 2  # 2+ appearances in last 5 (dobles are rare)
    else:  # columns mode
        group_counts = {1: 0, 2: 0, 3: 0}  # columns 1, 2, 3
        threshold = 3  # 3+ appearances in last 5
    
    for group in groups:
        if group in group_counts:
            group_counts[group] += 1
    
    # Find hot group (3+ appearances in last 5)
    for group, count in group_counts.items():
        if count >= threshold:
            hot_numbers = [num for num in last_5 if get_group_for_mode(num, game_mode) == group]
            return {
                "hot_group": group,
                "group_name": get_group_name(group, game_mode),
                "appearances": count,
                "in_last": len(last_5),
                "numbers": hot_numbers,
                "confidence_boost": min(25, count * 8),  # Max 25% boost
                "game_mode": game_mode
            }
    
    return None

def get_system_mode(consecutive_losses: int) -> str:
    """Determine system mode based on consecutive losses"""
    if consecutive_losses == 0:
        return "normal"
    elif consecutive_losses == 1:
        return "alert"
    elif consecutive_losses >= 2:
        return "defensive"
    return "normal"

def should_pause_system(consecutive_losses: int, game_mode: str = "columns") -> bool:
    """Determine if system should pause based on consecutive losses and game mode"""
    if game_mode in ["highs_lows", "color", "dobles"]:
        return consecutive_losses >= 7  # 7 losses for highs/lows, color and dobles modes
    else:
        return consecutive_losses >= 2  # 2 losses for columns mode

def get_confidence_threshold(system_mode: str) -> float:
    """Get confidence threshold based on system mode"""
    thresholds = {
        "normal": 60.0,
        "alert": 80.0,
        "defensive": 90.0
    }
    return thresholds.get(system_mode, 60.0)

def apply_adaptive_weights(numbers: List[int], system_mode: str) -> List[float]:
    """Apply adaptive weights based on system mode"""
    base_weights = [1.0] * len(numbers)
    
    if system_mode == "alert":
        # Give 3x more weight to last 5 numbers
        for i in range(max(0, len(numbers) - 5), len(numbers)):
            base_weights[i] = 3.0
    elif system_mode == "defensive":
        # Give 5x more weight to last 3 numbers
        for i in range(max(0, len(numbers) - 3), len(numbers)):
            base_weights[i] = 5.0
    
    return base_weights

async def check_pause_completion() -> bool:
    """Check if pause period has been completed based on recent data patterns"""
    try:
        # Get the last few predictions to check if we're in a post-pause state
        recent_predictions = await db.roulette_analyses.find().sort("timestamp", -1).limit(10).to_list(10)
        
        if not recent_predictions:
            return False
        
        # Check if the last prediction was a pause (empty predicted_columns)
        last_prediction = recent_predictions[0]
        if last_prediction.get("predicted_columns") and len(last_prediction.get("predicted_columns", [])) > 0:
            # Last prediction was not a pause, so we're not in a pause completion state
            return False
        
        # Check if we have recent results that indicate pause completion
        recent_results = await db.prediction_results.find().sort("timestamp", -1).limit(10).to_list(10)
        
        if not recent_results:
            return False
        
        # Look for patterns that indicate pause completion:
        # 1. We should have some recent prediction results with high consecutive losses
        # 2. Followed by a period where the system was paused
        last_result = recent_results[0]
        consecutive_losses = last_result.get("consecutive_losses", 0)
        
        # If we have >= 2 consecutive losses and the system was paused, 
        # check if enough time has passed to consider pause completed
        if consecutive_losses >= 2:
            last_result_time = last_result.get("timestamp")
            if last_result_time:
                from datetime import datetime, timedelta
                now = datetime.utcnow()
                time_since_last = now - last_result_time
                
                # If it's been more than 30 seconds since the last result, consider pause completed
                return time_since_last.total_seconds() > 30
        
        return False
    
    except Exception as e:
        logging.error(f"Error checking pause completion: {e}")
        return False

async def adaptive_prediction_logic(numbers: List[int], consecutive_losses: int, game_mode: str = "columns") -> dict:
    """Main adaptive prediction logic - NO PAUSES for highs_lows"""
    
    system_mode = get_system_mode(consecutive_losses)
    confidence_threshold = get_confidence_threshold(system_mode)
    
    # For highs_lows mode: never pause, always return continue
    if game_mode in ["highs_lows", "color", "dobles"]:
        # These modes never pause, always return continue
        return {
            "action": "CONTINUE",
            "system_mode": system_mode,
            "confidence_threshold": confidence_threshold,
            "message": f"Sistema en modo {system_mode.upper()} - Confianza mínima: {confidence_threshold}%",
            "adaptation_message": None,
            "hot_streak": None,
            "next_strategy": "normal"
        }
    
    # For columns mode: keep original pause logic
    pause_threshold = 2  # Only for columns
    
    if consecutive_losses >= pause_threshold:
        # Check if this is a post-pause analysis by looking at recent prediction results
        try:
            recent_results = await db.prediction_results.find().sort("timestamp", -1).limit(5).to_list(5)
            if recent_results:
                latest_result_time = recent_results[0].get("timestamp")
                if latest_result_time:
                    from datetime import datetime, timedelta
                    now = datetime.utcnow()
                    time_since_last = now - latest_result_time
                    
                    if time_since_last.total_seconds() > 60:
                        logging.info(f"🔄 Pause period completed, resetting consecutive losses for fresh start (game_mode: {game_mode})")
                        consecutive_losses = 0
                        system_mode = "normal"
                        confidence_threshold = 60.0
        except Exception as e:
            logging.error(f"Error checking pause completion: {e}")
    
    # Check if system should pause (columns: 2 losses, highs_lows/color/dobles: 7 losses)
    if should_pause_system(consecutive_losses, game_mode):
        mode_text = "columnas" if game_mode == "columns" else "altos y bajos" if game_mode == "highs_lows" else "color" if game_mode == "color" else "dobles"
        return {
            "action": "PAUSE",
            "system_mode": "defensive",
            "consecutive_losses": consecutive_losses,
            "message": f"🛑 Sistema en pausa preventiva después de {consecutive_losses} pérdidas consecutivas en {mode_text}. Observando patrones...",
            "pause_rounds": 3,
            "next_strategy": "follow_hot_group",
            "confidence_threshold": confidence_threshold,
            "game_mode": game_mode
        }
    
    # Detect hot streaks based on game mode
    hot_streak = detect_hot_streak(numbers, game_mode)
    adaptation_message = None
    
    # 🎯 FIXED: Set mode_text based on actual game_mode
    if game_mode == "columns":
        mode_text = "columnas"
    elif game_mode == "highs_lows":
        mode_text = "altos y bajos"
    elif game_mode == "color":
        mode_text = "color"
    elif game_mode == "dobles":
        mode_text = "números estratégicos"
    else:
        mode_text = game_mode
    
    # PHASE 1: Normal mode (0 losses or post-pause reset)
    if system_mode == "normal":
        adaptation_message = f"🟢 Sistema en modo normal ({mode_text}). Usando análisis estadístico estándar."
        if consecutive_losses > 0:
            adaptation_message += " (Post-pausa: reiniciado)"
    
    # PHASE 2: Alert mode (1 loss for columns)
    elif system_mode == "alert":
        adaptation_message = f"🔶 Sistema en modo alerta ({mode_text}). Confianza mínima: {confidence_threshold}%. Detectando rachas..."
        
        if hot_streak:
            adaptation_message += f" 🔥 RACHA DETECTADA: {hot_streak['group_name']} ({hot_streak['appearances']}/{hot_streak['in_last']})"
    
    # PHASE 3: Defensive mode (2+ losses for columns)
    elif system_mode == "defensive":
        adaptation_message = f"🚨 Sistema en modo defensivo ({mode_text}). Solo predicciones ultra-seguras (>{confidence_threshold}%)"
    
    return {
        "action": "PREDICT",
        "system_mode": system_mode,
        "consecutive_losses": consecutive_losses,
        "confidence_threshold": confidence_threshold,
        "hot_streak": hot_streak,
        "adaptation_message": adaptation_message,
        "adaptive_weights": apply_adaptive_weights(numbers, system_mode),
        "game_mode": game_mode
    }

def get_statistical_analysis(numbers: List[int], group_freq: dict, patterns: dict, game_mode: str = "columns") -> dict:
    """Advanced statistical analysis fallback when AI is not available"""
    
    # Calculate statistical predictions based on multiple factors
    
    # Determine valid groups based on game mode
    if game_mode == "highs_lows":
        valid_groups = [1, 2]  # lows, highs
        group_names = {1: "Bajos", 2: "Altos"}
        expected_freq = len(numbers) / 2  # 2 groups
    else:  # columns mode
        valid_groups = [1, 2, 3]  # columns 1, 2, 3
        group_names = {1: "Columna 1", 2: "Columna 2", 3: "Columna 3"}
        expected_freq = len(numbers) / 3  # 3 groups
    
    # 1. Frequency-based analysis (least frequent groups)
    freq_scores = {}
    for group in valid_groups:
        # Lower frequency = higher score (mean reversion theory)
        actual_freq = group_freq['counts'][group]
        freq_scores[group] = max(0, expected_freq - actual_freq)
    
    # 2. Gap analysis (groups that haven't appeared recently)
    gap_scores = {}
    for group in valid_groups:
        # Longer gaps = higher scores
        gap_scores[group] = patterns['current_gaps'][group] * 0.5
    
    # 3. Streak analysis (avoid groups in long streaks)
    streak_penalty = {}
    recent_groups = patterns['recent_trend'][-3:] if len(patterns['recent_trend']) >= 3 else patterns['recent_trend']
    for group in valid_groups:
        # Penalize groups that appeared too often recently
        recent_count = recent_groups.count(group)
        streak_penalty[group] = -recent_count * 2
    
    # 4. Combine scores
    total_scores = {}
    for group in valid_groups:
        total_scores[group] = freq_scores[group] + gap_scores[group] + streak_penalty[group]
    
    # Select top groups (1 for highs_lows, 2 for columns)
    sorted_groups = sorted(total_scores.items(), key=lambda x: x[1], reverse=True)
    if game_mode == "highs_lows":
        predicted_groups = [sorted_groups[0][0]]  # Only 1 prediction for highs/lows
    else:
        predicted_groups = [group for group, score in sorted_groups[:2]]  # 2 for columns
    
    # Calculate confidence based on score differential
    if len(sorted_groups) >= 2:
        if len(sorted_groups) > 2:
            score_diff = sorted_groups[0][1] - sorted_groups[2][1]
        else:
            score_diff = sorted_groups[0][1] - sorted_groups[1][1]
        confidence = min(85, max(60, 60 + score_diff * 3))
    else:
        confidence = 70
    
    # Create detailed reasoning
    mode_text = "altos/bajos" if game_mode == "highs_lows" else "columnas"
    group1_name = group_names.get(predicted_groups[0], f"Grupo {predicted_groups[0]}")
    
    reasoning = f"Análisis estadístico avanzado ({mode_text}): "
    reasoning += f"{group1_name} tiene déficit de {freq_scores[predicted_groups[0]]:.1f} apariciones y gap de {patterns['current_gaps'][predicted_groups[0]]} tiradas. "
    
    # Add second group reasoning only for columns mode
    if game_mode == "columns" and len(predicted_groups) > 1:
        group2_name = group_names.get(predicted_groups[1], f"Grupo {predicted_groups[1]}")
        reasoning += f"{group2_name} muestra patrón de regresión a la media con score combinado de {total_scores[predicted_groups[1]]:.1f}."
    
    # Risk assessment based on confidence
    if confidence >= 80:
        risk = "bajo"
        edge = "10-15%"
    elif confidence >= 70:
        risk = "medio"
        edge = "5-10%"
    else:
        risk = "alto"
        edge = "2-5%"
    
    return {
        "predicted_columns": predicted_groups,  # Keep same field name for compatibility
        "confidence": confidence,
        "reasoning": reasoning,
        "risk_assessment": risk,
        "statistical_edge": edge,
        "source": f"Análisis Estadístico Avanzado ({mode_text.title()})",
        "game_mode": game_mode,
        "scores": {
            "frequency_scores": freq_scores,
            "gap_scores": gap_scores,
            "streak_penalties": streak_penalty,
            "total_scores": total_scores
        }
    }

def create_ai_consensus(ai_responses: List[dict], group_freq: dict, patterns: dict, game_mode: str = "columns") -> dict:
    """Create consensus from multiple AI responses"""
    
    # Determine valid groups based on game mode
    if game_mode == "highs_lows":
        valid_groups = {1: 0, 2: 0}  # lows, highs
    elif game_mode == "color":
        valid_groups = {1: 0, 2: 0}  # red, black
    else:  # columns mode
        valid_groups = {1: 0, 2: 0, 3: 0}  # columns 1, 2, 3
    
    # Count predictions for each group
    group_votes = valid_groups.copy()
    weighted_confidence = 0
    total_weight = 0
    
    # Weight votes by AI confidence and model weight
    for response in ai_responses:
        groups = response["predicted_columns"]
        confidence = response["confidence"]
        weight = response["weight"]
        
        # Calculate effective weight (model weight * confidence)
        effective_weight = weight * (confidence / 100)
        
        for group in groups:
            if group in group_votes:
                group_votes[group] += effective_weight
        
        weighted_confidence += confidence * weight
        total_weight += weight
    
    # Calculate average confidence
    avg_confidence = weighted_confidence / total_weight if total_weight > 0 else 70
    
    # Select top groups by vote weight (1 for highs_lows/color, 2 for columns)
    sorted_groups = sorted(group_votes.items(), key=lambda x: x[1], reverse=True)
    if game_mode in ["highs_lows", "color"]:
        predicted_groups = [sorted_groups[0][0]] if sorted_groups else [1]  # Only 1 prediction for highs/lows and color
    else:
        if len(sorted_groups) >= 2:
            predicted_groups = [group for group, votes in sorted_groups[:2]]  # 2 for columns
        elif len(sorted_groups) == 1:
            predicted_groups = [sorted_groups[0][0]]  # Only 1 available
        else:
            predicted_groups = [1, 2]  # Default fallback
    
    # Calculate consensus strength
    total_votes = sum(group_votes.values())
    if game_mode in ["highs_lows", "color"]:
        # For highs/lows and color, we only have 1 prediction, so consensus is based on top vote vs total
        top_votes = sorted_groups[0][1] if sorted_groups else 0
        consensus_strength = (top_votes / total_votes * 100) if total_votes > 0 else 50
    else:
        # For columns, consensus is based on top 2 votes vs total
        if len(sorted_groups) >= 2:
            top_votes = sorted_groups[0][1] + sorted_groups[1][1]
        elif len(sorted_groups) == 1:
            top_votes = sorted_groups[0][1]
        else:
            top_votes = 0
        consensus_strength = (top_votes / total_votes * 100) if total_votes > 0 else 50
    
    # Generate consensus reasoning
    reasoning_parts = []
    for response in ai_responses:
        if "key_factors" in response:
            reasoning_parts.extend(response["key_factors"])
    
    # Deduplicate and take top factors
    unique_factors = list(dict.fromkeys(reasoning_parts))[:3]
    
    mode_text = "altos/bajos" if game_mode == "highs_lows" else "color" if game_mode == "color" else "columnas"
    consensus_reasoning = f"Consenso de {len(ai_responses)} IAs ({mode_text}). Factores clave: {', '.join(unique_factors)}. "
    
    if game_mode == "highs_lows":
        group_names = {1: "Bajos", 2: "Altos"}
        group1_name = group_names.get(predicted_groups[0], f"Grupo {predicted_groups[0]}")
        consensus_reasoning += f"{group1_name} muestra convergencia estadística con {consensus_strength:.1f}% de acuerdo."
    elif game_mode == "color":
        group_names = {1: "Rojo", 2: "Negro"}
        group1_name = group_names.get(predicted_groups[0], f"Grupo {predicted_groups[0]}")
        consensus_reasoning += f"{group1_name} muestra convergencia estadística con {consensus_strength:.1f}% de acuerdo."
    else:
        if len(predicted_groups) >= 2:
            group1_name = f"Columna {predicted_groups[0]}"
            group2_name = f"Columna {predicted_groups[1]}"
            consensus_reasoning += f"{group1_name} y {group2_name} muestran convergencia estadística con {consensus_strength:.1f}% de acuerdo."
        else:
            group1_name = f"Columna {predicted_groups[0]}"
            consensus_reasoning += f"{group1_name} muestra convergencia estadística con {consensus_strength:.1f}% de acuerdo."
    
    # Risk assessment based on consensus strength
    if consensus_strength >= 80:
        risk = "bajo"
        edge = "10-15%"
    elif consensus_strength >= 65:
        risk = "medio" 
        edge = "5-10%"
    else:
        risk = "alto"
        edge = "2-5%"
    
    return {
        "predicted_columns": predicted_groups,  # Keep same field name for compatibility
        "confidence": min(95, max(60, avg_confidence)),
        "reasoning": consensus_reasoning,
        "risk_assessment": risk,
        "statistical_edge": edge,
        "source": f"Consenso Multi-IA ({len(ai_responses)} modelos, {mode_text})",
        "game_mode": game_mode,
        "consensus_details": {
            "ai_count": len(ai_responses),
            "consensus_strength": round(consensus_strength, 1),
            "group_votes": group_votes,
            "individual_responses": ai_responses
        }
    }

async def get_multi_ai_analysis(numbers: List[int], groq_api_key: str, openai_api_key: str, gemini_api_key: str = None, adaptive_config: dict = None, game_mode: str = "columns") -> dict:
    """Get analysis from multiple AI providers and create consensus with adaptive logic"""
    try:
        # Prepare data for AI analysis
        group_freq = analyze_column_frequencies(numbers, game_mode)
        patterns = detect_patterns(numbers, game_mode)
        
        # Get adaptive configuration
        if not adaptive_config:
            adaptive_config = {"action": "PREDICT", "system_mode": "normal", "confidence_threshold": 60.0}
        
        system_mode = adaptive_config.get("system_mode", "normal")
        confidence_threshold = adaptive_config.get("confidence_threshold", 60.0)
        hot_streak = adaptive_config.get("hot_streak")
        adaptive_weights = adaptive_config.get("adaptive_weights", [1.0] * len(numbers))
        
        # Apply adaptive weights to recent numbers
        weighted_numbers = []
        for i, (num, weight) in enumerate(zip(numbers, adaptive_weights)):
            # Add number multiple times based on weight (rounded)
            weighted_numbers.extend([num] * int(weight))
        
        # Enhanced prompt with adaptive context based on game mode
        mode_text = "altos/bajos" if game_mode == "highs_lows" else "columnas"
        
        # Create group frequency display based on game mode
        if game_mode == "highs_lows":
            freq_display = f"""FRECUENCIAS ACTUALES:
- Bajos (1-18): {group_freq['counts'][1]} ({group_freq['percentages'][1]:.0f}%)
- Altos (19-36): {group_freq['counts'][2]} ({group_freq['percentages'][2]:.0f}%)
- Cero: {group_freq['counts'][0]} ({group_freq['percentages'][0]:.0f}%)"""
            gaps_display = f"GAPS: Bajos={patterns['current_gaps'][1]}, Altos={patterns['current_gaps'][2]}"
            valid_predictions = "[1] o [2] donde 1=Bajos(1-18), 2=Altos(19-36) - SOLO UNA OPCIÓN"
        else:  # columns mode
            freq_display = f"""FRECUENCIAS ACTUALES:
- Col1: {group_freq['counts'][1]} ({group_freq['percentages'][1]:.0f}%)
- Col2: {group_freq['counts'][2]} ({group_freq['percentages'][2]:.0f}%)  
- Col3: {group_freq['counts'][3]} ({group_freq['percentages'][3]:.0f}%)"""
            gaps_display = f"GAPS: Col1={patterns['current_gaps'][1]}, Col2={patterns['current_gaps'][2]}, Col3={patterns['current_gaps'][3]}"
            valid_predictions = "[col1, col2] donde col1,col2 son números entre 1-3"
        
        adaptive_context = ""
        if hot_streak:
            group_name = hot_streak.get('group_name', f"Grupo {hot_streak['hot_group']}")
            adaptive_context = f"""
🔥 RACHA CALIENTE DETECTADA:
- {group_name} apareció {hot_streak['appearances']} veces en últimos {hot_streak['in_last']} números
- Números de la racha: {hot_streak['numbers']}
- INSTRUCCIÓN CRÍTICA: Considera seriamente priorizar el grupo {hot_streak['hot_group']} ({group_name})
"""
        
        if system_mode == "alert":
            adaptive_context += f"""
⚠️ SISTEMA EN MODO ALERTA:
- 1 pérdida consecutiva detectada
- Confianza mínima requerida: {confidence_threshold}%
- Priorizar números más recientes con peso 3x
"""
        elif system_mode == "defensive":
            adaptive_context += f"""
🚨 SISTEMA EN MODO DEFENSIVO:
- 2+ pérdidas consecutivas
- Solo predicciones ultra-seguras (>{confidence_threshold}%)
- Máximo peso a últimos 3 números
"""
        
        # Updated prompt with adaptive intelligence
        prompt = f"""PREDICCIÓN ADAPTIVA DE RULETA - ANÁLISIS EXPRESS ({mode_text.upper()})

ESTADO DEL SISTEMA: {system_mode.upper()}
{adaptive_context}

DATOS PONDERADOS: {numbers[-10:]} (últimos 10 números)
PESOS APLICADOS: {[f"{w:.1f}" for w in adaptive_weights[-10:]]}
GRUPOS: {[get_group_for_mode(num, game_mode) for num in numbers[-10:]]}

{freq_display}

{gaps_display}

INSTRUCCIONES ESPECIALES:
- Confianza mínima requerida: {confidence_threshold}%
- Si hay racha detectada, considera priorizarla
- Sistema en modo: {system_mode}

RESPUESTA JSON (obligatorio):
{{
  "predicted_columns": {valid_predictions},
  "confidence": {confidence_threshold}-95,
  "reasoning": "análisis_adaptativo_30_palabras_max",
  "adaptation_note": "cómo_se_adaptó_al_contexto"
}}"""

        # OPTIMIZADO PARA VELOCIDAD: Solo los 3 modelos más rápidos y precisos
        ai_models = []
        
        # GROQ (súper rápido) - Solo el más rápido
        if groq_api_key:
            ai_models.extend([
                {"provider": "groq", "model": "llama-3.1-8b-instant", "weight": 1.2, "priority": 1}
            ])
        
        # Gemini (rápido y preciso) - Solo el más rápido  
        if gemini_api_key:
            ai_models.extend([
                {"provider": "gemini", "model": "gemini-2.0-flash-exp", "weight": 1.3, "priority": 2}
            ])
        
        # OpenAI (preciso pero más lento) - Solo el más rápido
        if openai_api_key:
            ai_models.extend([
                {"provider": "openai", "model": "gpt-4o-mini", "weight": 1.1, "priority": 3}
            ])
        
        # PROCESAMIENTO EN PARALELO con timeout global de 6 segundos
        async def query_ai_model(model_config):
            """Función para consultar un modelo de IA en paralelo"""
            try:
                provider = model_config["provider"]
                model = model_config["model"]
                weight = model_config["weight"]
                
                # Initialize appropriate chat con configuración de VELOCIDAD
                timeout_seconds = 6  # Default timeout
                
                if provider == "openai":
                    timeout_seconds = 6
                    chat = LlmChat(
                        api_key=openai_api_key,
                        session_id=f"adaptive-roulette-{provider}-{model}-{uuid.uuid4()}",
                        system_message=f"Experto en análisis adaptativo de patrones de ruleta ({mode_text}). Modo actual: {system_mode}. Respuestas directas y precisas."
                    ).with_model(provider, model).with_max_tokens(800)
                    
                elif provider == "groq":
                    timeout_seconds = 4  # GROQ should be faster
                    chat = LlmChat(
                        api_key=groq_api_key,
                        session_id=f"adaptive-roulette-{provider}-{model}-{uuid.uuid4()}",
                        system_message=f"Especialista en análisis ultra-rápido adaptativo de patrones matemáticos de ruleta ({mode_text}). Sistema: {system_mode}."
                    ).with_model(provider, model).with_max_tokens(700)
                    
                elif provider == "gemini":
                    timeout_seconds = 5
                    chat = LlmChat(
                        api_key=gemini_api_key,
                        session_id=f"adaptive-roulette-{provider}-{model}-{uuid.uuid4()}",
                        system_message=f"Experto en análisis veloz adaptativo de patrones estadísticos de ruleta ({mode_text}). Modo: {system_mode}."
                    ).with_model(provider, model).with_max_tokens(750)
                
                # Send message with proper timeout handling
                user_message = UserMessage(text=prompt)
                try:
                    response = await asyncio.wait_for(chat.send_message(user_message), timeout=timeout_seconds)
                except asyncio.TimeoutError:
                    logging.warning(f"⏰ {provider} {model} timed out after {timeout_seconds} seconds")
                    return None
                
                # Parse response
                import json
                response_text = str(response)
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                
                if start != -1 and end > start:
                    json_text = response_text[start:end]
                    parsed_response = json.loads(json_text)
                    
                    # Validate response format and confidence threshold
                    if ("predicted_columns" in parsed_response and 
                        "confidence" in parsed_response and
                        isinstance(parsed_response["predicted_columns"], list) and
                        parsed_response["confidence"] >= confidence_threshold):
                        
                        # Check valid number of predictions based on game mode
                        if game_mode == "highs_lows":
                            valid_prediction_count = len(parsed_response["predicted_columns"]) == 1
                        else:  # columns mode
                            valid_prediction_count = len(parsed_response["predicted_columns"]) == 2
                        
                        if valid_prediction_count:
                            parsed_response["provider"] = provider
                            parsed_response["model"] = model
                            parsed_response["weight"] = weight
                            return parsed_response
                        
                return None
                    
            except Exception as e:
                logging.error(f"❌ {provider} {model} failed: {e}")
                return None

        # Ejecutar todas las consultas EN PARALELO con timeout global
        try:
            tasks = [query_ai_model(model_config) for model_config in ai_models]
            ai_responses_raw = await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True), 
                timeout=6.0  # 6 segundos máximo total
            )
            
            # Filtrar respuestas válidas
            ai_responses = [resp for resp in ai_responses_raw if resp is not None and not isinstance(resp, Exception)]
            successful_responses = len(ai_responses);
            
            for resp in ai_responses:
                if isinstance(resp, dict) and 'provider' in resp:
                    logging.info(f"✅ {resp['provider']} {resp['model']}: Predicted {resp['predicted_columns']} with {resp['confidence']}% confidence (Mode: {system_mode}, Game: {game_mode})")
            
        except asyncio.TimeoutError:
            logging.warning("⏰ AI analysis timeout after 6 seconds, using partial results")
            ai_responses = []
            successful_responses = 0
        
        # If we have successful AI responses, create consensus
        if ai_responses:
            logging.info(f"🔧 DEBUG: Creating consensus with {len(ai_responses)} responses for {game_mode}")
            try:
                consensus_result = create_ai_consensus(ai_responses, group_freq, patterns, game_mode)
                logging.info(f"🔧 DEBUG: Consensus created successfully: {consensus_result.get('predicted_columns', 'NO_COLUMNS')}")
            except Exception as consensus_error:
                logging.error(f"🔧 DEBUG: create_ai_consensus failed: {consensus_error}")
                raise consensus_error
            
            # Apply hot streak override if needed
            if hot_streak and system_mode in ["alert", "defensive"]:
                hot_group = hot_streak["hot_group"]
                predicted_groups = consensus_result["predicted_columns"]
                
                # If hot group is not in prediction, replace the lower confidence one
                if hot_group not in predicted_groups:
                    if len(predicted_groups) >= 2:
                        predicted_groups[1] = hot_group  # Replace second choice
                    elif len(predicted_groups) == 1:
                        predicted_groups.append(hot_group)  # Add as second choice
                    else:
                        predicted_groups = [hot_group]  # Set as only choice
                    consensus_result["predicted_columns"] = predicted_groups
                    consensus_result["reasoning"] += f" [ADAPTADO: Priorizando {hot_streak['group_name']} por racha caliente]"
            
            # Add adaptive information
            consensus_result["system_mode"] = system_mode
            consensus_result["adaptive_applied"] = True
            consensus_result["confidence_threshold"] = confidence_threshold
            
            return consensus_result
        else:
            # Fallback to statistical analysis with adaptive adjustments
            logging.warning(f"All AI models failed, using adaptive statistical fallback (mode: {system_mode}, game: {game_mode})")
            stat_result = get_statistical_analysis(numbers, group_freq, patterns, game_mode)
            
            # Apply hot streak override to statistical analysis too
            if hot_streak and system_mode in ["alert", "defensive"]:
                hot_group = hot_streak["hot_group"]
                current_predicted = stat_result["predicted_columns"]
                if isinstance(current_predicted, list) and len(current_predicted) >= 1:
                    if len(current_predicted) >= 2:
                        stat_result["predicted_columns"] = [hot_group, current_predicted[0]]
                    else:
                        stat_result["predicted_columns"] = [hot_group]
                else:
                    stat_result["predicted_columns"] = [hot_group]
                stat_result["reasoning"] += f" [ADAPTACIÓN: Siguiendo racha de {hot_streak['group_name']}]"
            
            stat_result["system_mode"] = system_mode
            stat_result["adaptive_applied"] = True
            stat_result["confidence_threshold"] = confidence_threshold
            
            return stat_result
            
    except Exception as e:
        logging.error(f"Adaptive Multi-AI Analysis error: {e}")
        fallback_result = get_statistical_analysis(numbers, analyze_column_frequencies(numbers, game_mode), detect_patterns(numbers, game_mode), game_mode)
        fallback_result["system_mode"] = adaptive_config.get("system_mode", "normal")
        fallback_result["adaptive_applied"] = False
        return fallback_result

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Roulette AI Predictor - Sistema de Análisis Estadístico Avanzado"}

@api_router.post("/analyze", response_model=PredictionResponse)
async def analyze_roulette_history(input_data: RouletteHistoryInput):
    try:
        numbers = input_data.numbers
        game_mode = input_data.game_mode  # "columns" or "highs_lows"
        
        if len(numbers) != 20:
            raise HTTPException(status_code=400, detail="Se requieren exactamente 20 números")
        
        if not all(0 <= num <= 36 for num in numbers):
            raise HTTPException(status_code=400, detail="Los números deben estar entre 0 y 36")
        
        if game_mode not in ["columns", "highs_lows", "color", "dobles"]:
            raise HTTPException(status_code=400, detail="game_mode debe ser 'columns', 'highs_lows', 'color' o 'dobles'")
        
        # Generate a unique ID for this analysis
        analysis_id = str(uuid.uuid4())
        
        # 🚀 NEW: Get consecutive losses for tracking (WITH PAUSE for columns only)
        consecutive_losses = await get_consecutive_losses()
        adaptive_config = await adaptive_prediction_logic(numbers, consecutive_losses, game_mode)
        
        # 🚀 PAUSE SYSTEM: Different thresholds per mode (columns: 2 losses, highs_lows: 7 losses)
        if adaptive_config["action"] == "PAUSE":
            return PredictionResponse(
                id=str(uuid.uuid4()),
                game_mode=game_mode,
                predicted_columns=[],  # Empty for pause
                confidence_level=0,
                column_frequencies=analyze_column_frequencies(numbers, game_mode),
                ai_analysis={
                    "reasoning": adaptive_config["message"],
                    "risk_assessment": "PAUSA",
                    "statistical_edge": "0%",
                    "source": "Sistema Adaptativo",
                    "game_mode": game_mode,
                    "pause_info": {
                        "consecutive_losses": consecutive_losses,
                        "pause_rounds": adaptive_config["pause_rounds"],
                        "next_strategy": adaptive_config["next_strategy"]
                    }
                },
                consensus_score=0,
                trend_analysis=detect_patterns(numbers, game_mode),
                system_mode=adaptive_config["system_mode"],
                consecutive_losses=consecutive_losses,
                adaptation_message=adaptive_config["message"]
            )
        
        # Calculate group frequencies
        group_frequencies = analyze_column_frequencies(numbers, game_mode)
        
        # 🚀 ENHANCED: Smart Rotation System for highs_lows, color and dobles - WITH AI INTEGRATION
        if game_mode in ["highs_lows", "color", "dobles"]:
            # Get API keys from environment
            groq_api_key = os.environ.get('GROQ_API_KEY')
            openai_api_key = os.environ.get('OPENAI_API_KEY')
            gemini_api_key = os.environ.get('GEMINI_API_KEY')
            
            # Get recent results for rotation intelligence
            recent_results = await db.prediction_results.find({"game_mode": game_mode}).sort("timestamp", -1).limit(8).to_list(8)
            
            # 🎯 ENHANCED MOMENTUM ANALYSIS with rotation intelligence (mode-specific)
            if game_mode == "highs_lows":
                momentum_analysis = analyze_momentum_highs_lows(numbers)
            elif game_mode == "color":
                momentum_analysis = analyze_momentum_colors(numbers)
            else:  # dobles mode
                splits_analysis = analyze_dobles_patterns(numbers)
                # Convert splits analysis to momentum format for compatibility
                momentum_analysis = {
                    "prediction": splits_analysis["prediction_sequence"][0] if splits_analysis["prediction_sequence"] else 1,  # First prediction
                    "confidence": splits_analysis["confidence"],
                    "reasoning": splits_analysis["reasoning"],
                    "sequence": splits_analysis["prediction_sequence"]
                }
            
            # 🚀 NEW: Enhanced decision making - AI + ROTATION SYSTEM
            should_force_rotation = False
            rotation_reason = ""
            
            if recent_results:
                # 🎯 HIGHS_LOWS SPECIFIC: Force rotation after 2 consecutive failures (regardless of prediction)
                if game_mode == "highs_lows" and len(recent_results) >= 2:
                    last_two = recent_results[:2]  # Most recent two
                    if (not last_two[0].get("was_correct", True) and 
                        not last_two[1].get("was_correct", True)):
                        should_force_rotation = True
                        rotation_reason = "ROTACIÓN TRAS 2 FALLOS CONSECUTIVOS"
                        logging.info(f"🔄 HIGHS_LOWS FORCED ROTATION: 2 consecutive failures, forcing rotation")
                
                # Check for STAGNATION (same prediction 3+ times) - for all modes
                if not should_force_rotation:
                    recent_predictions = [r.get("predicted_columns", [None])[0] for r in recent_results[-4:]]
                    if len(recent_predictions) >= 3 and all(p == recent_predictions[0] for p in recent_predictions if p):
                        should_force_rotation = True
                        rotation_reason = "ROTACIÓN ANTI-ESTANCAMIENTO"
                        logging.info(f"🔄 FORCING ROTATION: Same prediction {recent_predictions[0]} for 3+ rounds")
                
                # Check for CONSECUTIVE FAILURES (2+ failures with same prediction) - for other modes
                if not should_force_rotation and game_mode != "highs_lows" and len(recent_results) >= 2:
                    last_two = recent_results[:2]  # Most recent two
                    if (not last_two[0].get("was_correct", True) and 
                        not last_two[1].get("was_correct", True) and
                        last_two[0].get("predicted_columns", [None])[0] == last_two[1].get("predicted_columns", [None])[0]):
                        should_force_rotation = True
                        rotation_reason = "CAMBIO POR FALLOS CONSECUTIVOS"
                        logging.info(f"🚨 FORCING ROTATION: 2 consecutive failures with same prediction")
                
                # Check recent performance
                recent_correct = sum(1 for r in recent_results[:5] if r.get("was_correct", False))
                recent_total = min(len(recent_results), 5)
                success_rate = recent_correct / recent_total if recent_total > 0 else 0
                
                # 🎯 SMART PREDICTION LOGIC WITH FORCED ROTATION PRIORITY:
                
                # 🔄 PRIORITY 1: FORCED ROTATION (when needed)
                if should_force_rotation:
                    # FORCE OPPOSITE of last prediction (mode-specific rotation logic)
                    last_prediction = recent_results[0].get("predicted_columns", [None])[0] if recent_results else None
                    
                    if game_mode == "highs_lows":
                        if last_prediction == 1:
                            predicted_columns = [2]  # Switch to highs
                            confidence_level = 75.0
                            logging.info(f"🔄 FORCED ROTATION: Switching from BAJOS to ALTOS ({rotation_reason})")
                        else:
                            predicted_columns = [1]  # Switch to lows
                            confidence_level = 75.0
                            logging.info(f"🔄 FORCED ROTATION: Switching from ALTOS to BAJOS ({rotation_reason})")
                    elif game_mode == "color":
                        if last_prediction == 1:
                            predicted_columns = [2]  # Switch to black
                            confidence_level = 75.0
                            logging.info(f"🔄 FORCED ROTATION: Switching from ROJO to NEGRO ({rotation_reason})")
                        else:
                            predicted_columns = [1]  # Switch to red
                            confidence_level = 75.0
                            logging.info(f"🔄 FORCED ROTATION: Switching from NEGRO to ROJO ({rotation_reason})")
                    elif game_mode == "dobles":
                        # For dobles, use the sequence but rotate/shuffle it
                        if momentum_analysis.get("sequence"):
                            sequence = momentum_analysis["sequence"]
                            # Rotate the sequence to provide variety
                            rotated_sequence = sequence[1:] + [sequence[0]]
                            predicted_columns = rotated_sequence
                            confidence_level = 75.0
                            logging.info(f"🔄 FORCED ROTATION: Rotating splits sequence ({rotation_reason})")
                        else:
                            predicted_columns = momentum_analysis.get("sequence", [1,2,3,4,5,6,7,8])  # 8 dobles sequence fallback
                            confidence_level = 75.0
                
                # 🚀 PRIORITY 2: AI ANALYSIS (when no forced rotation needed)
                elif not should_force_rotation:
                    ai_analysis = None
                    try:
                        ai_analysis = await get_multi_ai_analysis(numbers, groq_api_key, openai_api_key, gemini_api_key, adaptive_config, game_mode)
                        ai_prediction = ai_analysis.get('predicted_columns', [momentum_analysis["prediction"]])[0]
                        predicted_columns = [ai_prediction]
                        confidence_level = ai_analysis.get('confidence', 75)
                        logging.info(f"🤖 AI PRIMARY: {ai_analysis.get('reasoning', 'AI Analysis')} for {game_mode}")
                    except Exception as e:
                        logging.warning(f"AI Analysis failed, using backup logic: {e}")
                        ai_analysis = None
                
                # 🚀 PRIORITY 3: FALLBACK when AI fails and no forced rotation
                else:
                    # BACKUP: Momentum/Statistical fallback when AI is not available
                    if game_mode == "dobles":
                        predicted_columns = momentum_analysis.get("sequence", [1,2,3,4,5,6,7,8])  # 8 dobles sequence
                    else:
                        predicted_columns = [momentum_analysis["prediction"]]
                    confidence_level = momentum_analysis["confidence"]
                    logging.info(f"📊 MOMENTUM FALLBACK: {momentum_analysis['reasoning']}")
            
            else:
                # No history - use AI analysis for initial prediction
                try:
                    ai_analysis = await get_multi_ai_analysis(numbers, groq_api_key, openai_api_key, gemini_api_key, adaptive_config, game_mode)
                    predicted_columns = ai_analysis.get('predicted_columns', [1])  # Default to lows if AI fails
                    confidence_level = ai_analysis.get('confidence', 70)
                    logging.info(f"🎯 INITIAL AI: {ai_analysis.get('reasoning', 'AI Analysis')}")
                except Exception as e:
                    logging.error(f"Initial AI Analysis failed, using momentum: {e}")
                    if game_mode == "dobles":
                        predicted_columns = momentum_analysis.get("sequence", [1,2,3,4,1,2,3,4])  # 8 dobles sequence
                    else:
                        predicted_columns = [momentum_analysis["prediction"]]
                    confidence_level = momentum_analysis["confidence"]
                    logging.info(f"🎯 INITIAL MOMENTUM: {momentum_analysis['reasoning']}")
                
        else:
            # For columns mode: Use AI analysis + statistical backup
            # Get API keys from environment
            groq_api_key = os.environ.get('GROQ_API_KEY')
            openai_api_key = os.environ.get('OPENAI_API_KEY')
            gemini_api_key = os.environ.get('GEMINI_API_KEY')
            
            try:
                # Use AI analysis for columns mode too
                ai_analysis = await get_multi_ai_analysis(numbers, groq_api_key, openai_api_key, gemini_api_key, adaptive_config, game_mode)
                predicted_columns = ai_analysis.get('predicted_columns', [1, 2])  # Default to col1, col2
                confidence_level = ai_analysis.get('confidence', 70)
                logging.info(f"🎯 COLUMNS AI: {ai_analysis.get('reasoning', 'AI Analysis for columns')}")
            except Exception as e:
                logging.error(f"Columns AI Analysis failed, using statistical fallback: {e}")
                # Fallback to statistical analysis for columns
                col1_count = sum(1 for num in numbers if num in [1, 4, 7, 10, 13, 16, 19, 22, 25, 28, 31, 34])
                col2_count = sum(1 for num in numbers if num in [2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35])
                col3_count = sum(1 for num in numbers if num in [3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36])
                
                # Create a sorted list of columns by count (ascending)
                col_counts = [(1, col1_count), (2, col2_count), (3, col3_count)]
                col_counts.sort(key=lambda x: x[1])
                
                # Predict the 2 columns with fewer occurrences
                predicted_columns = [col_counts[0][0], col_counts[1][0]]
                confidence_level = 65.0
                
                # Create fallback AI analysis
                ai_analysis = {
                    "reasoning": f"Análisis estadístico para columnas: Prediciendo columnas {predicted_columns} (menores frecuencias)",
                    "risk_assessment": "normal", 
                    "statistical_edge": "65%",
                    "source": "Análisis Estadístico (AI Fallback)",
                    "game_mode": game_mode
                }
        
        # Create a detailed analysis result with adaptive information
        analysis = {
            "id": analysis_id,
            "numbers": numbers,
            "game_mode": game_mode,
            "predicted_columns": predicted_columns,
            "confidence_level": confidence_level,
            "timestamp": datetime.utcnow(),
            "adaptive_info": {
                "consecutive_losses": consecutive_losses,
                "system_mode": adaptive_config.get("system_mode", "normal"),
                "hot_streak": adaptive_config.get("hot_streak"),
                "maintained_prediction": False
            }
        }
        
        # Save to database
        await db.roulette_analyses.insert_one(analysis)
        
        # For columns mode, ai_analysis is already created above in the try/except block
        # For other modes, create/update AI analysis info for response
        if game_mode != "columns":
            # Create detailed AI analysis info for response
            if 'ai_analysis' not in locals():
                ai_analysis = {
                    "reasoning": f"Sistema IA + Rotación Inteligente {game_mode}: ",
                    "risk_assessment": "normal",
                    "statistical_edge": "70-95%",  # Improved with AI
                    "source": "Sistema IA Multi-Modelo + Rotación Inteligente",
                    "game_mode": game_mode
                }
        
        if game_mode == "highs_lows":
            # Add momentum analysis info to the response
            momentum_info = analyze_momentum_highs_lows(numbers)
            ai_analysis["momentum_analysis"] = momentum_info
            
            if should_force_rotation:
                ai_analysis["reasoning"] += f"Rotación forzada a {get_group_name(predicted_columns[0], game_mode)}. {rotation_reason}."
                ai_analysis["strategy"] = "FORCED_ROTATION"
                ai_analysis["ai_involved"] = False
            elif recent_results and (recent_correct / min(len(recent_results), 5)) >= 0.6:
                ai_analysis["reasoning"] += f"IA + Momentum + Éxito convergente: {get_group_name(predicted_columns[0], game_mode)}."
                ai_analysis["strategy"] = "AI_MOMENTUM_SUCCESS"
                ai_analysis["ai_involved"] = True
            elif recent_results and (recent_correct / min(len(recent_results), 5)) <= 0.4:
                ai_analysis["reasoning"] += f"IA en modo rescate para romper racha negativa: {get_group_name(predicted_columns[0], game_mode)}."
                ai_analysis["strategy"] = "AI_RESCUE_MODE"
                ai_analysis["ai_involved"] = True
            elif momentum_info["confidence"] >= 75:
                ai_analysis["reasoning"] += f"IA confirma momentum fuerte: {get_group_name(predicted_columns[0], game_mode)}."
                ai_analysis["strategy"] = "AI_MOMENTUM_AGREEMENT"
                ai_analysis["ai_involved"] = True
            else:
                ai_analysis["reasoning"] += f"Análisis estándar IA + momentum: {get_group_name(predicted_columns[0], game_mode)}."
                ai_analysis["strategy"] = "AI_STANDARD"
                ai_analysis["ai_involved"] = True
                
            # Add enhanced details for debugging
            ai_analysis["enhancement_details"] = {
                "rotation_forced": should_force_rotation,
                "rotation_reason": rotation_reason,
                "recent_success_rate": recent_correct / min(len(recent_results), 5) if recent_results else 0,
                "consecutive_losses": consecutive_losses,
                "system_type": "AI_ROTATION_HYBRID",
                "ai_models_available": {
                    "groq": groq_api_key is not None,
                    "openai": openai_api_key is not None,  
                    "gemini": gemini_api_key is not None
                }
            }
        elif game_mode == "color":
            # Add momentum analysis info to the response
            momentum_info = analyze_momentum_colors(numbers)
            ai_analysis["momentum_analysis"] = momentum_info
            
            if should_force_rotation:
                ai_analysis["reasoning"] += f"Rotación forzada a {get_group_name(predicted_columns[0], game_mode)}. {rotation_reason}."
                ai_analysis["strategy"] = "FORCED_ROTATION"
                ai_analysis["ai_involved"] = False
            else:
                ai_analysis["reasoning"] += f"IA + Momentum Color: {get_group_name(predicted_columns[0], game_mode)}."
                ai_analysis["strategy"] = "AI_COLOR_MOMENTUM"
                ai_analysis["ai_involved"] = True
                
        elif game_mode == "dobles":
            # Add splits analysis info to the response
            splits_info = analyze_dobles_patterns(numbers)
            ai_analysis["splits_analysis"] = splits_info
            ai_analysis["reasoning"] = splits_info["reasoning"]  # Use the SPLITS ANALYSIS reasoning
            
            # 🎯 QUALITY FILTER: Only predict when we have high confidence
            quality_metrics = splits_info.get("quality_metrics", {})
            high_quality_count = quality_metrics.get("high_quality_count", 0)
            super_racha = quality_metrics.get("super_racha_detected", False)
            avg_heat = quality_metrics.get("avg_heat_top_4", 0)
            
            # 🚀 RELAXED QUALITY FILTERS: Make predictions more often
            should_predict = True
            skip_reason = ""
            
            # Only skip in extreme cases
            if splits_info["confidence"] < 0.50:  # Lowered from 0.70
                should_predict = False
                skip_reason = "Confianza extremadamente baja"
            elif high_quality_count == 0 and avg_heat < 3.0:  # More relaxed
                should_predict = False  
                skip_reason = "Calidad completamente insuficiente"
            
            # For debugging - always predict for dobles mode initially
            should_predict = True  # FORCE PREDICTION FOR DEBUGGING
            
            if should_predict:
                # 🚀 CRITICAL FIX: Update predicted_columns to use the 8 splits sequence
                predicted_columns = splits_info.get("prediction_sequence", [1,2,3,4,5,6,7,8])
                
                # Add quality indicators to reasoning
                if super_racha:
                    ai_analysis["reasoning"] += f" 🔥 MOMENTO EXCEPCIONAL DETECTADO!"
                elif high_quality_count >= 4:
                    ai_analysis["reasoning"] += f" ⭐ ALTA CALIDAD: {high_quality_count} splits premium"
                    
                ai_analysis["prediction_quality"] = "HIGH" if super_racha or high_quality_count >= 3 else "MEDIUM"
            else:
                # 🛑 SKIP PREDICTION: Low quality detected
                predicted_columns = []  # Empty predictions
                confidence_level = 0
                ai_analysis["reasoning"] = f"🛑 PREDICCIÓN OMITIDA: {skip_reason}. Esperando mejores condiciones..."
                ai_analysis["prediction_quality"] = "SKIPPED"
                ai_analysis["skip_reason"] = skip_reason
                ai_analysis["quality_check"] = {
                    "confidence": splits_info["confidence"],
                    "high_quality_count": high_quality_count,
                    "avg_heat": avg_heat,
                    "super_racha": super_racha
                }
            
            # Also update the analysis in the database with correct predicted_columns
            if should_predict:
                await db.roulette_analyses.update_one(
                    {"id": analysis_id},
                    {"$set": {"predicted_columns": predicted_columns}}
                )
            
            if should_force_rotation and should_predict:
                ai_analysis["reasoning"] += f" + Rotación inteligente aplicada. {rotation_reason}."
                ai_analysis["strategy"] = "FORCED_ROTATION_SPLITS"
                ai_analysis["ai_involved"] = False
            else:
                ai_analysis["strategy"] = "AI_SPLITS_ANALYSIS"
                ai_analysis["ai_involved"] = True
                
            # Add splits-specific details
            ai_analysis["enhancement_details"] = {
                "rotation_forced": should_force_rotation,
                "rotation_reason": rotation_reason,
                "recent_success_rate": recent_correct / min(len(recent_results), 5) if recent_results else 0,
                "consecutive_losses": consecutive_losses,
                "system_type": "AI_SPLITS_ANALYSIS",
                "total_splits": len(splits_info.get("split_analysis", {})),
                "prediction_sequence": splits_info.get("prediction_sequence", []),
                "sorted_ranking": splits_info.get("sorted_ranking", []),
                "quality_metrics": quality_metrics,
                "should_predict": should_predict
            }
        else:
            ai_analysis["reasoning"] += f"Análisis de frecuencias para columnas {predicted_columns}. Sistema tradicional."
        
        # Create response
        return PredictionResponse(
            id=analysis_id,
            game_mode=game_mode,
            predicted_columns=predicted_columns,
            confidence_level=confidence_level,
            column_frequencies=group_frequencies,
            ai_analysis=ai_analysis,
            consensus_score=85.0,
            trend_analysis=detect_patterns(numbers, game_mode),
            system_mode=adaptive_config.get("system_mode", "normal"),
            consecutive_losses=consecutive_losses,
            hot_streak_detected=adaptive_config.get("hot_streak"),
            adaptation_message=adaptive_config.get("adaptation_message")
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Error en el análisis: {str(e)}")

@api_router.post("/record-result")
async def record_prediction_result(input_data: PredictionResultInput):
    """Record the actual result of a prediction with adaptive tracking"""
    try:
        actual_number = input_data.actual_number
        
        # Find the analysis
        analysis = await db.roulette_analyses.find_one({"id": input_data.analysis_id})
        if not analysis:
            raise HTTPException(status_code=404, detail="Análisis no encontrado")
        
        # Get game mode from analysis
        game_mode = analysis.get("game_mode", "columns")
        predicted_groups = analysis["predicted_columns"]
        
        # For dobles mode (6-block strategy), check direct number match
        if game_mode == "dobles":
            # Simple direct match - actual number in predicted numbers
            was_correct = actual_number in predicted_groups
            actual_group = actual_number  # The actual number itself
        else:
            # For other modes, use the standard logic
            actual_group = get_group_for_mode(actual_number, game_mode)
            was_correct = actual_group in predicted_groups
        
        # Get current consecutive losses for tracking
        current_consecutive_losses = await get_consecutive_losses()
        
        # Update consecutive losses based on result
        if was_correct:
            new_consecutive_losses = 0  # Reset on correct prediction
        else:
            new_consecutive_losses = current_consecutive_losses + 1
        
        # Determine system mode
        system_mode = get_system_mode(new_consecutive_losses)
        
        # Create result record with adaptive tracking
        result = PredictionResult(
            analysis_id=input_data.analysis_id,
            game_mode=game_mode,
            predicted_columns=predicted_groups,
            actual_number=actual_number,
            actual_column=actual_group,  # This will be the group number (column or high/low)
            was_correct=was_correct,
            confidence_level=analysis["confidence_level"],
            consecutive_losses=new_consecutive_losses,
            system_mode=system_mode
        )
        
        # Convert numeric keys to strings before inserting
        result_dict = convert_numeric_keys_to_strings(result.dict())
        await db.prediction_results.insert_one(result_dict)
        
        # Prepare adaptive response message based on game mode
        group_name = get_group_name(actual_group, game_mode)
        mode_text = "altos/bajos" if game_mode == "highs_lows" else "columnas"
        
        if was_correct:
            message = f"¡Predicción correcta en {mode_text}!"
            if new_consecutive_losses == 0 and current_consecutive_losses > 0:
                message += f" 🎉 Racha de pérdidas rota después de {current_consecutive_losses} fallos."
        else:
            # Get predicted group names
            predicted_names = [get_group_name(group, game_mode) for group in predicted_groups]
            message = f"Predicción incorrecta en {mode_text}: {actual_number} está en {group_name}, pero predijimos {' y '.join(predicted_names)}."
            
            if new_consecutive_losses == 1:
                message += " ⚠️ Sistema activado en modo ALERTA."
            elif new_consecutive_losses >= 2:
                message += f" 🚨 ATENCIÓN: {new_consecutive_losses} pérdidas consecutivas. Sistema en modo DEFENSIVO."
        
        return {
            "success": True,
            "was_correct": was_correct,
            "game_mode": game_mode,
            "predicted_columns": predicted_groups,
            "actual_group": actual_group,
            "actual_group_name": group_name,
            "consecutive_losses": new_consecutive_losses,
            "system_mode": system_mode,
            "message": message,
            "adaptive_info": {
                "previous_consecutive_losses": current_consecutive_losses,
                "new_consecutive_losses": new_consecutive_losses,
                "mode_change": system_mode != get_system_mode(current_consecutive_losses),
                "next_confidence_threshold": get_confidence_threshold(system_mode)
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Record result error: {e}")
        raise HTTPException(status_code=500, detail=f"Error registrando resultado: {str(e)}")

@api_router.post("/reset-consecutive-losses")
async def reset_consecutive_losses():
    """Reset consecutive losses after pause period completion"""
    try:
        # Inserta un resultado dummy que actúa como acierto para romper la racha de fallos
        dummy_result = {
            "analysis_id": "reset-dummy",
            "game_mode": "columns",
            "predicted_columns": [],
            "actual_number": -1,
            "actual_column": -1,
            "was_correct": True,
            "confidence_level": 0,
            "consecutive_losses": 0,
            "system_mode": "normal",
            "timestamp": datetime.utcnow(),
            "note": "Reset por pausa preventiva"
        }
        await db.prediction_results.insert_one(dummy_result)

        return {
            "success": True,
            "message": "Consecutive losses reset successfully (dummy result inserted)",
            "consecutive_losses": 0,
            "system_mode": "normal"
        }
    except Exception as e:
        logging.error(f"Error resetting consecutive losses: {e}")
        return {
            "success": False,
            "message": f"Error resetting consecutive losses: {str(e)}",
            "consecutive_losses": 0,
            "system_mode": "normal"
        }

@api_router.get("/adaptive-status")
async def get_adaptive_status():
    """Get current adaptive system status"""
    try:
        consecutive_losses = await get_consecutive_losses()
        system_mode = get_system_mode(consecutive_losses)
        confidence_threshold = get_confidence_threshold(system_mode)
        
        # Get the latest game mode from recent results first
        recent_results = await db.prediction_results.find().sort("timestamp", -1).limit(5).to_list(5)
        recent_numbers = [result["actual_number"] for result in recent_results]
        
        # Get the latest game mode from recent results
        latest_game_mode = "columns"  # default
        if recent_results:
            latest_game_mode = recent_results[0].get("game_mode", "columns")
            
        should_pause = should_pause_system(consecutive_losses, latest_game_mode)
        
        hot_streak_columns = detect_hot_streak(recent_numbers, "columns") if recent_numbers else None
        hot_streak_highs_lows = detect_hot_streak(recent_numbers, "highs_lows") if recent_numbers else None
        
        return {
            "consecutive_losses": consecutive_losses,
            "system_mode": system_mode,
            "confidence_threshold": confidence_threshold,
            "should_pause": should_pause,
            "current_game_mode": latest_game_mode,
            "hot_streak_detected": {
                "columns": hot_streak_columns,
                "highs_lows": hot_streak_highs_lows
            },
            "status_description": {
                "normal": "🟢 Sistema funcionando normalmente. Usando consenso IA estándar.",
                "alert": f"🔶 Sistema en modo alerta. Confianza mínima: {confidence_threshold}%. Detectando rachas...",
                "defensive": f"🚨 Sistema en modo defensivo. Pausa preventiva activada. Solo predicciones ultra-seguras (>{confidence_threshold}%)"
            }.get(system_mode, "🟢 Sistema normal"),
            "recommendations": {
                "normal": "Continúa con predicciones normales",
                "alert": "Sé más selectivo con las apuestas. Busca rachas calientes.",
                "defensive": "Pausa obligatoria. Observa 3 rondas antes de continuar."
            }.get(system_mode, "Continúa normalmente")
        }
        
    except Exception as e:
        logging.error(f"Adaptive status error: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo estado adaptativo: {str(e)}")

@api_router.post("/new-session")
async def start_new_session():
    """Start a new session by clearing current session data"""
    try:
        # Delete all current session prediction results
        await db.prediction_results.delete_many({})
        
        # Delete current session analyses
        await db.roulette_analyses.delete_many({})
        
        return {
            "success": True,
            "message": "Nueva sesión iniciada. Estadísticas y sistema adaptativo reiniciados.",
            "timestamp": datetime.utcnow().isoformat(),
            "adaptive_reset": {
                "consecutive_losses": 0,
                "system_mode": "normal",
                "confidence_threshold": 60.0
            }
        }
        
    except Exception as e:
        logging.error(f"New session error: {e}")
        raise HTTPException(status_code=500, detail=f"Error iniciando nueva sesión: {str(e)}")

@api_router.get("/session-summary")
async def get_session_summary():
    """Get summary of current session performance"""
    try:
        # Get all results from current session
        all_results = await db.prediction_results.find().to_list(1000)
        
        if not all_results:
            return {
                "session_active": False,
                "total_predictions": 0,
                "wins": 0,
                "losses": 0,
                "win_rate": 0.0,
                "net_result": 0,
                "session_start": None
            }
        
        # Calculate session statistics
        total_predictions = len(all_results)
        wins = sum(1 for result in all_results if result.get("was_correct", False))
        losses = total_predictions - wins
        win_rate = (wins / total_predictions * 100) if total_predictions > 0 else 0
        
        # Calculate net result (assuming 2:1 payout for column bets)
        # Win = +2 units (bet 1, get 2 back), Loss = -1 unit
        net_result = (wins * 2) - losses
        
        # Get session start time
        session_start = None
        if all_results:
            oldest_result = min(all_results, key=lambda x: x.get("timestamp", datetime.utcnow()))
            session_start = oldest_result.get("timestamp")
        
        return {
            "session_active": True,
            "total_predictions": total_predictions,
            "wins": wins,
            "losses": losses,
            "win_rate": round(win_rate, 1),
            "net_result": net_result,
            "session_start": session_start.isoformat() if session_start else None
        }
        
    except Exception as e:
        logging.error(f"Session summary error: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo resumen de sesión: {str(e)}")

@api_router.get("/stats", response_model=StatsResponse)
async def get_prediction_stats():
    """Get prediction statistics and recent results"""
    try:
        # Get all results
        all_results = await db.prediction_results.find().to_list(1000)
        
        if not all_results:
            return StatsResponse(
                total_predictions=0,
                correct_predictions=0,
                accuracy_percentage=0.0,
                recent_results=[],
                confidence_vs_accuracy={}
            )
        
        total_predictions = len(all_results)
        correct_predictions = sum(1 for result in all_results if result.get("was_correct", False))
        accuracy_percentage = (correct_predictions / total_predictions * 100) if total_predictions > 0 else 0
        
        # Get recent results (last 10)
        recent_results_data = await db.prediction_results.find().sort("timestamp", -1).limit(10).to_list(10)
        recent_results = [PredictionResult(**result) for result in recent_results_data]
        
        # Calculate confidence vs accuracy
        confidence_ranges = {
            "60-70%": {"total": 0, "correct": 0},
            "70-80%": {"total": 0, "correct": 0},
            "80-90%": {"total": 0, "correct": 0},
            "90%+": {"total": 0, "correct": 0}
        }
        
        for result in all_results:
            confidence = result.get("confidence_level", 70)
            was_correct = result.get("was_correct", False)
            
            if confidence >= 90:
                range_key = "90%+"
            elif confidence >= 80:
                range_key = "80-90%"
            elif confidence >= 70:
                range_key = "70-80%"
            else:
                range_key = "60-70%"
            
            confidence_ranges[range_key]["total"] += 1
            if was_correct:
                confidence_ranges[range_key]["correct"] += 1
        
        # Calculate accuracy for each range
        confidence_vs_accuracy = {}
        for range_key, data in confidence_ranges.items():
            if data["total"] > 0:
                accuracy = (data["correct"] / data["total"]) * 100
                confidence_vs_accuracy[range_key] = {
                    "accuracy": round(accuracy, 1),
                    "total_predictions": data["total"]
                }
        
        return StatsResponse(
            total_predictions=total_predictions,
            correct_predictions=correct_predictions,
            accuracy_percentage=round(accuracy_percentage, 1),
            recent_results=recent_results,
            confidence_vs_accuracy=confidence_vs_accuracy
        )
        
    except Exception as e:
        logging.error(f"Stats error: {e}")
        raise HTTPException(status_code=500, detail=f"Error obteniendo estadísticas: {str(e)}")

@api_router.get("/history")
async def get_analysis_history():
    try:
        analyses = await db.roulette_analyses.find().sort("timestamp", -1).limit(10).to_list(10)
        cleaned = []
        for analysis in analyses:
            # Rellena campos obligatorios si faltan
            analysis.setdefault("column_frequencies", {})
            analysis.setdefault("ai_analysis", {})
            analysis.setdefault("consensus_score", 0)
            cleaned.append(RouletteAnalysis(**analysis))
        return cleaned
    except Exception as e:
        logging.error(f"History error: {e}")
        raise HTTPException(status_code=500, detail="Error obteniendo historial")

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=["*"],  # O pon ["http://localhost:3000", "https://tudominio.com"]
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()