"""
Base de données MySQL migrée vers le nouveau backend
"""

import mysql.connector
from mysql.connector import Error
import json
from datetime import datetime
from contextlib import contextmanager
from typing import List, Dict, Any, Optional

class DatabaseManager:
    """Gestionnaire de connexion et opérations MySQL"""
    
    def __init__(self, config: dict = None):
        from .config import DB_CONFIG
        self.config = config or DB_CONFIG
        self.connection = None
        self.logger = self._setup_logger()
    
    def _setup_logger(self):
        """Configure le logger"""
        import logging
        logger = logging.getLogger(__name__)
        return logger
    
    def connect(self):
        """Établit la connexion à MySQL"""
        try:
            self.connection = mysql.connector.connect(
                host=self.config['host'],
                port=self.config['port'],
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                charset=self.config['charset'],
                use_unicode=True
            )
            return self.connection
        except Error as e:
            self.logger.error(f"Erreur connexion MySQL: {e}")
            return None
    
    def disconnect(self):
        """Ferme la connexion"""
        if self.connection and self.connection.is_connected():
            self.connection.close()
    
    def is_available(self) -> bool:
        """Vérifie si MySQL est disponible"""
        conn = self.connect()
        if not conn:
            return False
        try:
            return conn.is_connected()
        finally:
            self.disconnect()
    
    @contextmanager
    def get_cursor(self, dictionary: bool = True):
        """Context manager pour les curseurs"""
        conn = self.connect()
        if not conn:
            raise Exception("Impossible de se connecter à la base de données")
        cursor = conn.cursor(dictionary=dictionary)
        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            cursor.close()
            self.disconnect()
    
    # ==================== USERS ====================
    
    def create_user(self, username: str, password_hash: str, 
                   display_name: str = None, email: str = None, 
                   role: str = 'user') -> Optional[int]:
        """Crée un nouvel utilisateur"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    INSERT INTO users (username, password_hash, display_name, email, role)
                    VALUES (%s, %s, %s, %s, %s)
                """
                cursor.execute(query, (username, password_hash, display_name, email, role))
                return cursor.lastrowid
        except Exception as e:
            self.logger.error(f"Erreur création utilisateur: {e}")
            return None
    
    def get_user_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """Récupère un utilisateur par son nom"""
        try:
            with self.get_cursor() as cursor:
                query = "SELECT * FROM users WHERE username = %s AND is_active = TRUE"
                cursor.execute(query, (username,))
                return cursor.fetchone()
        except Exception as e:
            self.logger.error(f"Erreur récupération utilisateur: {e}")
            return None
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Récupère un utilisateur par ID"""
        try:
            with self.get_cursor() as cursor:
                query = "SELECT * FROM users WHERE id = %s"
                cursor.execute(query, (user_id,))
                return cursor.fetchone()
        except Exception as e:
            self.logger.error(f"Erreur récupération utilisateur par ID: {e}")
            return None
    
    def update_last_login(self, user_id: int) -> bool:
        """Met à jour la dernière connexion"""
        try:
            with self.get_cursor() as cursor:
                query = "UPDATE users SET last_login = NOW() WHERE id = %s"
                cursor.execute(query, (user_id,))
                return True
        except Exception as e:
            self.logger.error(f"Erreur update last login: {e}")
            return False
    
    def get_all_users(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Récupère tous les utilisateurs"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    SELECT id, username, display_name, email, role, 
                           created_at, last_login, is_active
                    FROM users
                    ORDER BY created_at DESC
                    LIMIT %s
                """
                cursor.execute(query, (limit,))
                return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"Erreur récupération utilisateurs: {e}")
            return []
    
    # ==================== CONVERSATIONS ====================
    
    def create_conversation(self, user_id: int, session_id: str = None) -> Optional[int]:
        """Crée une nouvelle conversation"""
        try:
            import uuid
            session_id = session_id or str(uuid.uuid4())
            
            with self.get_cursor() as cursor:
                query = """
                    INSERT INTO conversations (user_id, session_id, started_at)
                    VALUES (%s, %s, NOW())
                """
                cursor.execute(query, (user_id, session_id))
                return cursor.lastrowid
        except Exception as e:
            self.logger.error(f"Erreur création conversation: {e}")
            return None
    
    def save_conversation_message(self, conversation_id: int, role: str, 
                                 content: str, metadata: Dict = None) -> Optional[int]:
        """Sauvegarde un message de conversation"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    INSERT INTO conversation_messages (conversation_id, role, content, metadata, created_at)
                    VALUES (%s, %s, %s, %s, NOW())
                """
                cursor.execute(query, (conversation_id, role, content, json.dumps(metadata) if metadata else None))
                return cursor.lastrowid
        except Exception as e:
            self.logger.error(f"Erreur sauvegarde message: {e}")
            return None

    def update_conversation_summary(
        self, conversation_id: int, user_message: str, bot_response: str,
        intent: str, entities: Dict, urgency: str
    ) -> bool:
        """Met à jour les champs synthétiques utilisés par les analytics."""
        try:
            with self.get_cursor() as cursor:
                cursor.execute(
                    """
                    UPDATE conversations
                    SET user_message = %s, bot_response = %s, intent = %s,
                        entities = %s, urgency = %s
                    WHERE id = %s
                    """,
                    (
                        user_message, bot_response, intent,
                        json.dumps(entities) if entities else None,
                        urgency, conversation_id,
                    ),
                )
                return cursor.rowcount == 1
        except Exception as e:
            self.logger.error(f"Erreur mise à jour conversation: {e}")
            return False
    
    def get_conversation_history(self, conversation_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        """Récupère l'historique de conversation"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    SELECT role, content, metadata, created_at
                    FROM conversation_messages
                    WHERE conversation_id = %s
                    ORDER BY created_at ASC
                    LIMIT %s
                """
                cursor.execute(query, (conversation_id, limit))
                return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"Erreur récupération historique: {e}")
            return []
    
    def conversation_belongs_to_user(self, conversation_id: int, user_id: int) -> bool:
        """Vérifie qu'une conversation appartient à l'utilisateur courant."""
        try:
            with self.get_cursor() as cursor:
                cursor.execute(
                    "SELECT 1 FROM conversations WHERE id = %s AND user_id = %s",
                    (conversation_id, user_id),
                )
                return cursor.fetchone() is not None
        except Exception as e:
            self.logger.error(f"Erreur vérification conversation: {e}")
            return False

    def get_user_conversations(self, user_id: int, limit: int = 20) -> List[Dict[str, Any]]:
        """Récupère les conversations d'un utilisateur"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    SELECT c.id, c.session_id, c.started_at, 
                           COUNT(cm.id) as message_count,
                           MAX(cm.created_at) as last_message_at
                    FROM conversations c
                    LEFT JOIN conversation_messages cm ON c.id = cm.conversation_id
                    WHERE c.user_id = %s
                    GROUP BY c.id
                    ORDER BY c.started_at DESC
                    LIMIT %s
                """
                cursor.execute(query, (user_id, limit))
                return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"Erreur récupération conversations: {e}")
            return []
    
    # ==================== KNOWLEDGE BASE ====================
    
    def search_knowledge(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Recherche dans la base de connaissances"""
        try:
            with self.get_cursor() as cursor:
                sql_query = """
                    SELECT id, title, category, subcategory, description,
                           advantages, url, created_at,
                           MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE) AS relevance
                    FROM knowledge_base
                    WHERE MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE)
                    ORDER BY relevance DESC, updated_at DESC
                    LIMIT %s
                """
                cursor.execute(sql_query, (query, query, limit))
                return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"Erreur recherche connaissance: {e}")
            return []
    
    def get_knowledge_categories(self) -> List[Dict[str, Any]]:
        """Récupère les catégories de la base de connaissances"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    SELECT category, COUNT(*) as count,
                           GROUP_CONCAT(DISTINCT subcategory) as subcategories
                    FROM knowledge_base
                    GROUP BY category
                    ORDER BY count DESC
                """
                cursor.execute(query)
                return cursor.fetchall()
        except Exception as e:
            self.logger.error(f"Erreur récupération catégories: {e}")
            return []
    
    # ==================== FEEDBACK ====================
    
    def submit_feedback(self, user_id: int, conversation_id: int, 
                       feedback_type: str, rating: int = None,
                       comment: str = None, metadata: Dict = None) -> bool:
        """Enregistre un feedback"""
        try:
            with self.get_cursor() as cursor:
                query = """
                    INSERT INTO feedback (user_id, conversation_id, feedback_type, 
                                         rating, comment, metadata, created_at)
                    VALUES (%s, %s, %s, %s, %s, %s, NOW())
                """
                cursor.execute(query, (
                    user_id, conversation_id, feedback_type,
                    rating, comment, json.dumps(metadata) if metadata else None
                ))
                return True
        except Exception as e:
            self.logger.error(f"Erreur enregistrement feedback: {e}")
            return False
    
    def get_feedback_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Récupère les analytics de feedback"""
        try:
            from datetime import timedelta
            start_date = datetime.now() - timedelta(days=days)
            
            with self.get_cursor() as cursor:
                query = """
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN feedback_type = 'thumbs_up' THEN 1 ELSE 0 END) as thumbs_up,
                        SUM(CASE WHEN feedback_type = 'thumbs_down' THEN 1 ELSE 0 END) as thumbs_down,
                        AVG(rating) as avg_rating,
                        COUNT(DISTINCT user_id) as unique_users
                    FROM feedback
                    WHERE created_at >= %s
                """
                cursor.execute(query, (start_date,))
                stats = cursor.fetchone()
                
                return {
                    'total_feedback': stats['total'] or 0,
                    'thumbs_up': stats['thumbs_up'] or 0,
                    'thumbs_down': stats['thumbs_down'] or 0,
                    'average_rating': float(stats['avg_rating']) if stats['avg_rating'] else 0,
                    'unique_users': stats['unique_users'] or 0
                }
        except Exception as e:
            self.logger.error(f"Erreur analytics feedback: {e}")
            return {}
    
    # ==================== ADMIN STATS ====================
    
    def get_admin_statistics(self) -> Dict[str, Any]:
        """Récupère les statistiques admin"""
        try:
            with self.get_cursor() as cursor:
                stats = {}
                
                # Utilisateurs
                cursor.execute("SELECT COUNT(*) as count FROM users WHERE is_active = TRUE")
                stats['active_users'] = cursor.fetchone()['count']
                
                # Conversations
                cursor.execute("SELECT COUNT(*) as count FROM conversations WHERE DATE(started_at) = CURDATE()")
                stats['today_conversations'] = cursor.fetchone()['count']
                
                # Messages
                cursor.execute("SELECT COUNT(*) as count FROM conversation_messages WHERE DATE(created_at) = CURDATE()")
                stats['today_messages'] = cursor.fetchone()['count']
                
                # Feedback
                cursor.execute("SELECT AVG(rating) as avg_rating FROM feedback WHERE created_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)")
                result = cursor.fetchone()
                stats['avg_rating_30d'] = float(result['avg_rating']) if result['avg_rating'] else 0
                
                return stats
        except Exception as e:
            self.logger.error(f"Erreur stats admin: {e}")
            return {}
    
    # ==================== HEALTH CHECK ====================
    
    def health_check(self) -> Dict[str, Any]:
        """Vérifie la santé de la base de données"""
        try:
            with self.get_cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
                return {
                    'status': 'healthy',
                    'database': 'connected',
                    'latency_ms': 0
                }
        except Exception as e:
            return {
                'status': 'unhealthy',
                'database': 'disconnected',
                'error': str(e)
            }
