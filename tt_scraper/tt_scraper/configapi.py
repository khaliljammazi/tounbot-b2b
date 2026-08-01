"""
Configuration du chatbot TounBot B2B
"""

# Clé API OpenAI (à remplacer par ta clé)
import os

# Les secrets sont fournis par l'environnement et ne sont jamais versionnés.
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

# Configuration du modèle
LLM_MODEL = "gpt-4"
EMBEDDING_MODEL = "text-embedding-3-small"

# Numéros utiles Tunisie Telecom
TT_NUMBERS = {
    "support_pro": "1298",
    "service_client": "1200",
    "reclamation": "1280",
}

# URLs officielles
TT_URLS = {
    "entreprise": "https://www.tunisietelecom.tn/entreprise/",
    "espace_client": "https://www.tunisietelecom.tn/entreprise/espace-client/",
    "my_tt_business": "https://www.tunisietelecom.tn/entreprise/my-tt-business/",
}
