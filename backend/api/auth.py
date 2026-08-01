"""
API endpoints pour l'authentification
"""

from flask import Blueprint, request, jsonify, session
from werkzeug.security import check_password_hash, generate_password_hash
from functools import wraps
import secrets
import logging

auth_bp = Blueprint('auth', __name__)
logger = logging.getLogger(__name__)

# ==================== DECORATORS ====================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Non authentifié', 'redirect': '/login'}), 401
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Non authentifié'}), 401
        if session.get('role') != 'admin':
            return jsonify({'error': 'Accès admin requis'}), 403
        return f(*args, **kwargs)
    return decorated_function

def chat_access(f):
    """Create an isolated, session-bound guest identity for public chat."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            from ..utils.database import DatabaseManager
            token = secrets.token_hex(12)
            username = f"guest_{token}"
            user_id = DatabaseManager().create_user(
                username, "!guest-login-disabled", "Visiteur", None, "user"
            )
            if not user_id:
                return jsonify({'error': 'Session visiteur indisponible'}), 503
            session['user_id'] = user_id
            session['username'] = username
            session['display_name'] = 'Visiteur'
            session['role'] = 'guest'
            session['is_guest'] = True
            session.permanent = True
        return f(*args, **kwargs)
    return decorated_function

# ==================== AUTH ROUTES ====================

@auth_bp.route('/api/auth/register', methods=['POST'])
def api_register():
    """Inscription utilisateur"""
    from ..utils.database import DatabaseManager
    
    db_manager = DatabaseManager()
    data = request.get_json(silent=True) or {}
    
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')
    display_name = data.get('display_name', username)
    email = data.get('email', '')
    
    if not username or not password:
        return jsonify({'error': 'Username et password requis'}), 400
    
    if len(username) < 3 or len(password) < 8:
        return jsonify({'error': 'Username >= 3 chars, Password >= 8 chars'}), 400
    if len(username) > 50 or len(display_name) > 100 or len(email) > 100:
        return jsonify({'error': 'Un ou plusieurs champs sont trop longs'}), 400
    
    # Vérifier si utilisateur existe
    existing = db_manager.get_user_by_username(username)
    if existing:
        return jsonify({"error": "Ce nom d'utilisateur existe déjà"}), 409
    
    # Hasher le mot de passe
    password_hash = generate_password_hash(password)
    
    try:
        user_id = db_manager.create_user(username, password_hash, display_name, email)
        if user_id:
            return jsonify({
                'success': True, 
                'user_id': user_id, 
                'message': 'Compte créé avec succès'
            }), 201
        else:
            return jsonify({'error': 'Erreur lors de la création du compte'}), 500
    except Exception as e:
        logger.error(f"Erreur inscription: {e}")
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/api/auth/login', methods=['POST'])
def api_login():
    """Connexion utilisateur"""
    from ..utils.database import DatabaseManager
    
    db_manager = DatabaseManager()
    data = request.get_json(silent=True) or {}
    
    username = data.get('username', '').strip().lower()
    password = data.get('password', '')
    
    if not username or not password:
        return jsonify({'error': 'Username et password requis'}), 400
    
    user = db_manager.get_user_by_username(username)
    if not user:
        return jsonify({'error': 'Identifiants incorrects'}), 401
    
    # Vérifier le mot de passe
    stored_hash = user['password_hash']
    valid_password = check_password_hash(stored_hash, password)
    
    if not valid_password:
        return jsonify({'error': 'Identifiants incorrects'}), 401
    
    # Créer la session
    session.clear()
    session['user_id'] = user['id']
    session['username'] = user['username']
    session['display_name'] = user['display_name']
    session['role'] = user['role']
    session.permanent = True
    
    # Mettre à jour last login
    db_manager.update_last_login(user['id'])
    
    logger.info(f"Utilisateur connecté: {username}")
    
    return jsonify({
        'success': True,
        'user': {
            'id': user['id'],
            'username': user['username'],
            'display_name': user['display_name'],
            'email': user['email'],
            'role': user['role']
        },
        'message': 'Connexion réussie'
    })

@auth_bp.route('/api/auth/logout', methods=['POST'])
@login_required
def api_logout():
    """Déconnexion utilisateur"""
    username = session.get('username', 'unknown')
    session.clear()
    logger.info(f"Utilisateur déconnecté: {username}")
    
    return jsonify({
        'success': True,
        'message': 'Déconnexion réussie'
    })

@auth_bp.route('/api/auth/me', methods=['GET'])
@login_required
def api_me():
    """Informations utilisateur connecté"""
    return jsonify({
        'success': True,
        'user': {
            'id': session.get('user_id'),
            'username': session.get('username'),
            'display_name': session.get('display_name'),
            'role': session.get('role')
        }
    })

@auth_bp.route('/api/auth/change-password', methods=['POST'])
@login_required
def api_change_password():
    """Changement de mot de passe"""
    from ..utils.database import DatabaseManager
    
    db_manager = DatabaseManager()
    data = request.get_json(silent=True) or {}
    
    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')
    
    if not current_password or not new_password:
        return jsonify({'error': 'Mot de passe actuel et nouveau requis'}), 400
    
    if len(new_password) < 8:
        return jsonify({'error': 'Le nouveau mot de passe doit contenir au moins 8 caractères'}), 400
    
    user_id = session.get('user_id')
    user = db_manager.get_user_by_id(user_id)
    
    if not user:
        return jsonify({'error': 'Utilisateur non trouvé'}), 404
    
    # Vérifier le mot de passe actuel
    if not check_password_hash(user['password_hash'], current_password):
        return jsonify({'error': 'Mot de passe actuel incorrect'}), 401
    
    # Mettre à jour le mot de passe
    try:
        new_hash = generate_password_hash(new_password)
        with db_manager.get_cursor() as cursor:
            cursor.execute(
                "UPDATE users SET password_hash = %s WHERE id = %s",
                (new_hash, user_id)
            )
        
        logger.info(f"Mot de passe changé pour utilisateur: {user['username']}")
        
        return jsonify({
            'success': True,
            'message': 'Mot de passe changé avec succès'
        })
    except Exception as e:
        logger.error(f"Erreur changement mot de passe: {e}")
        return jsonify({'error': 'Erreur lors du changement de mot de passe'}), 500

@auth_bp.route('/api/auth/users', methods=['GET'])
@admin_required
def api_get_users():
    """Récupérer tous les utilisateurs (admin)"""
    from ..utils.database import DatabaseManager
    
    db_manager = DatabaseManager()
    limit = min(max(request.args.get('limit', 100, type=int), 1), 200)
    
    try:
        users = db_manager.get_all_users(limit)
        return jsonify({
            'success': True,
            'users': users,
            'count': len(users)
        })
    except Exception as e:
        logger.error(f"Erreur récupération utilisateurs: {e}")
        return jsonify({'error': 'Erreur lors de la récupération des utilisateurs'}), 500

@auth_bp.route('/api/auth/users/<int:user_id>', methods=['PUT'])
@admin_required
def api_update_user(user_id):
    """Mettre à jour un utilisateur (admin)"""
    from ..utils.database import DatabaseManager
    
    db_manager = DatabaseManager()
    data = request.get_json(silent=True) or {}
    
    try:
        with db_manager.get_cursor() as cursor:
            updates = []
            params = []
            
            if 'display_name' in data:
                updates.append("display_name = %s")
                params.append(data['display_name'])
            
            if 'email' in data:
                updates.append("email = %s")
                params.append(data['email'])
            
            if 'role' in data:
                if data['role'] not in {'admin', 'user'}:
                    return jsonify({'error': 'Rôle invalide'}), 400
                updates.append("role = %s")
                params.append(data['role'])
            
            if 'is_active' in data:
                updates.append("is_active = %s")
                params.append(data['is_active'])
            
            if updates:
                params.append(user_id)
                query = f"UPDATE users SET {', '.join(updates)} WHERE id = %s"
                cursor.execute(query, params)
                
                logger.info(f"Utilisateur {user_id} mis à jour par admin {session.get('username')}")
                
                return jsonify({
                    'success': True,
                    'message': 'Utilisateur mis à jour avec succès'
                })
            else:
                return jsonify({'error': 'Aucun champ à mettre à jour'}), 400
        
    except Exception as e:
        logger.error(f"Erreur mise à jour utilisateur: {e}")
        return jsonify({'error': 'Erreur lors de la mise à jour de l\'utilisateur'}), 500
