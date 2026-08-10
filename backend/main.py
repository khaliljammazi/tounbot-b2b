"""
Application Flask principale avec l'architecture refactorisée
"""

import os
import logging
import secrets
import time
import uuid
from datetime import datetime, timedelta
from flask import Flask, jsonify, request, send_from_directory, session
from flask_cors import CORS
from pathlib import Path
from werkzeug.middleware.proxy_fix import ProxyFix
from redis import Redis
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

REQUEST_COUNT = Counter(
    "tounbot_http_requests_total", "HTTP requests", ["method", "endpoint", "status"]
)
REQUEST_LATENCY = Histogram(
    "tounbot_http_request_seconds", "HTTP request latency", ["endpoint"]
)

log_file = os.getenv('LOG_FILE', 'tounbot.log').strip()
log_handlers = [logging.StreamHandler()]
if log_file:
    log_parent = os.path.dirname(log_file)
    if log_parent:
        os.makedirs(log_parent, exist_ok=True)
    log_handlers.insert(0, logging.FileHandler(log_file))

# Configuration du logging
logging.basicConfig(
    level=getattr(logging, os.getenv('LOG_LEVEL', 'INFO').upper(), logging.INFO),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=log_handlers
)

logger = logging.getLogger(__name__)

# ==================== INIT APP ====================
def create_app():
    """Crée et configure l'application Flask"""
    
    app = Flask(__name__,
                static_folder=str(Path(__file__).resolve().parent.parent / 'frontend' / 'build'),
                static_url_path='')
    
    # Configuration
    from backend.utils.config import SECRET_KEY, SESSION_TIMEOUT_HOURS
    
    app.secret_key = SECRET_KEY
    app.config['SESSION_TYPE'] = 'filesystem'
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=SESSION_TIMEOUT_HOURS)
    app.config['JSON_AS_ASCII'] = False  # Support caractères arabes
    
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = os.getenv('SESSION_COOKIE_SAMESITE', 'Lax')
    app.config['SESSION_COOKIE_SECURE'] = os.getenv(
        'SESSION_COOKIE_SECURE', 'false'
    ).lower() == 'true'

    if os.getenv('TRUST_PROXY', 'false').lower() == 'true':
        app.wsgi_app = ProxyFix(
            app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1
        )

    app.config['SESSION_TYPE'] = os.getenv('SESSION_TYPE', 'redis')
    if app.config['SESSION_TYPE'] == 'redis':
        app.config['SESSION_REDIS'] = Redis.from_url(
            os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        )
    app.config['SESSION_USE_SIGNER'] = True
    app.config['MAX_CONTENT_LENGTH'] = int(
        os.getenv('MAX_CONTENT_LENGTH', 12 * 1024 * 1024)
    )

    # CORS
    from backend.utils.config import CORS_ORIGINS
    CORS(app, resources={
        r"/api/*": {
            "origins": CORS_ORIGINS,
            "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            "allow_headers": ["Content-Type", "Authorization"],
            "supports_credentials": True
        }
    })
    
    # ==================== REGISTER BLUEPRINTS ====================
    from backend.api.auth import auth_bp
    from backend.api.chatbot import chatbot_bp
    from backend.api.feedback import admin_bp
    
    app.register_blueprint(auth_bp, url_prefix='/')
    app.register_blueprint(chatbot_bp, url_prefix='/')
    app.register_blueprint(admin_bp, url_prefix='/')
    from backend.api_v1 import v1_bp
    from backend.api_v1 import routes as _v1_routes  # noqa: F401
    app.register_blueprint(v1_bp)

    from backend.extensions import limiter, session_store
    session_store.init_app(app)
    limiter.init_app(app)

    sentry_dsn = os.getenv("SENTRY_DSN", "")
    if sentry_dsn:
        import sentry_sdk
        sentry_sdk.init(dsn=sentry_dsn, traces_sample_rate=0.1)
    
    # ==================== ERROR HANDLERS ====================
    
    @app.errorhandler(404)
    def not_found(error):
        if request.path.startswith('/api/'):
            return jsonify({'error': 'Endpoint non trouvé'}), 404
        # Pour les routes non-API, servir l'app React
        return send_from_directory(app.static_folder, 'index.html')
    
    @app.errorhandler(500)
    def internal_error(error):
        logger.error(f"Erreur 500: {error}")
        return jsonify({'error': 'Erreur interne du serveur'}), 500
    
    @app.errorhandler(401)
    def unauthorized(error):
        return jsonify({'error': 'Non autorisé', 'redirect': '/login'}), 401
    
    @app.errorhandler(403)
    def forbidden(error):
        return jsonify({'error': 'Accès interdit'}), 403
    
    from backend.errors import AppError

    @app.errorhandler(AppError)
    def application_error(error):
        return jsonify({"error": {
            "code": error.code, "message": error.message, "details": error.details
        }}), error.status_code

    # ==================== HEALTH CHECK ====================
    
    @app.route('/api/health', methods=['GET'])
    def health_check():
        """Health check de l'API"""
        from backend.utils.database import DatabaseManager
        
        try:
            db_manager = DatabaseManager()
            db_health = db_manager.health_check()
            
            return jsonify({
                'status': 'healthy',
                'database': db_health['status'],
                'version': '2.0.0',
                'timestamp': datetime.now().isoformat()
            }), 200 if db_health['status'] == 'healthy' else 503
        
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return jsonify({
                'status': 'unhealthy',
                'error': str(e)
            }), 503

    @app.route('/api/config', methods=['GET'])
    def public_config():
        """Configuration publique sans secret pour les clients web."""
        from backend.utils.runtime_settings import get_flat_settings, nested
        config = nested(get_flat_settings())
        return jsonify({
            "tunisietelecom": config["tunisietelecom"],
            "ui": config["ui"],
            "voice": config["voice"],
        })

    @app.route('/metrics', methods=['GET'])
    def metrics():
        return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}
    
    # ==================== FRONTEND ROUTING ====================
    
    @app.route('/', defaults={'path': ''})
    @app.route('/<path:path>')
    def serve_frontend(path):
        """Sert l'application React pour les routes non-API"""
        if path.startswith('api/'):
            return jsonify({'error': 'API endpoint not found'}), 404
        
        # Servir les fichiers statiques
        try:
            if path and Path(app.static_folder).joinpath(path).exists():
                return send_from_directory(app.static_folder, path)
            else:
                return send_from_directory(app.static_folder, 'index.html')
        except Exception as e:
            logger.error(f"Erreur serving frontend: {e}")
            return jsonify({'error': 'Frontend not available'}), 404
    
    # ==================== INITIALIZATION ====================
    
    @app.before_request
    def log_request():
        """Log les requêtes API"""
        request.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.started_at = time.perf_counter()
        if (
            request.method in {"POST", "PUT", "PATCH", "DELETE"}
            and request.path.startswith("/api/")
            and request.path not in {"/api/auth/login", "/api/auth/register"}
        ):
            expected = session.get("csrf_token")
            supplied = request.headers.get("X-CSRF-Token", "")
            if not expected or not secrets.compare_digest(expected, supplied):
                return jsonify({"error": {
                    "code": "csrf_failed",
                    "message": "Jeton CSRF absent ou invalide",
                }}), 403
        if request.path.startswith('/api/'):
            logger.info(f"{request.method} {request.path}")

    @app.after_request
    def response_metadata(response):
        response.headers["X-Request-ID"] = getattr(request, "request_id", "")
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        endpoint = request.endpoint or "unknown"
        REQUEST_COUNT.labels(request.method, endpoint, response.status_code).inc()
        if hasattr(request, "started_at"):
            REQUEST_LATENCY.labels(endpoint).observe(
                time.perf_counter() - request.started_at
            )
        return response
    
    logger.info("Application TounBot B2B initialisée avec succès")
    
    return app

# ==================== MAIN ====================
if __name__ == '__main__':
    app = create_app()
    
    # Mode développement
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    port = int(os.getenv('FLASK_PORT', 5000))
    
    logger.info(f"Démarrage de l'application sur le port {port}")
    logger.info(f"Mode debug: {debug}")
    
    app.run(host='0.0.0.0', port=port, debug=debug)
