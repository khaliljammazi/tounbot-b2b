"""Validated application settings persisted in MySQL."""

import json
import os

from backend.utils.database import DatabaseManager


ALLOWED = {
    "llm.provider": (str, {"groq", "openai", "fallback"}),
    "llm.model": (str, None),
    "rag.top_k_results": (int, range(1, 21)),
    "tunisietelecom.support_number": (str, None),
    "tunisietelecom.website": (str, None),
    "tunisietelecom.business_url": (str, None),
    "ui.welcome_message": (str, None),
    "ui.welcome_description": (str, None),
    "ui.suggested_prompts": (list, None),
    "voice.enabled": (bool, None),
    "voice.max_audio_seconds": (int, range(10, 301)),
    "voice.whisper_model": (str, {"small", "medium", "large-v3"}),
}


def defaults():
    from backend.utils.config import (
        LLM_MODELS, LLM_PROVIDER, RAG_CONFIG, TT_BUSINESS_URL,
        TT_SUPPORT_NUMBER, TT_WEBSITE,
    )
    return {
        "llm.provider": LLM_PROVIDER,
        "llm.model": LLM_MODELS.get(LLM_PROVIDER, ""),
        "rag.top_k_results": RAG_CONFIG["top_k_results"],
        "tunisietelecom.support_number": TT_SUPPORT_NUMBER,
        "tunisietelecom.website": TT_WEBSITE,
        "tunisietelecom.business_url": TT_BUSINESS_URL,
        "ui.welcome_message": "Votre business mérite les meilleures solutions",
        "ui.welcome_description": "Découvrez nos offres Mobile, Data & Internet, Cloud et Smart Solutions avec un assistant disponible à tout moment.",
        "ui.suggested_prompts": ["Une offre internet pour 20 employés", "Comparer Box 5G Pro et fibre", "J’ai une panne urgente"],
        "voice.enabled": os.getenv("VOICE_ENABLED", "true").lower() == "true",
        "voice.max_audio_seconds": int(os.getenv("MAX_AUDIO_SECONDS", "60")),
        "voice.whisper_model": os.getenv("WHISPER_MODEL", "medium"),
    }


def get_flat_settings():
    values = defaults()
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute("SELECT setting_key, setting_value FROM app_settings")
        for row in cursor.fetchall():
            if row["setting_key"] in ALLOWED:
                values[row["setting_key"]] = json.loads(row["setting_value"])
    return values


def get_setting(key):
    return get_flat_settings()[key]


def update_settings(payload):
    cleaned = {}
    for key, value in payload.items():
        if key not in ALLOWED:
            continue
        value_type, choices = ALLOWED[key]
        try:
            if value_type is bool:
                value = value if isinstance(value, bool) else str(value).lower() == "true"
            elif value_type is list:
                if not isinstance(value, list) or not all(isinstance(item, str) and item.strip() for item in value):
                    raise ValueError
                value = [item.strip()[:200] for item in value[:6]]
            else:
                value = value_type(value)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Valeur invalide pour {key}") from exc
        if choices is not None and value not in choices:
            raise ValueError(f"Valeur non autorisée pour {key}")
        if isinstance(value, str) and (not value.strip() or len(value) > 1000):
            raise ValueError(f"Valeur invalide pour {key}")
        if key.endswith(("website", "business_url")) and not value.startswith(("http://", "https://")):
            raise ValueError(f"URL invalide pour {key}")
        cleaned[key] = value
    with DatabaseManager().get_cursor() as cursor:
        for key, value in cleaned.items():
            cursor.execute(
                """INSERT INTO app_settings(setting_key,setting_value,updated_by)
                   VALUES(%s,%s,%s) ON DUPLICATE KEY UPDATE
                   setting_value=VALUES(setting_value),updated_by=VALUES(updated_by)""",
                (key, json.dumps(value, ensure_ascii=False), payload.get("_user_id")),
            )
    return get_flat_settings()


def nested(values):
    return {
        "llm": {"provider": values["llm.provider"], "model": values["llm.model"]},
        "rag": {"top_k_results": values["rag.top_k_results"]},
        "tunisietelecom": {
            "support_number": values["tunisietelecom.support_number"],
            "website": values["tunisietelecom.website"],
            "business_url": values["tunisietelecom.business_url"],
        },
        "ui": {
            "welcome_message": values["ui.welcome_message"],
            "welcome_description": values["ui.welcome_description"],
            "suggested_prompts": values["ui.suggested_prompts"],
        },
        "voice": {
            "enabled": values["voice.enabled"],
            "max_audio_seconds": values["voice.max_audio_seconds"],
            "whisper_model": values["voice.whisper_model"],
        },
    }
