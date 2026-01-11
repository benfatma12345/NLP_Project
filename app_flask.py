from flask import Flask, request, jsonify, render_template_string
import tempfile
import webbrowser
import os
from db.db import init_db, SessionLocal as Session
from models.db_models import DocumentChunk
from utils.document_utils import extract_text, get_file_metadata
from utils.embedding_utils import split_text, generate_embeddings
from flask_cors import CORS

from flask import Flask, request, jsonify
from Api.together_llm import ask_llm  # Assure-toi que cette fonction existe
from search.search_logic import search_similar_chunks


app = Flask(__name__)
CORS(app)
init_db()
@app.route('/search', methods=['POST'])
def search():
    data = request.json
    query = data.get('query')
    
    if not query:
        return jsonify({"error": "No query provided"}), 400

    try:
        # 1. Recherche les documents les plus pertinents (Aspect NLP : Similarité)
        # On récupère les 3 meilleurs chunks
        results = search_similar_chunks(query, top_k=3)
        
        # 2. Construire le contexte pour le LLM
        context = "\n\n".join([r['text_chunk'] for r in results])
        
        # 3. Créer le prompt final
        prompt = f"""Tu es un assistant intelligent. Réponds à la question en utilisant UNIQUEMENT le contexte fourni.
        
        CONTEXTE:
        {context}
        
        QUESTION:
        {query}
        
        RÉPONSE:"""
        
        # 4. Appeler le LLM (Together AI / Mistral)
        answer = ask_llm(prompt)
        
        return jsonify({
            "answer": answer,
            "sources": results # On renvoie aussi les sources pour l'interface
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500



@app.route('/process-documents', methods=['POST'])
def process_documents():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    uploaded_file = request.files['file']
    filename = uploaded_file.filename
    file_path = os.path.join(tempfile.gettempdir(), filename)
    uploaded_file.save(file_path)

    try:
        text = extract_text(file_path)
        chunks = split_text(text)
        embeddings = generate_embeddings(chunks)
        metadata = get_file_metadata(file_path)

        session = Session()
        for i, (chunk, emb) in enumerate(zip(chunks, embeddings)):
            doc = DocumentChunk(
                file_name=filename,
                chunk_index=i,
                text_chunk=chunk,
                embedding=emb,
                doc_metadata=metadata 
            )
            session.add(doc)
        session.commit()
        session.close()

        return jsonify({
            "file": filename,
            "chunks": len(chunks),
            "status": "success"
        })

    except Exception as e:
        return jsonify({
            "file": filename,
            "error": str(e),
            "status": "failed"
        }), 500


if __name__ == '__main__':
    app.run(debug=True)