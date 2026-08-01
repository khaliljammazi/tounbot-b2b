"""
Module de retrieval (récupération) pour le système RAG
Supporte plusieurs stratégies: vectoriel, hybride, reranking
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

class DocumentRetriever:
    """Gestionnaire de récupération de documents"""
    
    def __init__(self, storage_type: str = 'mysql', db_manager=None):
        self.storage_type = storage_type
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
        self.cache = {}
        self.cache_ttl = 3600  # 1 heure
    
    def retrieve(self, query: str, top_k: int = 5, 
                filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """Récupère les documents les plus pertinents pour une query"""
        
        # Vérifier le cache
        cache_key = f"{query}_{top_k}_{str(filters)}"
        if cache_key in self.cache:
            cached_result, cached_time = self.cache[cache_key]
            if (datetime.now() - cached_time).seconds < self.cache_ttl:
                self.logger.debug(f"Cache hit pour: {query}")
                return cached_result
        
        # Récupération selon le type de storage
        if self.storage_type == 'mysql':
            results = self._retrieve_from_mysql(query, top_k, filters)
        elif self.storage_type == 'vector_store':
            results = self._retrieve_from_vector_store(query, top_k, filters)
        else:
            results = self._retrieve_hybrid(query, top_k, filters)
        
        # Mise en cache
        self.cache[cache_key] = (results, datetime.now())
        
        return results
    
    def _retrieve_from_mysql(self, query: str, top_k: int, 
                            filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Récupération basique depuis MySQL (recherche par mots-clés)"""
        try:
            # Construction de la query SQL
            where_clauses = ["MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE)"]
            params = [query]
            
            if filters:
                if filters.get('category'):
                    where_clauses.append("category = %s")
                    params.append(filters['category'])
                if filters.get('subcategory'):
                    where_clauses.append("subcategory = %s")
                    params.append(filters['subcategory'])
            
            sql_query = f"""
                SELECT id, title, category, subcategory, description,
                       advantages, url, created_at,
                       MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE) AS relevance
                FROM knowledge_base
                WHERE {' AND '.join(where_clauses)}
                ORDER BY relevance DESC, updated_at DESC
                LIMIT %s
            """
            params = [query, *params, min(max(top_k * 2, 1), 50)]
            
            with self.db_manager.get_cursor() as cursor:
                cursor.execute(sql_query, params)
                results = cursor.fetchall()
            
            # Reranking basique
            reranked = self._rerank_by_relevance(query, results)
            
            self.logger.info(f"Récupération MySQL: {len(reranked)} résultats pour '{query}'")
            return reranked[:top_k]
        
        except Exception as e:
            self.logger.error(f"Erreur récupération MySQL: {e}")
            return []
    
    def _retrieve_from_vector_store(self, query: str, top_k: int, 
                                   filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Récupération vectorielle depuis FAISS ou autre vector store"""
        try:
            from .embeddings import EmbeddingGenerator
            
            # Génération de l'embedding de la query
            embedding_gen = EmbeddingGenerator(
                provider='openai',
                api_key=self._get_api_key()
            )
            query_embedding = embedding_gen.generate_single_embedding(query)
            
            # Recherche vectorielle (à implémenter avec votre vector store)
            # Pour l'instant, fallback sur MySQL
            return self._retrieve_from_mysql(query, top_k, filters)
        
        except Exception as e:
            self.logger.error(f"Erreur récupération vectorielle: {e}")
            return self._retrieve_from_mysql(query, top_k, filters)
    
    def _retrieve_hybrid(self, query: str, top_k: int, 
                        filters: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Récupération hybride combinant vectoriel et lexical"""
        try:
            # Récupération vectorielle
            vector_results = self._retrieve_from_vector_store(query, top_k * 2, filters)
            
            # Récupération lexicale
            lexical_results = self._retrieve_from_mysql(query, top_k * 2, filters)
            
            # Fusion et deduplication
            combined = self._merge_and_deduplicate(vector_results, lexical_results)
            
            # Reranking
            reranked = self._rerank_combined(query, combined)
            
            return reranked[:top_k]
        
        except Exception as e:
            self.logger.error(f"Erreur récupération hybride: {e}")
            return self._retrieve_from_mysql(query, top_k, filters)
    
    def _rerank_by_relevance(self, query: str, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rerank les documents par pertinence"""
        scored = []
        
        query_lower = query.lower()
        query_terms = set(query_lower.split())
        
        for doc in documents:
            score = 0.0
            
            # Score basique basé sur la présence des termes de la query
            for field in ['title', 'description', 'advantages']:
                field_value = str(doc.get(field, '')).lower()
                
                # Termes exacts
                for term in query_terms:
                    if term in field_value:
                        score += 0.1
                
                # Phrases exactes
                if query_lower in field_value:
                    score += 0.3
            
            # Bonus pour les correspondances dans le titre
            title = str(doc.get('title', '')).lower()
            if any(term in title for term in query_terms):
                score += 0.2
            
            scored.append({
                **doc,
                'relevance_score': score
            })
        
        scored.sort(key=lambda x: x['relevance_score'], reverse=True)
        return scored
    
    def _merge_and_deduplicate(self, vector_results: List[Dict[str, Any]], 
                              lexical_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Fusionne et déduplique les résultats"""
        seen_ids = set()
        merged = []
        
        for result in vector_results + lexical_results:
            doc_id = result.get('id')
            if doc_id and doc_id not in seen_ids:
                seen_ids.add(doc_id)
                merged.append(result)
        
        return merged
    
    def _rerank_combined(self, query: str, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rerank les résultats combinés"""
        # Implémentation avancée possible avec cross-encoder
        return self._rerank_by_relevance(query, documents)
    
    def _get_api_key(self) -> Optional[str]:
        """Récupère la clé API depuis les variables d'environnement"""
        import os
        return os.getenv('OPENAI_API_KEY')
    
    def search_similar_questions(self, question: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Cherche des questions similaires dans les FAQs"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    SELECT id, question, answer, category
                    FROM faq_entries
                    WHERE MATCH(question, answer) AGAINST(%s IN NATURAL LANGUAGE MODE)
                    ORDER BY MATCH(question, answer) AGAINST(%s IN NATURAL LANGUAGE MODE) DESC
                    LIMIT %s
                """
                cursor.execute(query, (question, question, limit))
                results = cursor.fetchall()
            
            self.logger.info(f"Recherche FAQ: {len(results)} résultats")
            return results
        
        except Exception as e:
            self.logger.error(f"Erreur recherche FAQ: {e}")
            return []
    
    def get_context_for_rag(self, query: str, max_context_length: int = 3000) -> str:
        """Prépare le contexte pour le RAG"""
        # Récupérer les documents pertinents
        documents = self.retrieve(query, top_k=5)
        similar_faqs = self.search_similar_questions(query, limit=3)
        
        context_parts = []
        current_length = 0
        
        # Ajouter les documents
        for doc in documents:
            doc_context = self._format_document_context(doc)
            if current_length + len(doc_context) > max_context_length:
                break
            context_parts.append(doc_context)
            current_length += len(doc_context)
        
        # Ajouter les FAQs si de la place
        for faq in similar_faqs:
            faq_context = f"FAQ: {faq['question']}\nRéponse: {faq['answer']}"
            if current_length + len(faq_context) > max_context_length:
                break
            context_parts.append(faq_context)
            current_length += len(faq_context)
        
        return '\n\n---\n\n'.join(context_parts)
    
    def _format_document_context(self, doc: Dict[str, Any]) -> str:
        """Formate un document pour le contexte"""
        parts = []
        if doc.get('title'):
            parts.append(f"OFFRE: {doc['title']}")
        if doc.get('category'):
            parts.append(f"Catégorie: {doc['category']}")
        if doc.get('subcategory'):
            parts.append(f"Sous-catégorie: {doc['subcategory']}")
        if doc.get('description'):
            parts.append(f"Description: {doc['description']}")
        if doc.get('advantages'):
            parts.append(f"Avantages: {doc['advantages']}")
        if doc.get('url'):
            parts.append(f"URL: {doc['url']}")
        
        return '\n'.join(parts)
    
    def clear_cache(self):
        """Vide le cache"""
        self.cache.clear()
        self.logger.info("Cache vidé")
