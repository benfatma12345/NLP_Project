import streamlit as st
import requests
import json
import pandas as pd
import time
from datetime import datetime
import plotly.express as px
import plotly.graph_objects as go

# --- CONFIGURATION DE LA PAGE ---
st.set_page_config(
    page_title="Purpella RAG Interface",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- BACKEND URLS ---
st.sidebar.markdown("### 🔌 Configuration Serveurs")
FLASK_BACKEND = st.sidebar.text_input("URL Flask (Documents)", "http://localhost:5000")
FASTAPI_BACKEND = st.sidebar.text_input("URL FastAPI (Chat)", "http://localhost:8000")

# --- INITIALISATION SESSION STATE ---
if 'session_id' not in st.session_state:
    st.session_state.session_id = f"session_{int(time.time())}"
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'processing_status' not in st.session_state:
    st.session_state.processing_status = {}
if 'uploaded_files' not in st.session_state:
    st.session_state.uploaded_files = []

# --- STYLES CSS ---
st.markdown("""
<style>
    .chat-bubble-user {
        background-color: #3B82F6; color: white; padding: 15px;
        border-radius: 15px 15px 0px 15px; margin: 10px 0; max-width: 80%; margin-left: auto;
    }
    .chat-bubble-assistant {
        background-color: #F3F4F6; color: #1F2937; padding: 15px;
        border-radius: 15px 15px 15px 0px; margin: 10px 0; max-width: 80%; border: 1px solid #E5E7EB;
    }
    .main-header { font-size: 2.2rem; color: #1E3A8A; text-align: center; font-weight: bold; }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">🤖 Purpella RAG System</h1>', unsafe_allow_html=True)

# --- SIDEBAR ---
with st.sidebar:
    st.markdown(f"**Session ID:** `{st.session_state.session_id}`")
    
    top_k = st.slider("Nombre de chunks (Top-K)", 1, 10, 5)
    
    if st.button("🔄 Nouvelle Session", use_container_width=True):
        st.session_state.session_id = f"session_{int(time.time())}"
        st.session_state.conversation_history = []
        st.rerun()

    st.markdown("---")
    st.markdown("### 📈 Stats Session")
    st.metric("Messages", len(st.session_state.conversation_history))
    
    # Calcul sécurisé du temps moyen
    assistant_msgs = [m for m in st.session_state.conversation_history if m.get('role') == 'assistant']
    if assistant_msgs:
        total_time = sum(m.get('metadata', {}).get('response_time_ms', 0) for m in assistant_msgs)
        avg_time = total_time / len(assistant_msgs)
        st.metric("Temps rép. moyen", f"{avg_time:.0f} ms")

# --- ONGLETS ---
tab1, tab2, tab3, tab4 = st.tabs(["💬 Chat", "📤 Documents", "📊 Analytics", "📋 Historique"])

# --- ONGLET 1 : CHAT ---
with tab1:
    # Zone d'affichage des messages
    for msg in st.session_state.conversation_history:
        if msg['role'] == 'user':
            st.markdown(f'<div class="chat-bubble-user">{msg["content"]}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="chat-bubble-assistant">{msg.get("answer", "Erreur de réponse")}</div>', unsafe_allow_html=True)
            
            # Détails techniques (Expander sécurisé)
            with st.expander("🔍 Détails techniques"):
                meta = msg.get('metadata', {})
                c1, c2, c3 = st.columns(3)
                c1.metric("Intention", meta.get('intent', 'N/A'))
                c2.metric("Confiance", f"{meta.get('intent_confidence', 0):.2%}")
                c3.metric("Temps", f"{meta.get('response_time_ms', 0)}ms")
                
                # Affichage des sources (Context)
                contexts = msg.get('context', [])
                if contexts:
                    st.markdown("**Sources utilisées :**")
                    for i, c in enumerate(contexts[:3]):
                        # On gère 'text_chunk' ou 'text' selon ce que renvoie FastAPI
                        txt = c.get('text_chunk') or c.get('text') or "Contenu vide"
                        st.caption(f"Source {i+1}: {txt[:150]}...")

    # Formulaire de saisie
    with st.form("chat_input", clear_on_submit=True):
        user_query = st.text_input("Posez votre question aux RH :", placeholder="Ex: Quelle est la politique de télétravail ?")
        submitted = st.form_submit_button("Envoyer ➤")

        if submitted and user_query:
            # 1. Ajouter le message utilisateur
            st.session_state.conversation_history.append({"role": "user", "content": user_query})
            
            # 2. Appel API
            try:
                with st.spinner("Purpella réfléchit..."):
                    payload = {"session_id": st.session_state.session_id, "question": user_query, "top_k": top_k}
                    res = requests.post(f"{FASTAPI_BACKEND}/ask", json=payload, timeout=60)
                    
                    if res.status_code == 200:
                        data = res.json()
                        # Ajouter la réponse avec métadonnées
                        st.session_state.conversation_history.append({
                            "role": "assistant",
                            "answer": data.get("answer"),
                            "metadata": data.get("metadata", {}),
                            "context": data.get("context", [])
                        })
                        st.rerun()
                    else:
                        st.error(f"Erreur Serveur ({res.status_code}): {res.text}")
            except Exception as e:
                st.error(f"Erreur de connexion : {e}")

# --- ONGLET 2 : DOCUMENTS ---
with tab2:
    st.subheader("📤 Gestion des documents (RAG)")
    uploaded_files = st.file_uploader("Charger des fichiers PDF/TXT", accept_multiple_files=True)
    
    if st.button("Lancer le traitement", type="primary"):
        if uploaded_files:
            for f in uploaded_files:
                with st.spinner(f"Traitement de {f.name}..."):
                    try:
                        files = {"file": (f.name, f.getvalue())}
                        res = requests.post(f"{FLASK_BACKEND}/process-documents", files=files)
                        if res.status_code == 200:
                            st.success(f"✅ {f.name} traité !")
                            st.session_state.processing_status[f.name] = "Succès"
                        else:
                            st.error(f"❌ Erreur sur {f.name}")
                    except:
                        st.error(f"Connexion impossible au backend Flask")
        else:
            st.warning("Veuillez sélectionner des fichiers.")

# --- ONGLET 3 : ANALYTICS ---
with tab3:
    if assistant_msgs:
        st.subheader("📊 Performances du RAG")
        df_stats = pd.DataFrame([
            {
                "Temps (ms)": m.get('metadata', {}).get('response_time_ms', 0),
                "Confiance": m.get('metadata', {}).get('intent_confidence', 0),
                "Chunks": m.get('metadata', {}).get('chunks_used', 0)
            } for m in assistant_msgs
        ])
        
        fig = px.line(df_stats, y="Temps (ms)", title="Latence par message")
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Lancez une discussion pour voir les analyses.")

# --- ONGLET 4 : HISTORIQUE ---
with tab4:
    if st.session_state.conversation_history:
        st.download_button(
            "💾 Exporter la conversation (JSON)",
            data=json.dumps(st.session_state.conversation_history, indent=2),
            file_name=f"chat_{st.session_state.session_id}.json",
            mime="application/json"
        )
        st.json(st.session_state.conversation_history)
    else:
        st.write("Historique vide.")