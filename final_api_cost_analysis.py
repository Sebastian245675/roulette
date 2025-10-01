import unittest
import requests
import json
import os
import re
import time
import subprocess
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

class APICostAnalysisTest(unittest.TestCase):
    """Comprehensive API cost analysis"""
    
    def test_api_cost_analysis(self):
        """Analyze API costs from backend logs"""
        print("\n🔍 ANÁLISIS DE COSTOS DE API")
        print("====================================")
        
        # Get the logs from the backend error log which contains the API calls
        try:
            result = subprocess.run(["sudo", "cat", "/var/log/supervisor/backend.err.log"], 
                                   capture_output=True, text=True)
            logs = result.stdout
            print(f"✅ Got logs from server error log: {len(logs)} characters")
        except Exception as e:
            print(f"❌ Error getting logs from server error log: {e}")
            logs = ""
        
        # Count API calls by provider based on the log patterns
        openai_calls = len(re.findall(r"LiteLLM completion\(\) model= gpt-4o-mini; provider = openai", logs))
        groq_calls = len(re.findall(r"LiteLLM completion\(\) model= llama-3.1-8b-instant; provider = groq", logs))
        gemini_calls = len(re.findall(r"LiteLLM completion\(\) model= gemini-2.0-flash-exp; provider = gemini", logs))
        
        # Count HTTP 200 responses for each provider
        openai_success = len(re.findall(r"HTTP Request: POST https://api\.openai\.com/v1/chat/completions \"HTTP/1\.1 200 OK\"", logs))
        groq_success = len(re.findall(r"HTTP Request: POST https://api\.groq\.com/openai/v1/chat/completions \"HTTP/1\.1 200 OK\"", logs))
        gemini_success = len(re.findall(r"HTTP Request: POST https://generativelanguage\.googleapis\.com/v1beta/models/gemini-2\.0-flash-exp:generateContent.*\"HTTP/1\.1 200 OK\"", logs))
        
        # Count successful completions
        openai_completions = len(re.findall(r"✅ openai gpt-4o-mini: Predicted", logs))
        groq_completions = len(re.findall(r"✅ groq llama-3.1-8b-instant: Predicted", logs))
        gemini_completions = len(re.findall(r"✅ gemini gemini-2.0-flash-exp: Predicted", logs))
        
        # Estimate tokens based on the review request
        prompt_tokens_per_call = 900  # Average between 800-1000 tokens
        response_tokens_per_call = 300  # Average between 200-400 tokens
        
        # Calculate total tokens
        openai_prompt_tokens = openai_success * prompt_tokens_per_call
        openai_response_tokens = openai_success * response_tokens_per_call
        groq_total_tokens = groq_success * (prompt_tokens_per_call + response_tokens_per_call)
        gemini_prompt_tokens = gemini_success * prompt_tokens_per_call
        gemini_response_tokens = gemini_success * response_tokens_per_call
        
        # Calculate costs based on 2025 prices from the review request
        openai_prompt_cost = openai_prompt_tokens * 0.00015 / 1000  # $0.00015 per 1K tokens
        openai_response_cost = openai_response_tokens * 0.0006 / 1000  # $0.0006 per 1K tokens
        openai_total_cost = openai_prompt_cost + openai_response_cost
        
        groq_total_cost = groq_total_tokens * 0.00005 / 1000  # $0.00005 per 1K tokens
        
        gemini_prompt_cost = gemini_prompt_tokens * 0.000075 / 1000  # $0.000075 per 1K tokens
        gemini_response_cost = gemini_response_tokens * 0.0003 / 1000  # $0.0003 per 1K tokens
        gemini_total_cost = gemini_prompt_cost + gemini_response_cost
        
        # Calculate total cost
        total_cost = openai_total_cost + groq_total_cost + gemini_total_cost
        
        # Print results
        print("\n📊 CONTEO DE LLAMADAS POR API")
        print(f"OpenAI (gpt-4o-mini): {openai_success} llamadas exitosas de {openai_calls} totales ({openai_completions} predicciones)")
        print(f"GROQ (llama-3.1-8b-instant): {groq_success} llamadas exitosas de {groq_calls} totales ({groq_completions} predicciones)")
        print(f"Gemini (gemini-2.0-flash): {gemini_success} llamadas exitosas de {gemini_calls} totales ({gemini_completions} predicciones)")
        
        print("\n💰 ESTIMACIÓN DE TOKENS")
        print(f"Prompt estimado: ~{prompt_tokens_per_call} tokens por llamada")
        print(f"Response estimado: ~{response_tokens_per_call} tokens por respuesta")
        print(f"Total por llamada: ~{prompt_tokens_per_call + response_tokens_per_call} tokens")
        
        print("\n💵 CÁLCULOS DE COSTO (Precios 2025)")
        print(f"OpenAI gpt-4o-mini: ${openai_total_cost:.6f} ({openai_prompt_tokens} tokens prompt, {openai_response_tokens} tokens response)")
        print(f"GROQ llama-3.1-8b-instant: ${groq_total_cost:.6f} ({groq_total_tokens} tokens totales)")
        print(f"Gemini 2.0 Flash: ${gemini_total_cost:.6f} ({gemini_prompt_tokens} tokens prompt, {gemini_response_tokens} tokens response)")
        
        print("\n💲 DESGLOSE DETALLADO")
        print(f"Costo por llamada OpenAI: ${(openai_prompt_cost + openai_response_cost) / max(1, openai_success):.6f}")
        print(f"Costo por llamada GROQ: ${groq_total_cost / max(1, groq_success):.6f}")
        print(f"Costo por llamada Gemini: ${gemini_total_cost / max(1, gemini_success):.6f}")
        print(f"Total de llamadas: {openai_success + groq_success + gemini_success}")
        print(f"COSTO TOTAL ESTIMADO: ${total_cost:.6f}")
        
        # Get the output log to check for analyze API calls
        try:
            result = subprocess.run(["sudo", "cat", "/var/log/supervisor/backend.out.log"], 
                                   capture_output=True, text=True)
            out_logs = result.stdout
            analyze_calls = len(re.findall(r"POST /api/analyze HTTP/1\.1\" 200 OK", out_logs))
            print(f"\n📝 ANÁLISIS ADICIONAL")
            print(f"Total de llamadas a /api/analyze: {analyze_calls}")
            
            # Estimate what percentage of analyze calls used AI vs statistical fallback
            ai_calls = openai_success + groq_success + gemini_success
            statistical_calls = max(0, analyze_calls - (ai_calls // 3))  # Assuming 3 AI calls per analyze
            
            print(f"Llamadas que usaron AI: ~{ai_calls // 3} ({(ai_calls // 3) / max(1, analyze_calls) * 100:.1f}%)")
            print(f"Llamadas que usaron fallback estadístico: ~{statistical_calls} ({statistical_calls / max(1, analyze_calls) * 100:.1f}%)")
            
            # Calculate the cost if all calls had used AI
            potential_openai_prompt_tokens = analyze_calls * prompt_tokens_per_call
            potential_openai_response_tokens = analyze_calls * response_tokens_per_call
            potential_openai_cost = (potential_openai_prompt_tokens * 0.00015 / 1000) + (potential_openai_response_tokens * 0.0006 / 1000)
            
            potential_groq_tokens = analyze_calls * (prompt_tokens_per_call + response_tokens_per_call)
            potential_groq_cost = potential_groq_tokens * 0.00005 / 1000
            
            potential_gemini_prompt_tokens = analyze_calls * prompt_tokens_per_call
            potential_gemini_response_tokens = analyze_calls * response_tokens_per_call
            potential_gemini_cost = (potential_gemini_prompt_tokens * 0.000075 / 1000) + (potential_gemini_response_tokens * 0.0003 / 1000)
            
            # Calculate potential cost if all calls had used all 3 AI providers
            potential_total_cost = potential_openai_cost + potential_groq_cost + potential_gemini_cost
            
            print(f"\n💲 COSTO POTENCIAL (si todas las llamadas usaran AI)")
            print(f"Costo potencial OpenAI: ${potential_openai_cost:.6f}")
            print(f"Costo potencial GROQ: ${potential_groq_cost:.6f}")
            print(f"Costo potencial Gemini: ${potential_gemini_cost:.6f}")
            print(f"COSTO POTENCIAL TOTAL: ${potential_total_cost:.6f}")
            
            # Calculate savings from using statistical fallback
            savings = potential_total_cost - total_cost
            savings_percentage = (savings / potential_total_cost) * 100 if potential_total_cost > 0 else 0
            
            print(f"\n💰 AHORRO POR USAR FALLBACK ESTADÍSTICO")
            print(f"Ahorro total: ${savings:.6f}")
            print(f"Porcentaje de ahorro: {savings_percentage:.1f}%")
            
            # Calculate cost per prediction
            print(f"\n💵 COSTO POR PREDICCIÓN")
            print(f"Costo por predicción con AI: ${potential_total_cost / max(1, analyze_calls):.6f}")
            print(f"Costo por predicción con fallback: ${total_cost / max(1, analyze_calls):.6f}")
            print(f"Ahorro por predicción: ${(potential_total_cost - total_cost) / max(1, analyze_calls):.6f}")
            
            # Calculate monthly cost estimates based on different usage levels
            print(f"\n📈 ESTIMACIONES MENSUALES (basado en diferentes niveles de uso)")
            
            # Light usage: 100 predictions per day
            light_predictions = 100 * 30  # 100 predictions per day for 30 days
            light_cost_with_ai = potential_total_cost / max(1, analyze_calls) * light_predictions
            light_cost_with_fallback = total_cost / max(1, analyze_calls) * light_predictions
            
            # Medium usage: 1,000 predictions per day
            medium_predictions = 1000 * 30  # 1,000 predictions per day for 30 days
            medium_cost_with_ai = potential_total_cost / max(1, analyze_calls) * medium_predictions
            medium_cost_with_fallback = total_cost / max(1, analyze_calls) * medium_predictions
            
            # Heavy usage: 10,000 predictions per day
            heavy_predictions = 10000 * 30  # 10,000 predictions per day for 30 days
            heavy_cost_with_ai = potential_total_cost / max(1, analyze_calls) * heavy_predictions
            heavy_cost_with_fallback = total_cost / max(1, analyze_calls) * heavy_predictions
            
            print(f"Uso ligero (100 predicciones/día, 3,000/mes):")
            print(f"  - Con AI: ${light_cost_with_ai:.2f}")
            print(f"  - Con fallback: ${light_cost_with_fallback:.2f}")
            print(f"  - Ahorro: ${light_cost_with_ai - light_cost_with_fallback:.2f}")
            
            print(f"Uso medio (1,000 predicciones/día, 30,000/mes):")
            print(f"  - Con AI: ${medium_cost_with_ai:.2f}")
            print(f"  - Con fallback: ${medium_cost_with_fallback:.2f}")
            print(f"  - Ahorro: ${medium_cost_with_ai - medium_cost_with_fallback:.2f}")
            
            print(f"Uso intenso (10,000 predicciones/día, 300,000/mes):")
            print(f"  - Con AI: ${heavy_cost_with_ai:.2f}")
            print(f"  - Con fallback: ${heavy_cost_with_fallback:.2f}")
            print(f"  - Ahorro: ${heavy_cost_with_ai - heavy_cost_with_fallback:.2f}")
            
            # Summary
            print(f"\n📊 RESUMEN DE COSTOS")
            print(f"Costo actual por sesión: ${total_cost:.6f}")
            print(f"Costo potencial por sesión (sin fallback): ${potential_total_cost:.6f}")
            print(f"Ahorro por sesión: ${savings:.6f} ({savings_percentage:.1f}%)")
            print(f"Costo mensual estimado (uso medio): ${medium_cost_with_fallback:.2f}")
            print(f"Ahorro mensual estimado (uso medio): ${medium_cost_with_ai - medium_cost_with_fallback:.2f}")
            
        except Exception as e:
            print(f"\n❌ Error getting output logs: {e}")
        
        return {
            "openai_calls": openai_success,
            "groq_calls": groq_success,
            "gemini_calls": gemini_success,
            "openai_cost": openai_total_cost,
            "groq_cost": groq_total_cost,
            "gemini_cost": gemini_total_cost,
            "total_cost": total_cost,
            "potential_total_cost": potential_total_cost if 'potential_total_cost' in locals() else 0,
            "savings": savings if 'savings' in locals() else 0,
            "savings_percentage": savings_percentage if 'savings_percentage' in locals() else 0
        }

if __name__ == "__main__":
    # Run the test
    unittest.main()