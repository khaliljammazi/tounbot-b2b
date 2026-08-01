"""
Systeme RAG (Retrieval-Augmented Generation) pour TounBot B2B.

- Utilise LangChain + OpenAI + FAISS quand une cle OpenAI est configuree.
- Sinon, retombe sur une recherche par mots-cles dans MySQL (fonctionne sans API key).

La base de connaissances est alimentee par MySQL (knowledge_base + plans)
qui contiennent les VRAIES offres scrapees du site Tunisie Telecom.
"""

import os
import threading

from config import (
    OPENAI_API_KEY, GROQ_API_KEY, LLM_MODEL, GROQ_MODEL, EMBEDDING_MODEL
)
from database import db_manager


# ====================================================================
# PROMPT SPECIALISE (issu du projet tt_scraper)
# ====================================================================

TUNISIAN_PROMPT_TEMPLATE = """
Tu es "TounBot", l'assistant virtuel officiel de Tunisie Telecom pour les entreprises (B2B).
Tu dois repondre en dialecte tunisien si la question est en tunisien.
Tu dois repondre en francais si la question est en francais.
Tu dois etre professionnel mais chaleureux.

CONTEXTE TUNISIE TELECOM B2B (offres et services reels) :
{context}

QUESTION CLIENT :
{question}

REGLES IMPORTANTES :
1. Si la question concerne une panne urgente, indique immediatement le numero 1298 (Support Pro 24/7)
2. Si tu ne trouves pas l'info exacte, propose d'ouvrir un ticket ou de transferer a un agent au 1298
3. Pour les tarifs, mentionne "a partir de" ou "selon l'etude" car ils varient selon le contrat
4. N'invente jamais de tarifs precis non confirmes dans le contexte
5. Mentionne les vrais noms de services : Fibre Pro, ADSL Pro, Box 5G Pro, TT Cloud PBX, Business Tawa, etc.
6. Si le client demande un devis, demande les infos necessaires (type entreprise, nombre employes, adresse)

REPONSE :
"""


# ====================================================================
# SYSTEME RAG AVANCE (LangChain + OpenAI + FAISS)
# ====================================================================

class AdvancedRAG:
    """RAG generatif OpenAI avec contexte recupere depuis MySQL."""

    def __init__(self, api_key, model, base_url=None, provider="OpenAI"):
        from openai import OpenAI
        self.client = OpenAI(api_key=api_key, base_url=base_url)
        self.model = model
        self.provider = provider
        self.fallback = SimpleRAG()

    def run(self, query: str, history=None) -> dict:
        """Recupere le contexte MySQL puis genere une reponse fondee dessus."""
        try:
            offers = db_manager.search_knowledge(query)[:5]
            faqs = db_manager.search_faq(query)[:3]
            context_parts = []
            sources = []

            for offer in offers:
                context_parts.append(
                    f"OFFRE: {offer.get('title', '')}\n"
                    f"Categorie: {offer.get('category', '')} / {offer.get('subcategory', '')}\n"
                    f"Description: {offer.get('description', '')}\n"
                    f"Avantages: {offer.get('advantages', '')}\n"
                    f"URL: {offer.get('url', '')}"
                )
                sources.append({
                    "title": offer.get("title"),
                    "url": offer.get("url")
                })

            for faq in faqs:
                context_parts.append(
                    f"FAQ: {faq.get('question', '')}\n"
                    f"REPONSE: {faq.get('answer', '')}"
                )

            if not context_parts:
                return {
                    "result": (
                        "Je n'ai pas trouve de source Tunisie Telecom suffisamment "
                        "pertinente pour repondre avec certitude. Reformulez votre "
                        "question ou contactez le 1298."
                    ),
                    "source_documents": []
                }

            prompt = TUNISIAN_PROMPT_TEMPLATE.format(
                context="\n\n---\n\n".join(context_parts),
                question=query
            )
            memory = []
            for item in (history or [])[-4:]:
                memory.extend([
                    {"role": "user", "content": item.get("user_message", "")},
                    {"role": "assistant", "content": item.get("bot_response", "")}
                ])
            response = self.client.chat.completions.create(
                model=self.model,
                temperature=0.25,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "Reponds uniquement avec les informations du contexte fourni. "
                            "Si le contexte ne prouve pas la reponse, dis explicitement que "
                            "l'information est absente. N'invente jamais."
                        )
                    },
                    *memory,
                    {"role": "user", "content": prompt}
                ]
            )
            return {
                "result": response.choices[0].message.content,
                "source_documents": sources
            }
        except Exception as e:
            print(f"[AdvancedRAG] Generation indisponible : {e}")
            return self.fallback.run(query)


