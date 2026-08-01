"""
Module d'ingestion des données pour le système RAG
Supporte les sources: fichiers, URLs, base de données, web scraping
"""

import json
import csv
import logging
from typing import List, Dict, Any
from pathlib import Path

class DataIngestion:
    """Gestionnaire d'ingestion de données multi-sources"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.sources = []
        
    def ingest_from_json(self, file_path: str) -> List[Dict[str, Any]]:
        """Ingeste des données depuis un fichier JSON"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.logger.info(f"Ingestion JSON réussie: {file_path}")
            return data if isinstance(data, list) else [data]
        except Exception as e:
            self.logger.error(f"Erreur ingestion JSON: {e}")
            return []
    
    def ingest_from_csv(self, file_path: str) -> List[Dict[str, Any]]:
        """Ingeste des données depuis un fichier CSV"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                data = [dict(row) for row in reader]
            self.logger.info(f"Ingestion CSV réussie: {file_path}")
            return data
        except Exception as e:
            self.logger.error(f"Erreur ingestion CSV: {e}")
            return []
    
    def ingest_from_database(self, query: str, db_connection) -> List[Dict[str, Any]]:
        """Ingeste des données depuis une base de données MySQL"""
        try:
            cursor = db_connection.cursor(dictionary=True)
            cursor.execute(query)
            data = cursor.fetchall()
            cursor.close()
            self.logger.info(f"Ingestion DB réussie: {len(data)} enregistrements")
            return data
        except Exception as e:
            self.logger.error(f"Erreur ingestion DB: {e}")
            return []
    
    def ingest_from_url(self, url: str) -> Dict[str, Any]:
        """Ingeste des données depuis une URL (API ou webpage)"""
        try:
            import requests
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            content_type = response.headers.get('content-type', '')
            if 'application/json' in content_type:
                return response.json()
            else:
                return {'content': response.text, 'url': url}
        except Exception as e:
            self.logger.error(f"Erreur ingestion URL: {e}")
            return {}
    
    def process_tt_offers(self, json_data: List[Dict]) -> List[Dict[str, Any]]:
        """Traite spécifiquement les offres Tunisie Telecom"""
        processed = []
        for offer in json_data:
            processed_offer = {
                'id': offer.get('id'),
                'title': offer.get('title', ''),
                'category': offer.get('category', ''),
                'subcategory': offer.get('subcategory', ''),
                'description': offer.get('description', ''),
                'advantages': offer.get('advantages', ''),
                'price': offer.get('price', ''),
                'url': offer.get('url', ''),
                'source': 'tunisietelecom.tn',
                'metadata': {
                    'scraped_at': offer.get('scraped_at'),
                    'language': offer.get('language', 'ar')
                }
            }
            processed.append(processed_offer)
        self.logger.info(f"Traitement offres TT: {len(processed)} offres")
        return processed
    
    def validate_document(self, doc: Dict[str, Any]) -> bool:
        """Valide qu'un document contient les champs requis"""
        required_fields = ['title', 'description']
        return all(field in doc and doc[field] for field in required_fields)
    
    def deduplicate(self, documents: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Élimine les doublons basés sur l'URL ou le titre"""
        seen = set()
        unique = []
        for doc in documents:
            key = doc.get('url') or doc.get('title')
            if key and key not in seen:
                seen.add(key)
                unique.append(doc)
        self.logger.info(f"Déduplication: {len(documents)} -> {len(unique)} documents")
        return unique