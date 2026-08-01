"""
Configuration du chatbot TounBot B2B - MySQL
"""

import os

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ==================== DATABASE CONFIG ====================
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'port': int(os.getenv('DB_PORT', '3306')),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', ''),
    'database': os.getenv('DB_NAME', 'tt_chatbot_b2b'),
    'charset': 'utf8mb4',
    'cursorclass': 'DictCursor'
}

# Pour XAMPP MySQL (par defaut pas de mot de passe)
DB_CONFIG_XAMPP = DB_CONFIG.copy()

# ==================== OPENAI / RAG CONFIG ====================
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')
GROQ_API_KEY = os.getenv('GROQ_API_KEY', '')
LLM_MODEL = os.getenv('LLM_MODEL', 'gpt-4o-mini')
GROQ_MODEL = os.getenv('GROQ_MODEL', 'llama-3.3-70b-versatile')
EMBEDDING_MODEL = os.getenv('EMBEDDING_MODEL', 'text-embedding-3-small')

# Active le RAG avance (LangChain + FAISS) si une cle OpenAI est presente.
# Sans cle, le chatbot retombe sur une recherche MySQL (toujours fonctionnel).
RAG_ENABLED = True

# Nombre de documents recuperes par le RAG avance
RAG_TOP_K = 3

# Chemin vers les donnees scrapees (issues du projet tt_scraper)
DATA_DIR = os.path.join(os.path.dirname(__file__), 'tt_data')
OFFERS_JSON_PATH = os.path.join(DATA_DIR, 'tt_offers_parsed.json')

# ==================== APP CONFIG ====================
SECRET_KEY = os.getenv('SECRET_KEY') or os.urandom(32)
SESSION_TIMEOUT_HOURS = 24

# ==================== TT CONTACTS ====================
TT_NUMBERS = {
    "support_pro": "1298",
    "service_client": "1200",
    "reclamation": "1280",
}

TT_URLS = {
    "entreprise": "https://www.tunisietelecom.tn/entreprise/",
    "espace_client": "https://www.tunisietelecom.tn/entreprise/espace-client/",
    "my_tt_business": "https://www.tunisietelecom.tn/entreprise/my-tt-business/",
}
