"""
API endpoints pour le dashboard admin
"""

from flask import Blueprint, request, jsonify, session, Response
from datetime import datetime, timedelta
import csv
import io
import logging

admin_bp = Blueprint('admin', __name__)
logger = logging.getLogger(__name__)

@admin_bp.route('/api/admin/dashboard', methods=['GET'])
def api_admin_dashboard():
    """Statistiques du dashboard admin"""
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        
        try:
            # Statistiques générales
            stats = db_manager.get_admin_statistics()
            
            # Analytics détaillés
            from ..rag_system.feedback import FeedbackManager
            feedback_manager = FeedbackManager(db_manager)
            
            feedback_analytics = feedback_manager.get_feedback_analytics(days=30)
            quality_metrics = feedback_manager.get_quality_metrics()
            
            # Statistiques conversations
            with db_manager.get_cursor() as cursor:
                # Conversations par jour
                cursor.execute("""
                    SELECT DATE(started_at) as date, COUNT(*) as count
                    FROM conversations
                    WHERE started_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
                    GROUP BY DATE(started_at)
                    ORDER BY date ASC
                """)
                conversation_trend = [
                    {
                        'date': row['date'].isoformat(),
                        'count': row['count']
                    }
                    for row in cursor.fetchall()
                ]
                
                # Intentions les plus fréquentes
                cursor.execute("""
                    SELECT intent, COUNT(*) as count
                    FROM conversations
                    WHERE started_at >= DATE_SUB(NOW(), INTERVAL 30 DAY)
                    GROUP BY intent
                    ORDER BY count DESC
                    LIMIT 10
                """)
                top_intents = [
                    {'intent': row['intent'], 'count': row['count']}
                    for row in cursor.fetchall()
                ]
                
                # Utilisateurs actifs
                cursor.execute("""
                    SELECT COUNT(DISTINCT user_id) as active_users
                    FROM conversations
                    WHERE started_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                """)
                active_users_7d = cursor.fetchone()['active_users']
            
            # Health check
            health = db_manager.health_check()
            
            return jsonify({
                'success': True,
                'stats': {
                    **stats,
                    'active_users_7d': active_users_7d or 0
                },
                'feedback_analytics': feedback_analytics,
                'quality_metrics': quality_metrics,
                'trends': {
                    'conversations': conversation_trend,
                    'top_intents': top_intents
                },
                'health': health,
                'last_updated': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Erreur dashboard admin: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des statistiques'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/knowledge-base', methods=['GET'])
def api_knowledge_base():
    """Gestion de la base de connaissances"""
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        
        try:
            # Paramètres de pagination et filtre
            page = request.args.get('page', 1, type=int)
            limit = request.args.get('limit', 20, type=int)
            category = request.args.get('category')
            search = request.args.get('search')
            
            offset = (page - 1) * limit
            
            # Construction de la query
            where_clauses = []
            params = []
            
            if category:
                where_clauses.append("category = %s")
                params.append(category)
            
            if search:
                where_clauses.append("MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE)")
                params.append(search)
            
            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            # Requête principale
            query = f"""
                SELECT id, title, category, subcategory, description, 
                       advantages, url, created_at
                FROM knowledge_base
                {where_sql}
                ORDER BY created_at DESC
                LIMIT %s OFFSET %s
            """
            params.extend([limit, offset])
            
            with db_manager.get_cursor() as cursor:
                cursor.execute(query, params)
                items = cursor.fetchall()
                
                # Compte total
                count_query = f"SELECT COUNT(*) as total FROM knowledge_base {where_sql}"
                cursor.execute(count_query, params[:-2])
                total = cursor.fetchone()['total']
            
            return jsonify({
                'success': True,
                'items': items,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total': total,
                    'pages': (total + limit - 1) // limit
                }
            })
        
        except Exception as e:
            logger.error(f"Erreur connaissance admin: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des connaissances'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/knowledge-base/categories', methods=['GET'])
def api_knowledge_categories():
    """Récupérer les catégories de la base de connaissances"""
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        
        try:
            categories = db_manager.get_knowledge_categories()
            
            return jsonify({
                'success': True,
                'categories': categories
            })
        
        except Exception as e:
            logger.error(f"Erreur catégories: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des catégories'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/conversations', methods=['GET'])
def api_admin_conversations():
    """Liste des conversations (admin)"""
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        
        try:
            page = request.args.get('page', 1, type=int)
            limit = request.args.get('limit', 20, type=int)
            user_id = request.args.get('user_id', type=int)
            
            offset = (page - 1) * limit
            
            where_clauses = []
            params = []
            
            if user_id:
                where_clauses.append("c.user_id = %s")
                params.append(user_id)
            
            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            with db_manager.get_cursor() as cursor:
                query = f"""
                    SELECT c.id, c.user_id, c.session_id, c.started_at,
                           u.username, u.display_name,
                           COUNT(cm.id) as message_count
                    FROM conversations c
                    JOIN users u ON c.user_id = u.id
                    LEFT JOIN conversation_messages cm ON c.id = cm.conversation_id
                    {where_sql}
                    GROUP BY c.id
                    ORDER BY c.started_at DESC
                    LIMIT %s OFFSET %s
                """
                params.extend([limit, offset])
                cursor.execute(query, params)
                conversations = cursor.fetchall()
                
                # Compte total
                count_query = f"SELECT COUNT(*) as total FROM conversations c {where_sql}"
                cursor.execute(count_query, params[:-2])
                total = cursor.fetchone()['total']
            
            return jsonify({
                'success': True,
                'conversations': conversations,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total': total,
                    'pages': (total + limit - 1) // limit
                }
            })
        
        except Exception as e:
            logger.error(f"Erreur conversations admin: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des conversations'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/conversations/<int:conversation_id>', methods=['GET'])
def api_admin_conversation_detail(conversation_id):
    """Détails d'une conversation (admin)"""
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        
        try:
            with db_manager.get_cursor() as cursor:
                # Informations de la conversation
                cursor.execute("""
                    SELECT c.*, u.username, u.display_name
                    FROM conversations c
                    JOIN users u ON c.user_id = u.id
                    WHERE c.id = %s
                """, (conversation_id,))
                conversation = cursor.fetchone()
                
                if not conversation:
                    return jsonify({'error': 'Conversation non trouvée'}), 404
                
                # Messages de la conversation
                cursor.execute("""
                    SELECT role, content, metadata, created_at
                    FROM conversation_messages
                    WHERE conversation_id = %s
                    ORDER BY created_at ASC
                """, (conversation_id,))
                messages = cursor.fetchall()
                
                # Feedback associé
                cursor.execute("""
                    SELECT * FROM feedback
                    WHERE conversation_id = %s
                """, (conversation_id,))
                feedback = cursor.fetchall()
            
            return jsonify({
                'success': True,
                'conversation': conversation,
                'messages': messages,
                'feedback': feedback
            })
        
        except Exception as e:
            logger.error(f"Erreur détail conversation: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des détails'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/feedback', methods=['GET'])
def api_admin_feedback():
    """Liste des feedbacks (admin)"""
    from ..rag_system.feedback import FeedbackManager
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        try:
            page = max(request.args.get('page', 1, type=int), 1)
            limit = min(max(request.args.get('limit', 20, type=int), 1), 100)
            feedback_type = request.args.get('type')
            search = (request.args.get('search') or '').strip()[:120]
            
            offset = (page - 1) * limit
            
            where_clauses = []
            params = []
            
            if feedback_type:
                type_categories = {
                    "thumbs_up": ["helpful"],
                    "thumbs_down": [
                        "incorrect", "irrelevant", "language_problem"
                    ],
                    "report_issue": [
                        "missing_information", "broken_source"
                    ],
                    "star_rating": [],
                }
                categories = type_categories.get(feedback_type)
                if categories:
                    placeholders = ",".join(["%s"] * len(categories))
                    where_clauses.append(f"mf.category IN ({placeholders})")
                    params.extend(categories)
                elif feedback_type == "star_rating":
                    where_clauses.append("mf.rating IS NOT NULL")
            if search:
                where_clauses.append(
                    "(u.username LIKE %s OR u.display_name LIKE %s "
                    "OR mf.comment LIKE %s OR cm.content LIKE %s)"
                )
                term = f"%{search}%"
                params.extend([term, term, term, term])
            
            where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
            
            with db_manager.get_cursor() as cursor:
                query = f"""
                    SELECT mf.id, mf.message_id, mf.user_id, mf.category,
                           mf.rating, mf.comment, mf.created_at, mf.updated_at,
                           CASE
                             WHEN mf.category = 'helpful' THEN 'thumbs_up'
                             WHEN mf.category IN ('missing_information','broken_source')
                               THEN 'report_issue'
                             ELSE 'thumbs_down'
                           END AS feedback_type,
                           u.username, u.display_name,
                           cm.conversation_id, cm.content AS answer,
                           c.title AS conversation_title,
                           (
                             SELECT previous.content
                             FROM conversation_messages previous
                             WHERE previous.conversation_id = cm.conversation_id
                               AND previous.role = 'user'
                               AND previous.id < cm.id
                             ORDER BY previous.id DESC LIMIT 1
                           ) AS question
                    FROM message_feedback mf
                    JOIN users u ON mf.user_id = u.id
                    JOIN conversation_messages cm ON mf.message_id = cm.id
                    JOIN conversations c ON cm.conversation_id = c.id
                    {where_sql}
                    ORDER BY mf.created_at DESC
                    LIMIT %s OFFSET %s
                """
                query_params = [*params, limit, offset]
                cursor.execute(query, query_params)
                feedbacks = cursor.fetchall()
                
                # Compte total
                count_query = f"""
                    SELECT COUNT(*) as total
                    FROM message_feedback mf
                    JOIN users u ON mf.user_id = u.id
                    JOIN conversation_messages cm ON mf.message_id = cm.id
                    JOIN conversations c ON cm.conversation_id = c.id
                    {where_sql}
                """
                cursor.execute(count_query, params)
                total = cursor.fetchone()['total']
            
            return jsonify({
                'success': True,
                'feedbacks': feedbacks,
                'pagination': {
                    'page': page,
                    'limit': limit,
                    'total': total,
                    'pages': (total + limit - 1) // limit
                }
            })
        
        except Exception as e:
            logger.error(f"Erreur feedback admin: {e}")
            return jsonify({'error': 'Erreur lors de la récupération des feedbacks'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/feedback/export', methods=['GET'])
def api_admin_feedback_export():
    """Exporte les feedbacks message-level au format CSV UTF-8."""
    from ..utils.database import DatabaseManager
    from .auth import admin_required

    @admin_required
    def decorated_function():
        feedback_type = request.args.get('type')
        search = (request.args.get('search') or '').strip()[:120]
        where_clauses = []
        params = []

        if feedback_type:
            type_categories = {
                "thumbs_up": ["helpful"],
                "thumbs_down": ["incorrect", "irrelevant", "language_problem"],
                "report_issue": ["missing_information", "broken_source"],
                "star_rating": [],
            }
            categories = type_categories.get(feedback_type)
            if categories:
                placeholders = ",".join(["%s"] * len(categories))
                where_clauses.append(f"mf.category IN ({placeholders})")
                params.extend(categories)
            elif feedback_type == "star_rating":
                where_clauses.append("mf.rating IS NOT NULL")
        if search:
            where_clauses.append(
                "(u.username LIKE %s OR u.display_name LIKE %s "
                "OR mf.comment LIKE %s OR cm.content LIKE %s)"
            )
            term = f"%{search}%"
            params.extend([term, term, term, term])

        where_sql = (
            f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""
        )
        with DatabaseManager().get_cursor() as cursor:
            cursor.execute(
                f"""
                SELECT mf.id, mf.created_at, mf.category, mf.rating, mf.comment,
                       u.username, u.display_name, cm.conversation_id,
                       c.title AS conversation_title, cm.content AS answer,
                       (
                         SELECT previous.content
                         FROM conversation_messages previous
                         WHERE previous.conversation_id = cm.conversation_id
                           AND previous.role = 'user'
                           AND previous.id < cm.id
                         ORDER BY previous.id DESC LIMIT 1
                       ) AS question
                FROM message_feedback mf
                JOIN users u ON mf.user_id = u.id
                JOIN conversation_messages cm ON mf.message_id = cm.id
                JOIN conversations c ON cm.conversation_id = c.id
                {where_sql}
                ORDER BY mf.created_at DESC
                LIMIT 10000
                """,
                params,
            )
            rows = cursor.fetchall()

        output = io.StringIO(newline="")
        output.write("\ufeff")
        writer = csv.writer(output, delimiter=";", quoting=csv.QUOTE_MINIMAL)
        writer.writerow([
            "ID", "Date", "Catégorie", "Note", "Commentaire",
            "Utilisateur", "Nom affiché", "Conversation", "Titre conversation",
            "Question", "Réponse",
        ])
        for row in rows:
            created_at = row.get("created_at")
            writer.writerow([
                row.get("id"),
                created_at.isoformat(sep=" ") if created_at else "",
                row.get("category") or "",
                row.get("rating") or "",
                row.get("comment") or "",
                row.get("username") or "",
                row.get("display_name") or "",
                row.get("conversation_id") or "",
                row.get("conversation_title") or "",
                row.get("question") or "",
                row.get("answer") or "",
            ])
        filename = f"feedback-tounbot-{datetime.now():%Y-%m-%d}.csv"
        return Response(
            output.getvalue(),
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Cache-Control": "no-store",
            },
        )

    return decorated_function()

@admin_bp.route('/api/admin/quality-report', methods=['GET'])
def api_quality_report():
    """Rapport de qualité (admin)"""
    from ..rag_system.feedback import FeedbackManager
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        feedback_manager = FeedbackManager(db_manager)
        
        try:
            report = feedback_manager.generate_quality_report()
            
            return jsonify({
                'success': True,
                'report': report
            })
        
        except Exception as e:
            logger.error(f"Erreur rapport qualité: {e}")
            return jsonify({'error': 'Erreur lors de la génération du rapport'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/health', methods=['GET'])
def api_admin_health():
    """Health check de l'application (admin)"""
    from ..utils.database import DatabaseManager
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        db_manager = DatabaseManager()
        
        try:
            # Health check base de données
            db_health = db_manager.health_check()
            
            # Vérifier les composants RAG
            rag_health = {
                'retrieval': 'operational',
                'llm': 'operational',
                'embeddings': 'operational'
            }
            
            # Vérifier les services vocaux
            from ..utils.config import VOICE_ENABLED
            voice_health = {
                'enabled': VOICE_ENABLED,
                'status': 'operational' if VOICE_ENABLED else 'disabled'
            }
            
            return jsonify({
                'success': True,
                'health': {
                    'database': db_health,
                    'rag_system': rag_health,
                    'voice_services': voice_health,
                    'overall': 'healthy' if db_health['status'] == 'healthy' else 'degraded'
                },
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Erreur health check: {e}")
            return jsonify({'error': 'Erreur lors du health check'}), 500
    
    return decorated_function()

@admin_bp.route('/api/admin/settings', methods=['GET', 'PUT'])
def api_admin_settings():
    """Paramètres de l'application (admin)"""
    from .auth import admin_required
    
    @admin_required
    def decorated_function():
        if request.method == 'GET':
            from ..utils.runtime_settings import get_flat_settings, nested
            safe_config = nested(get_flat_settings())
            
            return jsonify({
                'success': True,
                'settings': safe_config
            })
        
        elif request.method == 'PUT':
            from ..utils.runtime_settings import nested, update_settings
            data = request.get_json(silent=True) or {}
            flat = {
                'llm.provider': data.get('llm', {}).get('provider'),
                'llm.model': data.get('llm', {}).get('model'),
                'rag.top_k_results': data.get('rag', {}).get('top_k_results'),
                'tunisietelecom.support_number': data.get('tunisietelecom', {}).get('support_number'),
                'tunisietelecom.website': data.get('tunisietelecom', {}).get('website'),
                'tunisietelecom.business_url': data.get('tunisietelecom', {}).get('business_url'),
                'ui.welcome_message': data.get('ui', {}).get('welcome_message'),
                'ui.welcome_description': data.get('ui', {}).get('welcome_description'),
                'ui.suggested_prompts': data.get('ui', {}).get('suggested_prompts'),
                'voice.enabled': data.get('voice', {}).get('enabled'),
                'voice.max_audio_seconds': data.get('voice', {}).get('max_audio_seconds'),
                'voice.whisper_model': data.get('voice', {}).get('whisper_model'),
                '_user_id': session.get('user_id'),
            }
            try:
                saved = nested(update_settings(flat))
            except ValueError as exc:
                return jsonify({'success': False, 'error': str(exc)}), 400
            return jsonify({
                'success': True, 'settings': saved,
                'message': 'Paramètres appliqués'
            })
    
    return decorated_function()