# ====================================================================
# SYSTEME RAG SIMPLE (fallback MySQL, sans dependances externes)
# ====================================================================

class SimpleRAG:
    """
    Fallback sans OpenAI/FAISS : recherche par mots-cles dans MySQL.
    Fonctionne toujours, meme sans cle API ni dependances optionnelles.
    """

    # Petites reponses contextuelles pour les cas courants
    FALLBACK_RESPONSE = (
        "Je suis desole, je n'ai pas trouve d'information specifique sur votre demande.\n\n"
        "Voici ce que je peux faire pour vous :\n"
        "- Refaites votre question avec des mots-cles comme : Fibre, ADSL, Box 5G, VPN, Cloud PBX, Pack Pro\n"
        "- Pour un devis ou une souscription : appelez le 1298\n"
        "- Pour une reclamation : 1280\n"
    )

    def run(self, query: str, history=None) -> dict:
        """Recherche par mots-cles dans MySQL."""
        # 1. Recherche dans les offres
        try:
            results = db_manager.search_knowledge(query)
            if results:
                offer = results[0]
                return {
                    "result": (
                        f"Voici ce que j'ai trouve :\n\n"
                        f"**{offer.get('title', '')}** ({offer.get('category', '')})\n\n"
                        f"{offer.get('description', '')[:400]}\n\n"
                        f"**Avantages :** {offer.get('advantages', '')[:200]}\n\n"
                        f"Pour plus d'infos : {offer.get('url', '')}\n"
                        f"Ou contactez le 1298."
                    ),
                    "source_documents": []
                }
        except Exception as e:
            print(f"[SimpleRAG] Erreur recherche offres : {e}")

        # 2. Recherche dans la FAQ
        try:
            faq_results = db_manager.search_faq(query)
            if faq_results:
                faq = faq_results[0]
                db_manager.increment_faq_views(faq['id'])
                return {
                    "result": f"💡 **{faq.get('question', '')}**\n\n{faq.get('answer', '')}",
                    "source_documents": []
                }
        except Exception:
            pass

        # 3. Aucun resultat
        return {"result": self.FALLBACK_RESPONSE, "source_documents": []}


# ====================================================================
# FACTORY : choisit automatiquement le meilleur systeme disponible
# ====================================================================

_rag_instance = None
_rag_lock = threading.Lock()


def get_rag_system():
    """
    Retourne le meilleur systeme RAG disponible.
    - AdvancedRAG si OpenAI + langchain + donnees en base
    - SimpleRAG sinon (recherche MySQL)
    """
    global _rag_instance

    if _rag_instance is not None:
        return _rag_instance

    with _rag_lock:
        if _rag_instance is not None:
            return _rag_instance

        # Tentative d'initialisation du RAG avance
        if GROQ_API_KEY and GROQ_API_KEY.strip():
            try:
                print("[RAG] Initialisation du RAG generatif Groq...")
                _rag_instance = AdvancedRAG(
                    api_key=GROQ_API_KEY,
                    model=GROQ_MODEL,
                    base_url="https://api.groq.com/openai/v1",
                    provider="Groq"
                )
                print("[RAG] Systeme RAG Groq initialise")
            except Exception as e:
                print(f"[RAG] Echec Groq ({e}), utilisation du fallback MySQL")
                _rag_instance = SimpleRAG()
        elif OPENAI_API_KEY and OPENAI_API_KEY.strip():
            try:
                print("[RAG] Initialisation du systeme RAG avance (OpenAI + FAISS)...")
                _rag_instance = AdvancedRAG(
                    api_key=OPENAI_API_KEY,
                    model=LLM_MODEL,
                    provider="OpenAI"
                )
                print("[RAG] ✅ Systeme RAG avance initialise")
            except Exception as e:
                print(f"[RAG] ⚠️ Echec RAG avance ({e}), utilisation du fallback MySQL")
                _rag_instance = SimpleRAG()
                print("[RAG] ✅ Systeme RAG simple (MySQL) initialise")
        else:
            print("[RAG] Pas de cle OPENAI_API_KEY, utilisation du RAG simple (MySQL)")
            _rag_instance = SimpleRAG()

    return _rag_instance


def reset_rag_system():
    """Reinitialise l'instance RAG (utile apres rechargement des donnees)."""
    global _rag_instance
    with _rag_lock:
        _rag_instance = None
