from sentence_transformers import SentenceTransformer
from typing import List, Dict  # ✅ AJOUTEZ CETTE LIGNE
import numpy as np
from sentence_transformers import CrossEncoder

# Ce modèle est spécialisé pour dire si un passage répond à une question
rerank_model = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')

model = SentenceTransformer('all-MiniLM-L6-v2')

def generate_embedding(text):
    return model.encode(text).tolist()

def generate_embeddings(text_chunks):
    return model.encode(text_chunks).tolist()

def split_text(text, max_length=500, overlap=100):
    """
    Découpage intelligent avec chevauchement pour préserver le contexte NLP.
    """
    paragraphs = [p.strip() for p in text.split("\n") if p.strip()]
    chunks = []
    current_chunk = ""

    for para in paragraphs:
        # Si le paragraphe seul est plus grand que max_length, on le traite
        if len(para) > max_length:
            # On pourrait ici ajouter une logique pour couper par phrases
            pass 
        
        if len(current_chunk) + len(para) <= max_length:
            current_chunk += para + "\n"
        else:
            chunks.append(current_chunk.strip())
            # NLP Trick: On repart avec une partie de la fin du chunk précédent
            # pour garder le lien contextuel
            overlap_text = current_chunk[-overlap:] if len(current_chunk) > overlap else current_chunk
            current_chunk = overlap_text + " " + para + "\n"

    if current_chunk:
        chunks.append(current_chunk.strip())
    return chunks


def rerank_results(query_text: str, chunks: List[Dict], top_k: int = 5) -> List[Dict]:
    if not chunks:
        return chunks

    # On prépare les paires (Question, Texte du Chunk)
    pairs = [[query_text, chunk.get("text_chunk", "")] for chunk in chunks]
    
    # Le modèle donne un score de pertinence direct
    scores = rerank_model.predict(pairs)
    
    for i, score in enumerate(scores):
        chunks[i]["rerank_score"] = float(score)
    
    # Tri par score de pertinence pur
    chunks.sort(key=lambda x: x.get("rerank_score", 0), reverse=True)
    
    return chunks[:top_k]

def cosine_similarity(vec1: np.ndarray, vec2: np.ndarray) -> float:
    """Calcule la similarité cosinus entre deux vecteurs"""
    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    
    if norm1 == 0 or norm2 == 0:
        return 0.0
    
    return dot_product / (norm1 * norm2)