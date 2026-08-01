"""
Application Flask - Dashboard + Chatbot B2B Tunisie Telecom
Avec authentification MySQL et systeme RAG
"""

import os
import json
import secrets
import csv
import io
from datetime import datetime, timedelta
from functools import wraps

from flask import Flask, render_template, request, jsonify, session, redirect, url_for, Response
from flask_cors import CORS
from werkzeug.security import check_password_hash, generate_password_hash

from config import SECRET_KEY, SESSION_TIMEOUT_HOURS
from database import db_manager
from chatbot_engine import chatbot_engine

# ==================== INIT APP ====================
app = Flask(__name__, template_folder='templates', static_folder='static')
app.secret_key = SECRET_KEY
app.config['SESSION_TYPE'] = 'filesystem'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=SESSION_TIMEOUT_HOURS)
CORS(app)

# ==================== AUTH DECORATORS ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Non authentifie', 'redirect': '/login'}), 401
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Non authentifie'}), 401
        if session.get('role') != 'admin':
            return jsonify({'error': 'Acces admin requis'}), 403
        return f(*args, **kwargs)
    return decorated_function

# ==================== AUTH ROUTES ====================

@app.route('/api/auth/register', methods=['POST'])
def api_register():
    """Inscription utilisateur"""
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')
    display_name = data.get('display_name', username)
    email = data.get('email', '')

    if not username or not password:
        return jsonify({'error': 'Username et password requis'}), 400

    if len(username) < 3 or len(password) < 8:
        return jsonify({'error': 'Username >= 3 chars, Password >= 8 chars'}), 400

    # Verifier si utilisateur existe
    existing = db_manager.get_user_by_username(username)
    if existing:
        return jsonify({"error": "Ce nom d'utilisateur existe deja"}), 409

    # Hasher le mot de passe
    password_hash = generate_password_hash(password)

    try:
        user_id = db_manager.create_user(username, password_hash, display_name, email)
        return jsonify({'success': True, 'user_id': user_id, 'message': 'Compte cree'}), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/auth/login', methods=['POST'])
def api_login():
    """Connexion utilisateur"""
    data = request.get_json(silent=True) or {}
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username et password requis'}), 400

    user = db_manager.get_user_by_username(username)
    if not user:
        return jsonify({'error': 'Utilisateur non trouve'}), 404

    # Verifier le mot de passe
    stored_hash = user['password_hash']
    legacy_hash = __import__('hashlib').sha256(password.encode()).hexdigest()
    valid_password = (
        stored_hash == legacy_hash or
        (stored_hash != legacy_hash and check_password_hash(stored_hash, password))
    )
    if not valid_password:
        return jsonify({'error': 'Mot de passe incorrect'}), 401
    if stored_hash == legacy_hash:
        db_manager.update_password_hash(user['id'], generate_password_hash(password))

    # Mettre a jour last_login
    db_manager.update_last_login(user['id'])

    # Creer session
    token = secrets.token_urlsafe(32)
    db_manager.create_session(
        user_id=user['id'],
        token=token,
        ip_address=request.remote_addr,
        user_agent=request.headers.get('User-Agent', '')
    )

    # Session Flask
    session['user_id'] = user['id']
    session['username'] = user['username']
    session['display_name'] = user['display_name']
    session['role'] = user['role']
    session['token'] = token

    return jsonify({
        'success': True,
        'token': token,
        'user': {
            'id': user['id'],
            'username': user['username'],
            'display_name': user['display_name'],
            'role': user['role']
        }
    })


@app.route('/api/auth/logout', methods=['POST'])
def api_logout():
    """Deconnexion"""
    if 'token' in session:
        db_manager.delete_session(session['token'])
    session.clear()
    return jsonify({'success': True, 'message': 'Deconnecte'})


@app.route('/api/auth/me', methods=['GET'])
@login_required
def api_me():
    """Recupere l'utilisateur courant"""
    return jsonify({
        'user': {
            'id': session['user_id'],
            'username': session['username'],
            'display_name': session['display_name'],
            'role': session['role']
        }
    })


# ==================== CHATBOT API ====================

