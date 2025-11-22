import google.generativeai as genai
import os

# Configura a chave
api_key = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=api_key)

print("Consultando modelos disponíveis...")
try:
    for m in genai.list_models():
        # Filtra apenas modelos que geram texto (ignora os de embedding)
        if 'generateContent' in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"Erro ao listar: {e}")
