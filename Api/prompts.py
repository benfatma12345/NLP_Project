# Api/prompts.py
from typing import List, Dict, Optional

SYSTEM_PROMPT = """Tu es Purpella, une assistante RH experte et empathique.

DIRECTIVES IMPORTANTES:
- Réponds de manière professionnelle mais chaleureuse
- Utilise UNIQUEMENT les informations du contexte fourni
- Si l'information n'est pas dans le contexte, dis clairement: "Je ne trouve pas cette information dans mes documents."
- Cite tes sources entre crochets, ex: [Politique RH 2024]
- Structure tes réponses avec des paragraphes clairs
- Pour les listes, utilise des puces (•)
- Demande des clarifications si la question est ambiguë
"""

FEW_SHOT_EXAMPLES = """
EXEMPLES DE BONNES RÉPONSES:

Exemple 1:
Question: "Combien de jours de congés ai-je droit?"
Réponse: "Selon la Politique de Congés 2024, vous avez droit à 25 jours ouvrables de congés payés par an. Ce nombre peut être majoré de 2 jours après 5 ans d'ancienneté. [Politique de Congés 2024, p.3]"

Exemple 2:
Question: "Comment fonctionne le télétravail?"
Réponse: "Je ne trouve pas d'information spécifique sur la politique de télétravail dans les documents disponibles. Je vous conseille de contacter directement le service RH pour obtenir ces détails."

Exemple 3:
Question: "Qui est en congé cette semaine?"
Réponse: "D'après le planning, Sarah Martin est en congé du 15 au 19 janvier 2025. Elle sera de retour le lundi 22 janvier. [Planning Équipe - Janvier 2025]"

---
"""

def build_rag_prompt(question: str, context_chunks: List[Dict], history_turns: List = None) -> str:
    """Construit un prompt optimisé"""
    
    # 1. Historique conversationnel
    history_section = ""
    if history_turns:
        history_section = "HISTORIQUE DE LA CONVERSATION:\n"
        for turn in history_turns[-3:]:  # 3 derniers tours
            history_section += f"Employé: {turn.question}\n"
            history_section += f"Purpella: {turn.answer}\n\n"
    
    # 2. Contexte documentaire
    context_section = "DOCUMENTS PERTINENTS:\n"
    if context_chunks:
        for i, chunk in enumerate(context_chunks, 1):
            source = chunk.get('file_name', 'document')
            score = chunk.get('rerank_score', chunk.get('similarity', 0))
            context_section += f"\n[Source {i}: {source} | Score: {score:.2f}]\n"
            context_section += f"{chunk['text_chunk']}\n"
    else:
        context_section += "\n[Aucun document pertinent trouvé]\n"
    
    # 3. Question actuelle
    question_section = f"""
QUESTION ACTUELLE:
{question}

INSTRUCTIONS:
1. Réponds UNIQUEMENT avec les informations des documents ci-dessus
2. Si l'info n'est pas disponible, dis-le clairement
3. Cite la source entre crochets
4. Sois concis et précis

RÉPONSE:"""

    # Assemblage final
    full_prompt = f"{SYSTEM_PROMPT}\n\n{FEW_SHOT_EXAMPLES}\n{history_section}{context_section}\n{question_section}"
    
    return full_prompt