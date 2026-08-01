"""
Module de génération d'embeddings pour le système RAG
Supporte plusieurs providers: OpenAI, HuggingFace, Sentence-Transformers (local)
"""

import logging
from typing import List, Dict, Any, Optional
import numpy as np

class EmbeddingGenerator:
    """Gestionnaire de génération d'embeddings multi-providers"""
    
    def __init__(self, provider: str = 'openai', model: str = None, api_key: str = None):
        self.provider = provider
        self.model = model
        self.api_key = api_key
        self.logger = logging.getLogger(__name__)
        self._initialize_provider()
    
    def _initialize_provider(self):
        """Initialise le provider d'embeddings"""
        try:
            if self.provider == 'openai':
                import openai
                self.client = openai.Client(api_key=self.api_key)
                self.model = self.model or 'text-embedding-3-small'
                self.logger.info(f"Provider OpenAI initialisé: {self.model}")
            
            elif self.provider == 'huggingface':
                from sentence_transformers import SentenceTransformer
                self.model = self.model or 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
                self.client = SentenceTransformer(self.model)
                self.logger.info(f"Provider HuggingFace initialisé: {self.model}")
            
            elif self.provider == 'cohere':
                import cohere
                self.client = cohere.Client(api_key=self.api_key)
                self.model = self.model or 'embed-multilingual-v3.0'
                self.logger.info(f"Provider Cohere initialisé: {self.model}")
            
            else:
                self.logger.warning(f"Provider inconnu: {self.provider}, utilisation du fallback")
                self.provider = 'fallback'
        
        except Exception as e:
            self.logger.error(f"Erreur initialisation provider {self.provider}: {e}")
            self.provider = 'fallback'
    
    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Génère des embeddings pour une liste de textes"""
        if self.provider == 'fallback':
            return self._generate_fallback_embeddings(texts)
        
        try:
            if self.provider == 'openai':
                return self._generate_openai_embeddings(texts)
            elif self.provider == 'huggingface':
                return self._generate_huggingface_embeddings(texts)
            elif self.provider == 'cohere':
                return self._generate_cohere_embeddings(texts)
        except Exception as e:
            self.logger.error(f"Erreur génération embeddings: {e}")
            return self._generate_fallback_embeddings(texts)
    
    def generate_single_embedding(self, text: str) -> List[float]:
        """Génère un embedding pour un seul texte"""
        embeddings = self.generate_embeddings([text])
        return embeddings[0] if embeddings else []
    
    def _generate_openai_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Génère des embeddings avec OpenAI"""
        response = self.client.embeddings.create(
            model=self.model,
            input=texts
        )
        return [item.embedding for item in response.data]
    
    def _generate_huggingface_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Génère des embeddings avec Sentence-Transformers"""
        embeddings = self.client.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()
    
    def _generate_cohere_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Génère des embeddings avec Cohere"""
        response = self.client.embed(
            texts=texts,
            model=self.model,
            input_type='search_document'
        )
        return response.embeddings
    
    def _generate_fallback_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Génération d'embeddings de secours (hash-based)"""
        import hashlib
        
        def text_to_hash_embedding(text: str) -> List[float]:
            hash_obj = hashlib.md5(text.encode())
            hash_bytes = hash_obj.digest()
            return [byte / 255.0 for byte in hash_bytes]
        
        self.logger.warning("Utilisation d'embeddings fallback (non-optimal)")
        return [text_to_hash_embedding(text) for text in texts]
    
    def calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """Calcule la similarité cosinus entre deux embeddings"""
        try:
            vec1 = np.array(embedding1)
            vec2 = np.array(embedding2)
            
            if np.linalg.norm(vec1) == 0 or np.linalg.norm(vec2) == 0:
                return 0.0
            
            similarity = np.dot(vec1, vec2) / (np.linalg.norm(vec1) * np.linalg.norm(vec2))
            return float(similarity)
        except Exception as e:
            self.logger.error(f"Erreur calcul similarité: {e}")
            return 0.0
    
    def find_similar_chunks(self, query_embedding: List[float], 
                          chunk_embeddings: List[Dict[str, Any]], 
                          top_k: int = 5) -> List[Dict[str, Any]]:
        """Trouve les chunks les plus similaires à la query"""
        similarities = []
        
        for chunk in chunk_embeddings:
            similarity = self.calculate_similarity(query_embedding, chunk['embedding'])
            similarities.append({
                **chunk,
                'similarity': similarity
            })
        
        # Trier par similarité décroissante
        similarities.sort(key=lambda x: x['similarity'], reverse=True)
        
        return similarities[:top_k]
    
    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Génère des embeddings pour tous les chunks"""
        texts = [chunk['content'] for chunk in chunks]
        embeddings = self.generate_embeddings(texts)
        
        for chunk, embedding in zip(chunks, embeddings):
            chunk['embedding'] = embedding
            chunk['embedding_length'] = len(embedding)
        
        self.logger.info(f"Embeddings générés pour {len(chunks)} chunks")
        return chunks