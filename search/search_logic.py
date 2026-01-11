from sqlalchemy import text
from db.db import SessionLocal
from utils.embedding_utils import generate_embeddings, rerank_results
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)

def search_similar_chunks(query_text: str, top_k: int = 5, use_rerank: bool = True) -> List[Dict]:
    """Recherche améliorée avec reranking"""
    session = SessionLocal()
    
    try:
        # 1. Générer embedding de la requête
        query_embedding = generate_embeddings([query_text])[0]
        
        # 2. Convertir l'embedding en string pour PostgreSQL
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"
        
        # 3. Recherche vectorielle
        fetch_k = top_k * 3 if use_rerank else top_k
        
        # ✅ Utiliser format() pour injecter directement l'embedding (sécurisé car c'est notre propre donnée)
        sql_query = f"""
            SELECT 
                id, 
                text_chunk, 
                file_name, 
                chunk_index,
                1 - (embedding <=> '{embedding_str}'::vector) as similarity
            FROM document_chunks
            ORDER BY embedding <=> '{embedding_str}'::vector
            LIMIT :limit
        """
        
        results = session.execute(text(sql_query), {'limit': fetch_k}).fetchall()
        
        # 4. Convertir en liste de dicts
        chunks = []
        for row in results:
            chunks.append({
                'id': row[0],
                'text_chunk': row[1],
                'file_name': row[2],
                'chunk_index': row[3],
                'similarity': float(row[4])
            })
        
        logger.info(f"Trouvé {len(chunks)} chunks pour la requête")
        
        # 5. Reranking si activé
        if use_rerank and len(chunks) > top_k:
            chunks = rerank_results(query_text, chunks, top_k)
            logger.info(f"Reranking effectué, {top_k} chunks retournés")
        else:
            chunks = chunks[:top_k]
        
        return chunks
        
    except Exception as e:
        logger.error(f"Erreur recherche: {e}")
        import traceback
        logger.error(traceback.format_exc())
        return []
    finally:
        session.close()


def search_by_keywords(query_text: str, top_k: int = 5) -> List[Dict]:
    """Recherche par mots-clés (fallback)"""
    session = SessionLocal()
    
    try:
        # PostgreSQL full-text search
        results = session.execute(text("""
            SELECT 
                id, 
                text_chunk, 
                file_name,
                ts_rank(
                    to_tsvector('french', text_chunk), 
                    plainto_tsquery('french', :query)
                ) as rank
            FROM document_chunks
            WHERE to_tsvector('french', text_chunk) @@ plainto_tsquery('french', :query)
            ORDER BY rank DESC
            LIMIT :limit
        """), {'query': query_text, 'limit': top_k}).fetchall()
        
        chunks = []
        for row in results:
            chunks.append({
                'id': row[0],
                'text_chunk': row[1],
                'file_name': row[2],
                'rank': float(row[3])
            })
        
        return chunks
        
    except Exception as e:
        logger.error(f"Erreur recherche keywords: {e}")
        return []
    finally:
        session.close()