from llama_cpp import Llama
import os
from dotenv import load_dotenv

load_dotenv()
_model_path = os.getenv("MISTRAL_MODEL_PATH")
_llm = None

def load_model():
    global _llm
    if _llm is None:
        _llm = Llama(model_path=_model_path, n_ctx=2048)

def get_local_response(prompt: str) -> str:
    load_model()
    result = _llm(prompt=prompt, max_tokens=512, stop=["</s>"])
    return result["choices"][0]["text"].strip()