@app.route('/api/chat', methods=['POST'])
@login_required
def api_chat():
    """Endpoint principal du chatbot"""
    data = request.get_json(silent=True) or {}
    user_message = data.get('message', '').strip()
    session_id = data.get('session_id', '')

    if not user_message:
        return jsonify({'error': 'Message vide'}), 400
    if len(user_message) > 4000:
        return jsonify({'error': 'Message trop long (maximum 4000 caracteres)'}), 400

    # Recuperer user_id si authentifie
    user_id = session.get('user_id')

    # Creer session si necessaire
    if not session_id:
        session_id = chatbot_engine.create_session(user_id)

    # Traiter le message
    result = chatbot_engine.process_message(user_message, user_id, session_id)

    return jsonify({
        'success': True,
        'session_id': session_id,
        'response': result['response'],
        'intent': result['intent'],
        'entities': result['entities'],
        'urgency': result['urgency'],
        'suggested_actions': result['suggested_actions'],
        'escalation_needed': result['escalation_needed'],
        'sources': result['sources'],
        'response_time_ms': result['response_time_ms']
    })


@app.route('/api/chat/history', methods=['GET'])
@login_required
def api_chat_history():
    """Recupere l'historique de conversation"""
    session_id = request.args.get('session_id', '')
    if not session_id:
        return jsonify({'error': 'session_id requis'}), 400

    history = chatbot_engine.get_conversation_history(session_id)
    return jsonify({'success': True, 'history': history})


# ==================== DASHBOARD API ====================

@app.route('/api/health', methods=['GET'])
def api_health():
    """Etat minimal utilise par Docker et les outils de supervision."""
    database_ok = db_manager.is_available()
    rag_name = (
        chatbot_engine.qa_system.__class__.__name__
        if chatbot_engine.qa_system else 'unavailable'
    )
    provider = getattr(chatbot_engine.qa_system, 'provider', None)
    return jsonify({
        'status': 'ok' if database_ok else 'degraded',
        'database': 'connected' if database_ok else 'unavailable',
        'rag': rag_name,
        'generative_ai': rag_name == 'AdvancedRAG',
        'ai_provider': provider
    }), 200 if database_ok else 503


@app.route('/api/dashboard/stats', methods=['GET'])
@login_required
def api_dashboard_stats():
    """Statistiques pour le dashboard"""
    stats = db_manager.get_dashboard_stats()
    return jsonify({'success': True, 'stats': stats})


@app.route('/api/dashboard/analytics', methods=['GET'])
@login_required
def api_dashboard_analytics():
    days = request.args.get('days', 30, type=int)
    return jsonify({'success': True, 'analytics': db_manager.get_chat_analytics(days)})


