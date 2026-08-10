"""
Configuration principale de l'application
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# ==================== PATHS ====================
BACKEND_DIR = Path(__file__).resolve().parent.parent
BASE_DIR = BACKEND_DIR.parent
FRONTEND_DIR = BASE_DIR / 'frontend'
load_dotenv(BASE_DIR / '.env')

# ==================== DATABASE CONFIG ====================
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', 3306)),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'tt_chatbot_b2b'),
    'charset': 'utf8mb4'
}

# ==================== LLM CONFIG ====================
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
COHERE_API_KEY = os.getenv('COHERE_API_KEY', '')
LLM_PROVIDER = os.getenv(
    'LLM_PROVIDER',
    'groq' if GROQ_API_KEY else ('openai' if OPENAI_API_KEY else 'fallback')
)

LLM_MODELS = {
    'openai': os.getenv('LLM_MODEL', 'gpt-4o-mini'),
    'groq': os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile'),
    'cohere': os.getenv('COHERE_MODEL', 'command-r-plus')
}

EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')
EMBEDDING_PROVIDER = os.getenv('EMBEDDING_PROVIDER', 'openai')

# ==================== RAG CONFIG ====================
RAG_CONFIG = {
    'chunk_size': int(os.getenv('RAG_CHUNK_SIZE', 500)),
    'chunk_overlap': int(os.getenv('RAG_CHUNK_OVERLAP', 50)),
    'top_k_results': int(os.getenv('RAG_TOP_K', 5)),
    'max_context_length': int(os.getenv('RAG_MAX_CONTEXT', 3000)),
    'retrieval_method': os.getenv('RAG_RETRIEVAL', 'mysql')  # mysql, vector_store, hybrid
}

# ==================== VOICE CONFIG ====================
VOICE_ENABLED = os.getenv('VOICE_ENABLED', 'true').lower() == 'true'
WHISPER_MODEL = os.getenv('WHISPER_MODEL', 'medium')
WHISPER_COMPUTE_TYPE = os.getenv('WHISPER_COMPUTE_TYPE', 'int8')
MAX_AUDIO_BYTES = int(os.getenv('MAX_AUDIO_BYTES', 12 * 1024 * 1024))
MAX_AUDIO_SECONDS = int(os.getenv('MAX_AUDIO_SECONDS', 60))
SUPPORTED_LANGUAGES = ['ar-TN', 'fr-FR', 'en-US', 'es-ES']
DEFAULT_LANGUAGE = 'ar-TN'

# ==================== AUTH CONFIG ====================
SECRET_KEY = os.getenv('SECRET_KEY', 'votre-secret-key-tres-securise')
SESSION_TIMEOUT_HOURS = int(os.getenv('SESSION_TIMEOUT', 24))
PASSWORD_MIN_LENGTH = 8

# ==================== CORS CONFIG ====================
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CORS_ORIGINS', 'http://localhost:3000').split(',')
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = os.getenv('CORS_ALLOW_CREDENTIALS', 'true').lower() == 'true'

# ==================== LOGGING CONFIG ====================
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
LOG_FILE = os.getenv('LOG_FILE', 'tounbot.log')

# ==================== TUNISIE TELECOM CONFIG ====================
TT_SUPPORT_NUMBER = os.getenv('TT_SUPPORT_NUMBER', '1298')
TT_WEBSITE = os.getenv('TT_WEBSITE', 'https://tunisietelecom.tn')
TT_BUSINESS_URL = os.getenv('TT_BUSINESS_URL', 'https://tunisietelecom.tn/entreprise')

# ==================== CACHE CONFIG ====================
CACHE_ENABLED = os.getenv('CACHE_ENABLED', 'true').lower() == 'true'
CACHE_TTL_SECONDS = int(os.getenv('CACHE_TTL', 3600))

# ==================== RATE LIMITING ====================
RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', 'true').lower() == 'true'
RATE_LIMIT_PER_MINUTE = int(os.getenv('RATE_LIMIT_PER_MINUTE', 60))

REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', 'redis://localhost:6379/1')
QDRANT_URL = os.getenv('QDRANT_URL', 'http://localhost:6333')
QDRANT_COLLECTION = os.getenv('QDRANT_COLLECTION', 'tounbot_knowledge')
LOCAL_EMBEDDING_MODEL = os.getenv(
    'LOCAL_EMBEDDING_MODEL', 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
)

# ==================== FEEDBACK CONFIG ====================
MIN_RATING_FOR_POSITIVE = 4
MAX_NEGATIVE_FEEDBACK_THRESHOLD = 0.2  # 20%

# ==================== DATASET PATHS ====================
TT_OFFERS_PATH = BASE_DIR / 'tt_data' / 'tt_offers_parsed.json'
TT_SQL_PATH = BASE_DIR / 'tt_chatbot_b2b.sql'

def get_config() -> dict:
    """Retourne toute la configuration"""
    return {
        'database': DB_CONFIG,
        'llm': {
            'provider': LLM_PROVIDER,
            'models': LLM_MODELS,
            'api_keys': {
                'openai': OPENAI_API_KEY,
                'groq': GROQ_API_KEY,
                'cohere': COHERE_API_KEY
            }
        },
        'rag': RAG_CONFIG,
        'voice': {
            'enabled': VOICE_ENABLED,
            'languages': SUPPORTED_LANGUAGES,
            'default': DEFAULT_LANGUAGE
        },
        'auth': {
            'session_timeout': SESSION_TIMEOUT_HOURS
        },
        'tunisietelecom': {
            'support_number': TT_SUPPORT_NUMBER,
            'website': TT_WEBSITE,
            'business_url': TT_BUSINESS_URL
        }
    }
