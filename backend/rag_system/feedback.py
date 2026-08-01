"""
Module de gestion du feedback pour le système RAG
Quality loop et analytics des retours utilisateurs
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta
from enum import Enum

class FeedbackType(Enum):
    """Types de feedback"""
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    STAR_RATING = "star_rating"
    TEXT_COMMENT = "text_comment"
    REPORT_ISSUE = "report_issue"

class FeedbackManager:
    """Gestionnaire de feedback et quality loop"""
    
    def __init__(self, db_manager):
        self.db_manager = db_manager
        self.logger = logging.getLogger(__name__)
    
    def submit_feedback(self, user_id: int, conversation_id: int, 
                       feedback_type: str, rating: int = None,
                       comment: str = None, metadata: Dict = None) -> bool:
        """Enregistre un feedback utilisateur"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    INSERT INTO feedback (
                        user_id, conversation_id, feedback_type, 
                        rating, comment, metadata, created_at
                    ) VALUES (%s, %s, %s, %s, %s, %s, NOW())
                """
                cursor.execute(query, (
                    user_id, conversation_id, feedback_type,
                    rating, comment, json.dumps(metadata) if metadata else None
                ))
                
                feedback_id = cursor.lastrowid
                self.logger.info(f"Feedback enregistré: ID {feedback_id}, type {feedback_type}")
                
                # Déclencher l'analyse si feedback négatif
                if feedback_type in ['thumbs_down', 'report_issue'] or (rating and rating < 3):
                    self._analyze_negative_feedback(feedback_id, conversation_id)
                
                return True
        
        except Exception as e:
            self.logger.error(f"Erreur enregistrement feedback: {e}")
            return False
    
    def get_feedback_analytics(self, days: int = 30) -> Dict[str, Any]:
        """Récupère les analytics de feedback"""
        try:
            with self.db_manager.get_cursor() as cursor:
                # Période
                start_date = datetime.now() - timedelta(days=days)
                
                # Feedback total
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total,
                        SUM(CASE WHEN category = 'helpful' THEN 1 ELSE 0 END) as thumbs_up,
                        SUM(CASE WHEN category != 'helpful' THEN 1 ELSE 0 END) as thumbs_down,
                        AVG(rating) as avg_rating,
                        COUNT(DISTINCT user_id) as unique_users
                    FROM message_feedback
                    WHERE created_at >= %s
                """, (start_date,))
                
                stats = cursor.fetchone()
                
                # Satisfaction rate
                total_feedback = stats['total'] or 0
                positive_feedback = stats['thumbs_up'] or 0
                satisfaction_rate = (positive_feedback / total_feedback * 100) if total_feedback > 0 else 0
                
                # Feedback par type
                cursor.execute("""
                    SELECT category AS feedback_type, COUNT(*) as count
                    FROM message_feedback
                    WHERE created_at >= %s
                    GROUP BY category
                """, (start_date,))
                
                by_type = {row['feedback_type']: row['count'] for row in cursor.fetchall()}
                
                # Tendance sur la période
                cursor.execute("""
                    SELECT 
                        DATE(created_at) as date,
                        COUNT(*) as count,
                        AVG(rating) as avg_rating
                    FROM message_feedback
                    WHERE created_at >= %s
                    GROUP BY DATE(created_at)
                    ORDER BY date ASC
                """, (start_date,))
                
                trend_data = [
                    {
                        'date': row['date'].isoformat(),
                        'count': row['count'],
                        'avg_rating': float(row['avg_rating']) if row['avg_rating'] else 0
                    }
                    for row in cursor.fetchall()
                ]
                
                return {
                    'period': days,
                    'total_feedback': total_feedback,
                    'thumbs_up': stats['thumbs_up'] or 0,
                    'thumbs_down': stats['thumbs_down'] or 0,
                    'average_rating': float(stats['avg_rating']) if stats['avg_rating'] else 0,
                    'unique_users': stats['unique_users'] or 0,
                    'satisfaction_rate': round(satisfaction_rate, 2),
                    'feedback_by_type': by_type,
                    'trend_data': trend_data
                }
        
        except Exception as e:
            self.logger.error(f"Erreur analytics feedback: {e}")
            return {}
    
    def get_quality_metrics(self) -> Dict[str, Any]:
        """Calcule les métriques de qualité"""
        try:
            analytics = self.get_feedback_analytics(days=30)
            
            # Calculer des métriques supplémentaires
            quality_metrics = {
                'response_quality': {
                    'score': self._calculate_quality_score(analytics),
                    'trend': self._calculate_quality_trend(analytics),
                    'benchmark': self._get_benchmark_score()
                },
                'user_satisfaction': {
                    'overall': analytics.get('satisfaction_rate', 0),
                    'by_user_type': self._get_satisfaction_by_user_type(),
                    'by_topic': self._get_satisfaction_by_topic()
                },
                'improvement_areas': self._identify_improvement_areas(analytics),
                'top_performing_responses': self._get_top_responses(),
                'needs_review': self._get_responses_needing_review()
            }
            
            return quality_metrics
        
        except Exception as e:
            self.logger.error(f"Erreur métriques qualité: {e}")
            return {}
    
    def _calculate_quality_score(self, analytics: Dict) -> float:
        """Calcule un score de qualité global"""
        try:
            satisfaction = analytics.get('satisfaction_rate', 0)
            avg_rating = analytics.get('average_rating', 0)
            
            # Score pondéré: satisfaction (60%) + rating (40%)
            quality_score = (satisfaction * 0.6) + (avg_rating * 20 * 0.4)
            
            return round(quality_score, 2)
        
        except Exception as e:
            self.logger.error(f"Erreur calcul score qualité: {e}")
            return 0.0
    
    def _calculate_quality_trend(self, analytics: Dict) -> str:
        """Calcule la tendance de qualité"""
        try:
            trend_data = analytics.get('trend_data', [])
            if len(trend_data) < 2:
                return 'stable'
            
            # Comparer première et dernière période
            first_avg = trend_data[0]['avg_rating']
            last_avg = trend_data[-1]['avg_rating']
            
            if last_avg > first_avg + 0.5:
                return 'improving'
            elif last_avg < first_avg - 0.5:
                return 'declining'
            else:
                return 'stable'
        
        except Exception as e:
            self.logger.error(f"Erreur calcul tendance: {e}")
            return 'stable'
    
    def _get_benchmark_score(self) -> float:
        """Retourne le score de référence"""
        return 75.0  # Objectif: 75% de satisfaction
    
    def _get_satisfaction_by_user_type(self) -> Dict[str, float]:
        """Calcule la satisfaction par type d'utilisateur"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    SELECT u.role, 
                           AVG(CASE WHEN f.rating IS NOT NULL THEN f.rating ELSE 
                                CASE WHEN f.feedback_type = 'thumbs_up' THEN 5 ELSE 2 END END) as avg_rating
                    FROM feedback f
                    JOIN users u ON f.user_id = u.id
                    GROUP BY u.role
                """
                cursor.execute(query)
                return {row['role']: float(row['avg_rating']) for row in cursor.fetchall()}
        
        except Exception as e:
            self.logger.error(f"Erreur satisfaction par type: {e}")
            return {}
    
    def _get_satisfaction_by_topic(self) -> Dict[str, float]:
        """Calcule la satisfaction par sujet"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    SELECT c.intent,
                           AVG(CASE WHEN f.rating IS NOT NULL THEN f.rating ELSE 
                                CASE WHEN f.feedback_type = 'thumbs_up' THEN 5 ELSE 2 END END) as avg_rating
                    FROM feedback f
                    JOIN conversations c ON f.conversation_id = c.id
                    GROUP BY c.intent
                """
                cursor.execute(query)
                return {row['intent']: float(row['avg_rating']) for row in cursor.fetchall()}
        
        except Exception as e:
            self.logger.error(f"Erreur satisfaction par sujet: {e}")
            return {}
    
    def _identify_improvement_areas(self, analytics: Dict) -> List[Dict[str, Any]]:
        """Identifie les zones d'amélioration"""
        improvement_areas = []
        
        # Feedback négatif élevé
        thumbs_down = analytics.get('thumbs_down', 0)
        total = analytics.get('total_feedback', 0)
        
        if total > 0 and (thumbs_down / total) > 0.2:
            improvement_areas.append({
                'area': 'negative_feedback_rate',
                'severity': 'high',
                'description': f'Taux de feedback négatif élevé: {thumbs_down/total*100:.1f}%'
            })
        
        # Rating moyen faible
        avg_rating = analytics.get('average_rating', 0)
        if avg_rating < 3.0:
            improvement_areas.append({
                'area': 'average_rating',
                'severity': 'medium',
                'description': f'Rating moyen faible: {avg_rating:.1f}/5'
            })
        
        return improvement_areas
    
    def _get_top_responses(self) -> List[Dict[str, Any]]:
        """Récupère les meilleures réponses"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    SELECT c.id, c.bot_response, c.intent, 
                           AVG(CASE WHEN f.rating IS NOT NULL THEN f.rating ELSE 
                                CASE WHEN f.feedback_type = 'thumbs_up' THEN 5 ELSE 2 END END) as avg_rating,
                           COUNT(f.id) as feedback_count
                    FROM conversations c
                    JOIN feedback f ON c.id = f.conversation_id
                    GROUP BY c.id
                    HAVING feedback_count >= 2
                    ORDER BY avg_rating DESC, feedback_count DESC
                    LIMIT 10
                """
                cursor.execute(query)
                return [
                    {
                        'conversation_id': row['id'],
                        'response': row['bot_response'][:200] + '...',
                        'intent': row['intent'],
                        'avg_rating': float(row['avg_rating']),
                        'feedback_count': row['feedback_count']
                    }
                    for row in cursor.fetchall()
                ]
        
        except Exception as e:
            self.logger.error(f"Erreur top réponses: {e}")
            return []
    
    def _get_responses_needing_review(self) -> List[Dict[str, Any]]:
        """Récupère les réponses nécessitant une revue"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    SELECT c.id, c.bot_response, c.intent, f.feedback_type, f.comment
                    FROM conversations c
                    JOIN feedback f ON c.id = f.conversation_id
                    WHERE f.feedback_type IN ('thumbs_down', 'report_issue')
                       OR (f.rating IS NOT NULL AND f.rating < 3)
                    ORDER BY f.created_at DESC
                    LIMIT 20
                """
                cursor.execute(query)
                return [
                    {
                        'conversation_id': row['id'],
                        'response': row['bot_response'][:200] + '...',
                        'intent': row['intent'],
                        'feedback_type': row['feedback_type'],
                        'comment': row['comment']
                    }
                    for row in cursor.fetchall()
                ]
        
        except Exception as e:
            self.logger.error(f"Erreur réponses à revoir: {e}")
            return []
    
    def _analyze_negative_feedback(self, feedback_id: int, conversation_id: int):
        """Analyse un feedback négatif pour identifier les patterns"""
        try:
            with self.db_manager.get_cursor() as cursor:
                # Récupérer les détails de la conversation
                cursor.execute("""
                    SELECT user_message, bot_response, intent, entities
                    FROM conversations
                    WHERE id = %s
                """, (conversation_id,))
                conversation = cursor.fetchone()
                
                if conversation:
                    # Analyser les patterns de feedback négatif
                    negative_patterns = self._identify_negative_patterns(conversation)
                    
                    # Enregistrer pour analyse ultérieure
                    self._store_pattern_analysis(feedback_id, negative_patterns)
        
        except Exception as e:
            self.logger.error(f"Erreur analyse feedback négatif: {e}")
    
    def _identify_negative_patterns(self, conversation: Dict) -> List[str]:
        """Identifie les patterns dans les feedbacks négatifs"""
        patterns = []
        
        # Réponse générique ou insuffisante
        response = conversation.get('bot_response', '')
        if len(response) < 50 or 'contactez' in response.lower():
            patterns.append('generic_response')
        
        # Mauvaise détection d'intention
        intent = conversation.get('intent', '')
        if intent == 'unknown' or intent == 'fallback':
            patterns.append('intent_detection_issue')
        
        return patterns
    
    def _store_pattern_analysis(self, feedback_id: int, patterns: List[str]):
        """Stocke l'analyse des patterns"""
        try:
            with self.db_manager.get_cursor() as cursor:
                query = """
                    UPDATE feedback
                    SET pattern_analysis = %s
                    WHERE id = %s
                """
                cursor.execute(query, (json.dumps(patterns), feedback_id))
        
        except Exception as e:
            self.logger.error(f"Erreur stockage patterns: {e}")
    
    def generate_quality_report(self, format: str = 'dict') -> Dict[str, Any]:
        """Génère un rapport de qualité complet"""
        report = {
            'generated_at': datetime.now().isoformat(),
            'analytics': self.get_feedback_analytics(),
            'quality_metrics': self.get_quality_metrics(),
            'recommendations': self._generate_recommendations()
        }
        
        return report
    
    def _generate_recommendations(self) -> List[str]:
        """Génère des recommandations d'amélioration"""
        recommendations = []
        
        quality_metrics = self.get_quality_metrics()
        improvement_areas = quality_metrics.get('improvement_areas', [])
        
        for area in improvement_areas:
            if area['area'] == 'negative_feedback_rate':
                recommendations.append("Analyser les feedbacks négatifs pour identifier les causes principales")
            elif area['area'] == 'average_rating':
                recommendations.append("Améliorer la précision des réponses et la pertinence du contenu")
        
        # Recommandations générales
        recommendations.extend([
            "Former le modèle avec les exemples de feedback",
            "Mettre à jour la base de connaissances avec les questions fréquemment posées",
            "Implémenter un système de détection d'ambiguïté"
        ])
        
        return recommendations
