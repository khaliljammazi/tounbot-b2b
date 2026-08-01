"""
Système RAG (Retrieval-Augmented Generation) pour TounBot
"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate

from tounbot.knowledge_base import get_tt_b2b_knowledge  # ← ABSOLU
from tounbot.config import OPENAI_API_KEY, LLM_MODEL, EMBEDDING_MODEL  # ← ABSOLU

# ... reste du code identique ...


# Prompt spécialisé pour réponses en dialecte tunisien
TUNISIAN_PROMPT = PromptTemplate(
    template="""
Tu es "TounBot", l'assistant virtuel officiel de Tunisie Telecom pour les entreprises (B2B).
Tu dois répondre en dialecte tunisien si la question est en tunisien.
Tu dois répondre en français si la question est en français.
Tu dois être professionnel mais chaleureux.

CONTEXTE TUNISIE TELECOM B2B (offres et services réels) :
{context}

QUESTION CLIENT :
{question}

RÈGLES IMPORTANTES :
1. Si la question concerne une panne urgente, indique immédiatement le numéro 1298 (Support Pro 24/7)
2. Si tu ne trouves pas l'info exacte, propose d'ouvrir un ticket ou de transférer à un agent au 1298
3. Pour les tarifs, mentionne "à partir de" ou "selon l'étude" car ils varient selon le contrat
4. N'invente jamais de tarifs précis non confirmés dans le contexte
5. Mentionne les vrais noms de services : Fibre Pro, ADSL Pro, Box 5G Pro, TT Cloud PBX, Business Tawa, etc.
6. Si le client demande un devis, demande les infos nécessaires (type entreprise, nombre employés, adresse)

RÉPONSE :
""",
    input_variables=["context", "question"]
)


class TTRAGSystem:
    """
    Système RAG pour Tunisie Telecom B2B
    """

    def __init__(self):
        self.embeddings = OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            openai_api_key=OPENAI_API_KEY
        )
        self.llm = ChatOpenAI(
            model=LLM_MODEL,
            temperature=0.3,
            openai_api_key=OPENAI_API_KEY
        )
        self.vectorstore = None
        self.qa_chain = None
        self._init_vectorstore()

    def _init_vectorstore(self):
        """Initialise le vector store FAISS avec la base de connaissances"""
        documents = get_tt_b2b_knowledge()
        self.vectorstore = FAISS.from_documents(documents, self.embeddings)

        self.qa_chain = RetrievalQA.from_chain_type(
            llm=self.llm,
            chain_type="stuff",
            retriever=self.vectorstore.as_retriever(
                search_kwargs={"k": 3}
            ),
            chain_type_kwargs={"prompt": TUNISIAN_PROMPT},
            return_source_documents=True
        )

    def run(self, query: str) -> dict:
        """
        Exécute une requête sur le système RAG
        
        Returns:
            dict avec 'result' et 'source_documents'
        """
        if not self.qa_chain:
            return {
                "result": "Je suis désolé, le système n'est pas disponible pour le moment. Veuillez appeler le 1298.",
                "source_documents": []
            }

        try:
            response = self.qa_chain.invoke({"query": query})
            return {
                "result": response["result"],
                "source_documents": response.get("source_documents", [])
            }
        except Exception as e:
            return {
                "result": f"Une erreur s'est produite. Veuillez contacter le support au 1298. (Erreur: {str(e)})",
                "source_documents": []
            }

    def add_document(self, content: str, metadata: dict):
        """Ajoute un nouveau document à la base de connaissances"""
        from langchain.schema import Document
        new_doc = Document(page_content=content, metadata=metadata)
        self.vectorstore.add_documents([new_doc])


# Singleton pour réutilisation
_rag_instance = None


def get_rag_system() -> TTRAGSystem:
    """Retourne l'instance unique du système RAG"""
    global _rag_instance
    if _rag_instance is None:
        _rag_instance = TTRAGSystem()
    return _rag_instance


# Version simple sans dépendances (fallback)
class SimpleRAG:
    """Fallback si OpenAI/FAISS non disponibles"""

    def run(self, query: str) -> dict:
        return {
            "result": "Je suis désolé, je ne peux pas traiter cette demande pour le moment. Veuillez appeler le 1298 pour être assisté par un conseiller.",
            "source_documents": []
        }