import requests
import json
import os
import random
import time
import statistics
from datetime import datetime

# Get the backend URL from the frontend .env file or use the provided URL
def get_backend_url():
    # Use the provided URL from the review request
    return "https://99a5a3d7-4cfe-4ae9-b981-3fb8332ea129.preview.emergentagent.com"

# Base URL for API requests
BASE_URL = get_backend_url()
if not BASE_URL:
    raise ValueError("Could not find backend URL")

API_URL = f"{BASE_URL}/api"

def analyze_api_costs():
    """
    Analyze the cost per prediction for the system.
    This includes:
    1. Cost per individual prediction
    2. Different scenarios (full AI, fallback, mixed)
    3. Total predictions and their costs
    4. Suggested pricing models
    """
    print("\n🔍 ANÁLISIS DE COSTO POR PREDICCIÓN - Para modelo de negocio")
    print("=" * 80)
    
    # 1. Collect data on API usage
    print("\n1. Recopilando datos de uso de API...")
    
    # Start with a fresh session
    requests.post(f"{API_URL}/new-session")
    
    # Make a series of predictions to gather data
    num_predictions = 20
    prediction_times = []
    prediction_data = []
    
    print(f"   - Realizando {num_predictions} predicciones para análisis...")
    
    for i in range(num_predictions):
        # Generate random numbers for prediction
        numbers = [random.randint(0, 36) for _ in range(20)]
        
        # Test different game modes
        game_modes = ["columns", "highs_lows", "color"]
        game_mode = game_modes[i % len(game_modes)]
        
        # Make prediction
        start_time = time.time()
        payload = {"numbers": numbers, "game_mode": game_mode}
        response = requests.post(f"{API_URL}/analyze", json=payload)
        end_time = time.time()
        
        if response.status_code == 200:
            data = response.json()
            prediction_time = end_time - start_time
            prediction_times.append(prediction_time)
            
            # Extract AI provider information
            ai_info = {}
            if "ai_analysis" in data:
                source = data["ai_analysis"].get("source", "")
                ai_info["source"] = source
                
                # Check if consensus details are present
                if "consensus_details" in data["ai_analysis"]:
                    consensus = data["ai_analysis"]["consensus_details"]
                    ai_info["ai_count"] = consensus.get("ai_count", 0)
                    ai_info["providers"] = []
                    
                    for response in consensus.get("individual_responses", []):
                        provider = response.get("provider", "unknown")
                        model = response.get("model", "unknown")
                        ai_info["providers"].append(f"{provider}/{model}")
                else:
                    ai_info["ai_count"] = 0
                    ai_info["providers"] = []
            
            prediction_data.append({
                "id": data.get("id", "unknown"),
                "game_mode": game_mode,
                "time": prediction_time,
                "ai_info": ai_info
            })
            
            print(f"   - Predicción {i+1} ({game_mode}): {prediction_time:.2f} segundos")
        else:
            print(f"   - Error en predicción {i+1}: {response.status_code}")
    
    # 2. Analyze the data
    print("\n2. Analizando datos de predicciones...")
    
    # Calculate average prediction time
    avg_time = statistics.mean(prediction_times)
    min_time = min(prediction_times)
    max_time = max(prediction_times)
    
    print(f"   - Tiempo promedio de predicción: {avg_time:.2f} segundos")
    print(f"   - Tiempo mínimo: {min_time:.2f} segundos")
    print(f"   - Tiempo máximo: {max_time:.2f} segundos")
    
    # Count AI usage
    ai_counts = {}
    total_ai_calls = 0
    
    for pred in prediction_data:
        ai_count = pred["ai_info"].get("ai_count", 0)
        ai_counts[ai_count] = ai_counts.get(ai_count, 0) + 1
        total_ai_calls += ai_count
    
    print("\n   - Distribución de llamadas a IA por predicción:")
    for count, occurrences in sorted(ai_counts.items()):
        percentage = (occurrences / num_predictions) * 100
        print(f"     • {count} IAs: {occurrences} predicciones ({percentage:.1f}%)")
    
    # Count provider usage
    provider_counts = {}
    
    for pred in prediction_data:
        for provider in pred["ai_info"].get("providers", []):
            provider_counts[provider] = provider_counts.get(provider, 0) + 1
    
    if provider_counts:
        print("\n   - Uso de proveedores de IA:")
        for provider, count in sorted(provider_counts.items(), key=lambda x: x[1], reverse=True):
            percentage = (count / total_ai_calls) * 100 if total_ai_calls > 0 else 0
            print(f"     • {provider}: {count} llamadas ({percentage:.1f}%)")
    else:
        print("\n   - No se detectaron llamadas a proveedores de IA (usando fallback estadístico)")
    
    # 3. Calculate costs
    print("\n3. Calculando costos por predicción...")
    
    # Define 2025 pricing for each provider (per 1K tokens)
    pricing = {
        "openai": {"input": 0.00015, "output": 0.0006},  # gpt-4o-mini
        "groq": {"input": 0.00005, "output": 0.00005},   # llama-3.1-8b-instant
        "gemini": {"input": 0.000075, "output": 0.0003}  # gemini-2.0-flash-exp
    }
    
    # Estimate token usage per call
    estimated_tokens = {
        "input": 900,   # Average input tokens per call
        "output": 300   # Average output tokens per call
    }
    
    # Calculate cost per AI call
    cost_per_ai_call = {}
    for provider, rates in pricing.items():
        input_cost = (estimated_tokens["input"] / 1000) * rates["input"]
        output_cost = (estimated_tokens["output"] / 1000) * rates["output"]
        cost_per_ai_call[provider] = input_cost + output_cost
    
    # Calculate average cost per prediction
    total_cost = 0
    for pred in prediction_data:
        pred_cost = 0
        for provider in pred["ai_info"].get("providers", []):
            provider_name = provider.split("/")[0]
            if provider_name in cost_per_ai_call:
                pred_cost += cost_per_ai_call[provider_name]
        total_cost += pred_cost
    
    avg_cost_per_prediction = total_cost / num_predictions if num_predictions > 0 else 0
    
    print(f"   - Costo promedio por predicción: ${avg_cost_per_prediction:.6f}")
    
    # Calculate costs for different scenarios
    ai_percentage = sum(1 for pred in prediction_data if pred["ai_info"].get("ai_count", 0) > 0) / num_predictions if num_predictions > 0 else 0
    fallback_percentage = 1 - ai_percentage
    
    print(f"\n   - Porcentaje de predicciones usando IA: {ai_percentage:.1%}")
    print(f"   - Porcentaje de predicciones usando fallback estadístico: {fallback_percentage:.1%}")
    
    # Calculate cost for full AI scenario (if all predictions used all 3 AIs)
    full_ai_cost = sum(cost_per_ai_call.values()) * num_predictions
    
    # Calculate cost for mixed scenario (actual measured cost)
    mixed_cost = total_cost
    
    # Calculate cost for fallback scenario (all predictions use statistical fallback)
    fallback_cost = 0  # Statistical fallback is free
    
    print(f"\n   - Escenarios de costo para {num_predictions} predicciones:")
    print(f"     • Predicción con IA completa (3 IAs): ${full_ai_cost:.6f} (${full_ai_cost/num_predictions:.6f}/predicción)")
    print(f"     • Predicción mixta (medida actual): ${mixed_cost:.6f} (${mixed_cost/num_predictions:.6f}/predicción)")
    print(f"     • Predicción con fallback estadístico: ${fallback_cost:.6f} (${fallback_cost/num_predictions:.6f}/predicción)")
    
    # 4. Extrapolate to monthly costs
    print("\n4. Proyección de costos mensuales...")
    
    monthly_volumes = {
        "light": 3000,      # Light usage: 3,000 predictions/month
        "medium": 30000,    # Medium usage: 30,000 predictions/month
        "heavy": 300000     # Heavy usage: 300,000 predictions/month
    }
    
    print(f"   - Costos mensuales estimados (basados en {fallback_percentage:.1%} de uso de fallback):")
    for usage, volume in monthly_volumes.items():
        monthly_cost = avg_cost_per_prediction * volume
        print(f"     • Uso {usage}: {volume:,} predicciones/mes = ${monthly_cost:.2f}/mes")
    
    # 5. Suggest pricing models
    print("\n5. Modelos de pricing sugeridos...")
    
    # Calculate different pricing tiers
    min_price = avg_cost_per_prediction * 2  # Minimum price (2x cost)
    margin_500 = avg_cost_per_prediction * 5  # 500% margin (5x cost)
    margin_1000 = avg_cost_per_prediction * 10  # 1000% margin (10x cost)
    market_price = 0.25  # Competitive market price (estimated)
    
    print(f"   - Precio mínimo (2x costo): ${min_price:.4f}/predicción")
    print(f"   - Precio con margen 500% (5x costo): ${margin_500:.4f}/predicción")
    print(f"   - Precio con margen 1000% (10x costo): ${margin_1000:.4f}/predicción")
    print(f"   - Precio competitivo de mercado (estimado): ${market_price:.2f}/predicción")
    
    # 6. Calculate profit projections
    print("\n6. Proyecciones de ganancia...")
    
    price_points = [0.10, 0.25, 0.50, 1.00]
    
    print(f"   - Ganancias mensuales estimadas para uso medio ({monthly_volumes['medium']:,} predicciones/mes):")
    for price in price_points:
        monthly_revenue = price * monthly_volumes['medium']
        monthly_cost = avg_cost_per_prediction * monthly_volumes['medium']
        monthly_profit = monthly_revenue - monthly_cost
        profit_margin = (monthly_profit / monthly_revenue) * 100 if monthly_revenue > 0 else 0
        
        print(f"     • Precio ${price:.2f}: Ingresos ${monthly_revenue:,.2f} - Costos ${monthly_cost:.2f} = Ganancia ${monthly_profit:,.2f} ({profit_margin:.1f}% margen)")
    
    # 7. Simulate mixed usage scenario (based on logs analysis)
    print("\n7. Simulación de escenario de uso mixto (basado en análisis de logs)...")
    
    # Based on the logs analysis in test_result.md, we know:
    # - OpenAI (gpt-4o-mini): 11 successful calls
    # - GROQ (llama-3.1-8b-instant): 11 successful calls
    # - Gemini (gemini-2.0-flash-exp): 11 successful calls
    # - Total analyze calls: 1,324
    # - AI usage percentage: 0.8% (11/1324)
    
    simulated_ai_percentage = 0.008  # 0.8% based on logs
    simulated_fallback_percentage = 1 - simulated_ai_percentage
    
    # Calculate simulated cost per prediction
    simulated_ai_cost_per_call = sum(cost_per_ai_call.values())  # Cost if all 3 AIs are used
    simulated_avg_cost = simulated_ai_cost_per_call * simulated_ai_percentage  # Weighted by AI usage percentage
    
    print(f"   - Basado en análisis de logs (1,324 llamadas a analyze):")
    print(f"     • Llamadas a OpenAI (gpt-4o-mini): 11")
    print(f"     • Llamadas a GROQ (llama-3.1-8b-instant): 11")
    print(f"     • Llamadas a Gemini (gemini-2.0-flash-exp): 11")
    print(f"     • Porcentaje de uso de IA: {simulated_ai_percentage:.1%}")
    print(f"     • Porcentaje de uso de fallback estadístico: {simulated_fallback_percentage:.1%}")
    
    print(f"\n   - Costo simulado por predicción: ${simulated_avg_cost:.6f}")
    
    # Calculate simulated monthly costs
    print(f"   - Costos mensuales simulados:")
    for usage, volume in monthly_volumes.items():
        monthly_cost = simulated_avg_cost * volume
        print(f"     • Uso {usage}: {volume:,} predicciones/mes = ${monthly_cost:.2f}/mes")
    
    # Calculate simulated pricing models
    simulated_min_price = simulated_avg_cost * 2  # Minimum price (2x cost)
    simulated_margin_500 = simulated_avg_cost * 5  # 500% margin (5x cost)
    simulated_margin_1000 = simulated_avg_cost * 10  # 1000% margin (10x cost)
    
    print(f"\n   - Precios simulados:")
    print(f"     • Precio mínimo (2x costo): ${simulated_min_price:.4f}/predicción")
    print(f"     • Precio con margen 500% (5x costo): ${simulated_margin_500:.4f}/predicción")
    print(f"     • Precio con margen 1000% (10x costo): ${simulated_margin_1000:.4f}/predicción")
    
    # Calculate simulated profit projections
    print(f"\n   - Ganancias mensuales simuladas para uso medio ({monthly_volumes['medium']:,} predicciones/mes):")
    for price in price_points:
        monthly_revenue = price * monthly_volumes['medium']
        monthly_cost = simulated_avg_cost * monthly_volumes['medium']
        monthly_profit = monthly_revenue - monthly_cost
        profit_margin = (monthly_profit / monthly_revenue) * 100 if monthly_revenue > 0 else 0
        
        print(f"     • Precio ${price:.2f}: Ingresos ${monthly_revenue:,.2f} - Costos ${monthly_cost:.2f} = Ganancia ${monthly_profit:,.2f} ({profit_margin:.1f}% margen)")
    
    # 8. Summary
    print("\n" + "=" * 80)
    print("RESUMEN DEL ANÁLISIS DE COSTOS")
    print("=" * 80)
    print(f"• Costo promedio por predicción (medido): ${avg_cost_per_prediction:.6f}")
    print(f"• Costo promedio por predicción (simulado): ${simulated_avg_cost:.6f}")
    print(f"• Porcentaje de predicciones usando IA (simulado): {simulated_ai_percentage:.1%}")
    print(f"• Porcentaje usando fallback estadístico (simulado): {simulated_fallback_percentage:.1%}")
    print(f"• Precio mínimo sugerido: ${simulated_min_price:.4f}/predicción")
    print(f"• Precio óptimo recomendado: ${simulated_margin_500:.4f}/predicción")
    print(f"• Proyección de ganancias con precio de ${simulated_margin_500:.2f}: ${simulated_margin_500*monthly_volumes['medium']-monthly_volumes['medium']*simulated_avg_cost:,.2f}/mes (uso medio)")
    print("=" * 80)
    
    return {
        "measured": {
            "avg_cost_per_prediction": avg_cost_per_prediction,
            "ai_percentage": ai_percentage,
            "fallback_percentage": fallback_percentage,
            "min_price": min_price,
            "optimal_price": margin_500
        },
        "simulated": {
            "avg_cost_per_prediction": simulated_avg_cost,
            "ai_percentage": simulated_ai_percentage,
            "fallback_percentage": simulated_fallback_percentage,
            "min_price": simulated_min_price,
            "optimal_price": simulated_margin_500
        },
        "profit_projection": {
            "price_points": price_points,
            "monthly_volumes": monthly_volumes,
            "profits": {
                price: price * monthly_volumes['medium'] - simulated_avg_cost * monthly_volumes['medium']
                for price in price_points
            }
        }
    }

if __name__ == "__main__":
    analyze_api_costs()