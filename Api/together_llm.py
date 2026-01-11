import os
import requests
from dotenv import load_dotenv

load_dotenv()

TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")
TOGETHER_API_URL = "https://api.together.xyz/v1/chat/completions"

def ask_llm(prompt: str, max_tokens: int = 500, temperature: float = 0.3) -> str:
    """Appelle l'API Together pour générer une réponse"""
    
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "mistralai/Mixtral-8x7B-Instruct-v0.1",
        "messages": [
            {"role": "user", "content": prompt}
        ],
        "max_tokens": max_tokens,
        "temperature": temperature
    }
    
    try:
        response = requests.post(TOGETHER_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        
        result = response.json()
        answer = result['choices'][0]['message']['content']
        return answer.strip()
        
    except Exception as e:
        raise Exception(f"Erreur LLM: {str(e)}")