@app.route('/api/export/<dataset>.csv', methods=['GET'])
@login_required
def api_export_csv(dataset):
    rows = (
        db_manager.get_all_knowledge() if dataset == 'offers'
        else db_manager.get_all_plans() if dataset == 'plans'
        else None
    )
    if rows is None:
        return jsonify({'error': 'Dataset invalide'}), 404
    output = io.StringIO()
    if rows:
        writer = csv.DictWriter(output, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return Response(
        '\ufeff' + output.getvalue(),
        mimetype='text/csv',
        headers={'Content-Disposition': f'attachment; filename={dataset}.csv'}
    )


@app.route('/api/offers', methods=['GET'])
@login_required
def api_offers():
    """Liste des offres"""
    category = request.args.get('category', '')
    search = request.args.get('search', '')

    if search:
        offers = db_manager.search_knowledge(search)
    elif category:
        offers = db_manager.get_knowledge_by_category(category)
    else:
        offers = db_manager.get_all_knowledge()

    return jsonify({'success': True, 'offers': offers})


@app.route('/api/offers/categories', methods=['GET'])
@login_required
def api_categories():
    """Categories d'offres"""
    categories = db_manager.get_knowledge_categories()
    return jsonify({'success': True, 'categories': categories})


@app.route('/api/plans', methods=['GET'])
@login_required
def api_plans():
    """Liste des forfaits"""
    offer_id = request.args.get('offer_id', '')
    search = request.args.get('search', '').strip()

    if search:
        plans = db_manager.search_plans(search)
    elif offer_id:
        plans = db_manager.get_plans_by_offer(offer_id)
    else:
        plans = db_manager.get_all_plans()

    return jsonify({'success': True, 'plans': plans})


# ==================== FEEDBACK API ====================

@app.route('/api/vote', methods=['POST'])
@login_required
def api_vote():
    """Vote sur une offre ou un plan"""
    data = request.get_json(silent=True) or {}
    item_id = data.get('item_id', '')
    item_type = data.get('item_type', 'offer')  # offer ou plan
    vote_type = data.get('vote_type', '')  # up ou down

    if not item_id or item_type not in ['offer', 'plan'] or vote_type not in ['up', 'down']:
        return jsonify({'error': 'Parametres invalides'}), 400

    user_id = session['user_id']
    result = db_manager.add_vote(user_id, item_id, item_type, vote_type)

    # Recuperer les nouveaux compteurs
    counts = db_manager.get_vote_counts(item_id)

    return jsonify({
        'success': True,
        'action': result,
        'counts': counts
    })


@app.route('/api/votes/<item_id>', methods=['GET'])
def api_vote_counts(item_id):
    """Compte les votes pour un item"""
    counts = db_manager.get_vote_counts(item_id)
    user_vote = None

    if 'user_id' in session:
        user_vote = db_manager.get_user_vote(session['user_id'], item_id)

    return jsonify({
        'success': True,
        'counts': counts,
        'user_vote': user_vote
    })


@app.route('/api/votes/summary', methods=['GET'])
def api_votes_summary():
    """Resume de tous les votes"""
    summary = db_manager.get_all_votes_summary()
    return jsonify({'success': True, 'summary': summary})


# ==================== ADMIN API ====================

@app.route('/api/admin/users', methods=['GET'])
@admin_required
def api_admin_users():
    """Liste des utilisateurs (admin only)"""
    # Implementation a completer selon besoins
    return jsonify({'success': True, 'message': 'Admin route'})


@app.route('/api/admin/conversations', methods=['GET'])
@admin_required
def api_admin_conversations():
    """Historique des conversations (admin only)"""
    # Implementation a completer selon besoins
    return jsonify({'success': True, 'message': 'Admin route'})


# ==================== PAGE ROUTES ====================

@app.route('/')
def index():
    """Page principale - Dashboard avec Chatbot"""
    return render_template('index.html')


# (Les pages /login et /chat sont gerees via le modal dans index.html)


# ==================== DATA MANAGEMENT API ====================

@app.route('/api/admin/reload-data', methods=['POST'])
@admin_required
def api_reload_data():
    """Recharge les offres scrapees dans MySQL (admin only)."""
    try:
        from data_loader import load_data
        from rag_system import reset_rag_system

        success = load_data()
        if success:
            # Reinitialiser le RAG pour qu'il recharge les nouvelles donnees
            reset_rag_system()
            chatbot_engine.reload_qa_system()
            return jsonify({'success': True, 'message': 'Donnees rechargees'})
        return jsonify({'error': 'Echec du chargement'}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500


# ==================== ERROR HANDLERS ====================

@app.errorhandler(404)
def not_found(e):
    return jsonify({'error': 'Route non trouvee'}), 404

@app.errorhandler(500)
def server_error(e):
    return jsonify({'error': 'Erreur serveur'}), 500


# ==================== MAIN ====================

def check_data_on_startup():
    """Verifie au demarrage que les donnees sont presentes, sinon les charge."""
    try:
        from database import db_manager
        stats = db_manager.get_dashboard_stats()
        if stats.get('total_offers', 0) == 0:
            print("[STARTUP] Base de connaissances vide, chargement des offres scrapees...")
            try:
                from data_loader import load_data
                load_data()
            except Exception as e:
                print(f"[STARTUP] Impossible de charger les donnees : {e}")
        else:
            print(f"[STARTUP] {stats['total_offers']} offres deja en base.")
    except Exception:
        pass  # MySQL peut ne pas etre pret ; l'app demarre quand meme


if __name__ == '__main__':
    print("=" * 60)
    print("TounBot B2B - Dashboard + Chatbot")
    print("=" * 60)

    check_data_on_startup()

    print("URL : http://localhost:5000")
    print("Admin : admin / admin123")
    print("Demo  : demo / demo123")
    print("=" * 60)
    debug = os.getenv('FLASK_DEBUG', '').lower() in {'1', 'true', 'yes'}
    app.run(host='0.0.0.0', port=5000, debug=debug)
