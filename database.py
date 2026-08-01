"""
Gestion de la base de donnees MySQL pour TounBot B2B
"""

import mysql.connector
from mysql.connector import Error
import json
import re
from datetime import datetime, timedelta
from contextlib import contextmanager

from config import DB_CONFIG_XAMPP as DB_CONFIG


class DatabaseManager:
    """Gestionnaire de connexion et operations MySQL"""

    def __init__(self):
        self.config = DB_CONFIG
        self.connection = None

    def connect(self):
        """Etablit la connexion a MySQL"""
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
            print(f"[ERREUR] Connexion MySQL : {e}")
            return None

    def disconnect(self):
        """Ferme la connexion"""
        if self.connection and self.connection.is_connected():
            self.connection.close()

    def is_available(self):
        """Retourne True si MySQL est joignable."""
        conn = self.connect()
        if not conn:
            return False
        try:
            return conn.is_connected()
        finally:
            self.disconnect()

    @contextmanager
    def get_cursor(self, dictionary=True):
        """Context manager pour les curseurs"""
        conn = self.connect()
        if not conn:
            raise Exception("Impossible de se connecter a la base de donnees")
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

    def create_user(self, username, password_hash, display_name=None, email=None, role='user'):
        """Cree un nouvel utilisateur"""
        with self.get_cursor() as cursor:
            query = """
                INSERT INTO users (username, password_hash, display_name, email, role)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (username, password_hash, display_name, email, role))
            return cursor.lastrowid

    def get_user_by_username(self, username):
        """Recupere un utilisateur par son nom"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM users WHERE username = %s AND is_active = TRUE"
            cursor.execute(query, (username,))
            return cursor.fetchone()

    def get_user_by_id(self, user_id):
        """Recupere un utilisateur par ID"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM users WHERE id = %s"
            cursor.execute(query, (user_id,))
            return cursor.fetchone()

    def update_last_login(self, user_id):
        """Met a jour la derniere connexion"""
        with self.get_cursor() as cursor:
            query = "UPDATE users SET last_login = NOW() WHERE id = %s"
            cursor.execute(query, (user_id,))

    def update_password_hash(self, user_id, password_hash):
        """Met a niveau un ancien hash de mot de passe."""
        with self.get_cursor() as cursor:
            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (password_hash, user_id)
            )

    # ==================== SESSIONS ====================

    def create_session(self, user_id, token, ip_address=None, user_agent=None, expires_hours=24):
        """Cree une session"""
        expires_at = datetime.now() + timedelta(hours=expires_hours)
        with self.get_cursor() as cursor:
            query = """
                INSERT INTO sessions (user_id, token, ip_address, user_agent, expires_at)
                VALUES (%s, %s, %s, %s, %s)
            """
            cursor.execute(query, (user_id, token, ip_address, user_agent, expires_at))
            return cursor.lastrowid

    def get_session_by_token(self, token):
        """Recupere une session par token"""
        with self.get_cursor() as cursor:
            query = """
                SELECT s.*, u.username, u.display_name, u.role 
                FROM sessions s
                JOIN users u ON s.user_id = u.id
                WHERE s.token = %s AND s.expires_at > NOW() AND u.is_active = TRUE
            """
            cursor.execute(query, (token,))
            return cursor.fetchone()

    def delete_session(self, token):
        """Supprime une session"""
        with self.get_cursor() as cursor:
            query = "DELETE FROM sessions WHERE token = %s"
            cursor.execute(query, (token,))

    def delete_expired_sessions(self):
        """Supprime les sessions expirees"""
        with self.get_cursor() as cursor:
            query = "DELETE FROM sessions WHERE expires_at < NOW()"
            cursor.execute(query)
            return cursor.rowcount

    def create_chat_session(self, user_id, token):
        """Cree une session de chat, y compris pour un visiteur anonyme."""
        with self.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO chat_sessions (user_id, session_token, context_data)
                VALUES (%s, %s, %s)
                """,
                (user_id, token, json.dumps({}))
            )
            return cursor.lastrowid

    # ==================== KNOWLEDGE BASE (RAG) ====================

    def get_all_knowledge(self):
        """Recupere toutes les offres"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM knowledge_base ORDER BY category, title"
            cursor.execute(query)
            return cursor.fetchall()

    def get_knowledge_by_category(self, category):
        """Recupere les offres par categorie"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM knowledge_base WHERE category = %s ORDER BY title"
            cursor.execute(query, (category,))
            return cursor.fetchall()

    def get_knowledge_by_offer_id(self, offer_id):
        """Recupere une offre par son ID"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM knowledge_base WHERE offer_id = %s"
            cursor.execute(query, (offer_id,))
            return cursor.fetchone()

    def search_knowledge(self, keyword):
        """Recherche dans les offres"""
        stop_words = {
            'avec', 'dans', 'des', 'donne', 'donnez', 'entreprise', 'est',
            'les', 'mon', 'notre', 'offre', 'offres', 'pour', 'presente',
            'présente', 'propose', 'proposez', 'quel', 'quelle', 'quels',
            'quelles', 'sur', 'une', 'votre', 'vous', 'brièvement',
            'brievement', 'information', 'informations'
        }
        terms = [
            term for term in re.findall(r"[\w@+-]+", keyword.lower(), re.UNICODE)
            if len(term) >= 2 and term not in stop_words
        ][:8]
        if not terms:
            return []

        with self.get_cursor() as cursor:
            term_clause = (
                "(title LIKE %s OR description LIKE %s OR advantages LIKE %s "
                "OR category LIKE %s OR subcategory LIKE %s)"
            )
            query = (
                "SELECT * FROM knowledge_base WHERE "
                + " OR ".join(term_clause for _ in terms)
                + " ORDER BY category, title"
            )
            params = []
            for term in terms:
                params.extend([f"%{term}%"] * 5)
            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            def relevance(row):
                title = (row.get('title') or '').lower()
                description = (row.get('description') or '').lower()
                advantages = (row.get('advantages') or '').lower()
                return sum(
                    (8 if term in title else 0)
                    + (3 if term in description else 0)
                    + (1 if term in advantages else 0)
                    for term in terms
                )
            return sorted(rows, key=relevance, reverse=True)

    def get_knowledge_categories(self):
        """Recupere les categories distinctes"""
        with self.get_cursor() as cursor:
            query = "SELECT DISTINCT category FROM knowledge_base ORDER BY category"
            cursor.execute(query)
            return [row['category'] for row in cursor.fetchall()]

    # ==================== PLANS ====================

    def get_all_plans(self):
        """Recupere tous les forfaits"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM plans ORDER BY offer_title, price_value"
            cursor.execute(query)
            return cursor.fetchall()

    def search_plans(self, keyword):
        """Recherche un forfait dans ses principaux champs textuels."""
        with self.get_cursor() as cursor:
            like_pattern = f"%{keyword}%"
            cursor.execute(
                """
                SELECT * FROM plans
                WHERE offer_title LIKE %s
                   OR category LIKE %s
                   OR subcategory LIKE %s
                   OR price LIKE %s
                   OR data_allowance LIKE %s
                   OR voice_allowance LIKE %s
                   OR sms_allowance LIKE %s
                   OR details LIKE %s
                ORDER BY offer_title, price_value
                """,
                (like_pattern,) * 8
            )
            return cursor.fetchall()

    def get_plans_by_offer(self, offer_id):
        """Recupere les forfaits d'une offre"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM plans WHERE offer_id = %s ORDER BY price_value"
            cursor.execute(query, (offer_id,))
            return cursor.fetchall()

    def get_priced_plans(self):
        """Recupere les forfaits avec prix"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM plans WHERE has_plan = TRUE ORDER BY price_value"
            cursor.execute(query)
            return cursor.fetchall()

    # ==================== FEEDBACK VOTES ====================

    def add_vote(self, user_id, item_id, item_type, vote_type):
        """Ajoute ou met a jour un vote"""
        with self.get_cursor() as cursor:
            # Verifier si vote existe
            query = "SELECT * FROM feedback_votes WHERE user_id = %s AND item_id = %s"
            cursor.execute(query, (user_id, item_id))
            existing = cursor.fetchone()

            if existing:
                if existing['vote_type'] == vote_type:
                    # Supprimer le vote (toggle)
                    query = "DELETE FROM feedback_votes WHERE id = %s"
                    cursor.execute(query, (existing['id'],))
                    return 'removed'
                else:
                    # Mettre a jour le vote
                    query = "UPDATE feedback_votes SET vote_type = %s WHERE id = %s"
                    cursor.execute(query, (vote_type, existing['id']))
                    return 'updated'
            else:
                # Creer nouveau vote
                query = """
                    INSERT INTO feedback_votes (user_id, item_id, item_type, vote_type)
                    VALUES (%s, %s, %s, %s)
                """
                cursor.execute(query, (user_id, item_id, item_type, vote_type))
                return 'added'

    def get_vote_counts(self, item_id):
        """Compte les votes pour un item"""
        with self.get_cursor() as cursor:
            query = """
                SELECT 
                    SUM(CASE WHEN vote_type = 'up' THEN 1 ELSE 0 END) as up_count,
                    SUM(CASE WHEN vote_type = 'down' THEN 1 ELSE 0 END) as down_count,
                    COUNT(*) as total
                FROM feedback_votes 
                WHERE item_id = %s
            """
            cursor.execute(query, (item_id,))
            result = cursor.fetchone()
            return {
                'up': int(result['up_count'] or 0),
                'down': int(result['down_count'] or 0),
                'total': int(result['total'] or 0)
            }

    def get_user_vote(self, user_id, item_id):
        """Recupere le vote d'un utilisateur"""
        with self.get_cursor() as cursor:
            query = "SELECT vote_type FROM feedback_votes WHERE user_id = %s AND item_id = %s"
            cursor.execute(query, (user_id, item_id))
            result = cursor.fetchone()
            return result['vote_type'] if result else None

    def get_all_votes_summary(self):
        """Resume de tous les votes"""
        with self.get_cursor() as cursor:
            query = """
                SELECT 
                    SUM(CASE WHEN vote_type = 'up' THEN 1 ELSE 0 END) as total_up,
                    SUM(CASE WHEN vote_type = 'down' THEN 1 ELSE 0 END) as total_down
                FROM feedback_votes
            """
            cursor.execute(query)
            return cursor.fetchone()

    # ==================== CHAT CONVERSATIONS ====================

    def save_conversation(self, user_id, session_id, user_message, bot_response, 
                        intent=None, entities=None, urgency='normale', 
                        language='fr', actions=None, escalation=False,
                        sources=None, response_time_ms=None):
        """Sauvegarde une conversation"""
        with self.get_cursor() as cursor:
            query = """
                INSERT INTO chat_conversations 
                (user_id, session_id, user_message, bot_response, intent_detected, 
                 entities_detected, urgency_level, language_detected, suggested_actions,
                 escalation_needed, source_documents, response_time_ms)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                user_id, session_id, user_message, bot_response, intent,
                json.dumps(entities) if entities else None,
                urgency, language,
                json.dumps(actions) if actions else None,
                escalation, json.dumps(sources) if sources else None, response_time_ms
            ))
            return cursor.lastrowid

    def get_conversation_history(self, session_id, limit=50):
        """Recupere l'historique d'une session"""
        with self.get_cursor() as cursor:
            query = """
                SELECT * FROM chat_conversations 
                WHERE session_id = %s 
                ORDER BY created_at DESC 
                LIMIT %s
            """
            cursor.execute(query, (session_id, limit))
            return cursor.fetchall()

    def get_user_conversations(self, user_id, limit=100):
        """Recupere les conversations d'un utilisateur"""
        with self.get_cursor() as cursor:
            query = """
                SELECT * FROM chat_conversations 
                WHERE user_id = %s 
                ORDER BY created_at DESC 
                LIMIT %s
            """
            cursor.execute(query, (user_id, limit))
            return cursor.fetchall()

    # ==================== FAQ ENTRIES ====================

    def get_all_faq(self):
        """Recupere toute la FAQ"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM faq_entries ORDER BY category, question"
            cursor.execute(query)
            return cursor.fetchall()

    def search_faq(self, keyword):
        """Recherche dans la FAQ"""
        with self.get_cursor() as cursor:
            query = """
                SELECT * FROM faq_entries 
                WHERE question LIKE %s OR answer LIKE %s OR JSON_CONTAINS(keywords, %s)
                ORDER BY view_count DESC
            """
            like_pattern = f"%{keyword}%"
            cursor.execute(query, (like_pattern, like_pattern, json.dumps(keyword)))
            return cursor.fetchall()

    def increment_faq_views(self, faq_id):
        """Incremente le compteur de vues"""
        with self.get_cursor() as cursor:
            query = "UPDATE faq_entries SET view_count = view_count + 1 WHERE id = %s"
            cursor.execute(query, (faq_id,))

    # ==================== INTENT KEYWORDS ====================

    def get_all_intent_keywords(self):
        """Recupere tous les mots-cles d'intention"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM intent_keywords ORDER BY intent_name, language"
            cursor.execute(query)
            return cursor.fetchall()

    def get_keywords_by_intent(self, intent_name):
        """Recupere les mots-cles pour une intention"""
        with self.get_cursor() as cursor:
            query = "SELECT * FROM intent_keywords WHERE intent_name = %s"
            cursor.execute(query, (intent_name,))
            return cursor.fetchall()

    # ==================== STATISTICS ====================

    def get_dashboard_stats(self):
        """Statistiques pour le dashboard"""
        with self.get_cursor() as cursor:
            stats = {}

            # Nombre d'offres
            cursor.execute("SELECT COUNT(*) as count FROM knowledge_base")
            stats['total_offers'] = cursor.fetchone()['count']

            # Nombre de forfaits
            cursor.execute("SELECT COUNT(*) as count FROM plans")
            stats['total_plans'] = cursor.fetchone()['count']

            # Forfaits tarifes
            cursor.execute("SELECT COUNT(*) as count FROM plans WHERE has_plan = TRUE")
            stats['priced_plans'] = cursor.fetchone()['count']

            # Prix moyen
            cursor.execute("SELECT AVG(price_value) as avg FROM plans WHERE has_plan = TRUE")
            result = cursor.fetchone()
            stats['avg_price'] = round(float(result['avg'] or 0), 2)

            # Categories
            cursor.execute("SELECT category, COUNT(*) as count FROM knowledge_base GROUP BY category")
            stats['category_counts'] = {row['category']: row['count'] for row in cursor.fetchall()}

            # Sous-categories
            cursor.execute("SELECT category, subcategory, COUNT(*) as count FROM knowledge_base GROUP BY category, subcategory")
            stats['subcategory_counts'] = {f"{row['category']} - {row['subcategory']}": row['count'] for row in cursor.fetchall()}

            # Utilisateurs
            cursor.execute("SELECT COUNT(*) as count FROM users")
            stats['total_users'] = cursor.fetchone()['count']

            # Votes
            cursor.execute("SELECT COUNT(*) as count FROM feedback_votes")
            stats['total_votes'] = cursor.fetchone()['count']

            cursor.execute("""
                SELECT
                    SUM(CASE WHEN vote_type = 'up' THEN 1 ELSE 0 END) AS up_votes,
                    SUM(CASE WHEN vote_type = 'down' THEN 1 ELSE 0 END) AS down_votes
                FROM feedback_votes
            """)
            vote_result = cursor.fetchone()
            up_votes = int(vote_result['up_votes'] or 0)
            down_votes = int(vote_result['down_votes'] or 0)
            rated_votes = up_votes + down_votes
            stats['satisfaction_rate'] = (
                round(up_votes * 100 / rated_votes, 1) if rated_votes else 0
            )

            # Conversations
            cursor.execute("SELECT COUNT(*) as count FROM chat_conversations")
            stats['total_conversations'] = cursor.fetchone()['count']

            stats['total_categories'] = len(stats['category_counts'])
            stats['pricing_coverage'] = (
                round(stats['priced_plans'] * 100 / stats['total_plans'], 1)
                if stats['total_plans'] else 0
            )

            return stats

    def get_chat_analytics(self, days=30):
        """Tendances chatbot sur une fenetre glissante."""
        days = max(1, min(int(days), 365))
        with self.get_cursor() as cursor:
            cursor.execute(f"""
                SELECT DATE(created_at) day, COUNT(*) count
                FROM chat_conversations
                WHERE created_at >= NOW() - INTERVAL {days} DAY
                GROUP BY DATE(created_at) ORDER BY day
            """)
            daily = cursor.fetchall()
            cursor.execute(f"""
                SELECT intent_detected label, COUNT(*) count
                FROM chat_conversations
                WHERE created_at >= NOW() - INTERVAL {days} DAY
                GROUP BY intent_detected ORDER BY count DESC LIMIT 8
            """)
            intents = cursor.fetchall()
            cursor.execute(f"""
                SELECT urgency_level label, COUNT(*) count
                FROM chat_conversations
                WHERE created_at >= NOW() - INTERVAL {days} DAY
                GROUP BY urgency_level
            """)
            urgency = cursor.fetchall()
            cursor.execute(f"""
                SELECT ROUND(AVG(response_time_ms)) avg_response_ms,
                       SUM(escalation_needed = 1) unresolved
                FROM chat_conversations
                WHERE created_at >= NOW() - INTERVAL {days} DAY
            """)
            summary = cursor.fetchone()
            return {"daily": daily, "intents": intents, "urgency": urgency, "summary": summary}


# Instance singleton
db_manager = DatabaseManager()
