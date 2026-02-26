from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from dotenv import load_dotenv
from typing import List
import os
import tempfile
import uvicorn

# Vos imports personnalisés
from db.db import init_db, SessionLocal
from models.db_models import ConversationMemory, DocumentChunk
from search.search_logic import search_similar_chunks
from Api.together_llm import ask_llm
from utils.document_utils import extract_text, get_file_metadata
from utils.embedding_utils import split_text, generate_embeddings
from Api.meeting_summary import transcribe_audio, summarize_meeting_text, MeetingSummary

# Charger variables d’environnement
load_dotenv()

# Initialiser DB
init_db()

app = FastAPI(
    title="Purpella Unified RAG API",
    description="Interface unique pour Chat, Documents et Meetings",
    version="1.1.0"
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dépendance de session SQLAlchemy
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ---------- MODELES Pydantic ----------
class QueryInput(BaseModel):
    session_id: str
    question: str
    top_k: int = 5

class AskResponse(BaseModel):
    answer: str
    context: List[dict]
    prompt: str
    metadata: dict

class ResetResponse(BaseModel):
    message: str

# ---------- ENDPOINT CHAT (/ask) ----------
@app.post("/ask", response_model=AskResponse, tags=["Conversation"])
def ask_purpella(query: QueryInput, db: Session = Depends(get_db)):
    try:
        # 1. Historique
        history = db.query(ConversationMemory)\
            .filter(ConversationMemory.session_id == query.session_id)\
            .order_by(ConversationMemory.turn_number.desc())\
            .limit(3)\
            .all()[::-1]

        history_text = ""
        for turn in history:
            history_text += f"User: {turn.question}\nPurpella: {turn.answer}\n\n"

        # 2. RAG
        chunks = search_similar_chunks(query.question, query.top_k)
        context_text = "\n- " + "\n- ".join(chunk["text_chunk"] for chunk in chunks)

        # 3. Prompt
        prompt = f"You are Purpella, an HR assistant.\n\nHistory:\n{history_text}\nContext:\n{context_text}\n\nQuestion: {query.question}\nPurpella:"

        # 4. LLM
        answer = ask_llm(prompt)

        # 5. Sauvegarde mémoire
        max_turn = db.query(ConversationMemory.turn_number).filter_by(session_id=query.session_id).order_by(ConversationMemory.turn_number.desc()).first()
        next_turn = (max_turn[0] + 1) if max_turn else 1
        
        db.add(ConversationMemory(session_id=query.session_id, turn_number=next_turn, question=query.question, answer=answer))
        db.commit()

        return {
            "answer": answer,
            "context": chunks,
            "prompt": prompt,
            "metadata": {"intent": "RH_Query", "chunks_used": len(chunks), "response_time_ms": 100}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---------- ENDPOINT MEETING (/summarize_meeting) ----------
@app.post("/summarize_meeting", response_model=MeetingSummary, tags=["Meeting Analyzer"])
async def summarize_meeting(mp3_file: UploadFile = File(None), transcript: str = Form(None)):
    try:
        text = transcribe_audio(mp3_file) if mp3_file else transcript
        if not text: raise HTTPException(status_code=400, detail="No input provided")
        return summarize_meeting_text(text)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ---------- ENDPOINT RESET ----------
@app.delete("/reset_session/{session_id}", tags=["Conversation"])
def reset_session(session_id: str, db: Session = Depends(get_db)):
    db.query(ConversationMemory).filter_by(session_id=session_id).delete()
    db.commit()
    return {"message": "Reset OK"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)