#!/usr/bin/env python3
"""
Chargeur de donnees : Importe les offres scrapees (JSON) vers MySQL.

Transforme tt_data/tt_offers_parsed.json (produit par le scraper TT)
et l'insere dans les tables MySQL knowledge_base et plans.

Reutilise la logique ETL du projet tt_scraper mais ecrit dans MySQL
au lieu de generer des fichiers CSV/Parquet.
"""

import json
import re
import sys
from pathlib import Path

import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG as APP_DB_CONFIG


# ====================================================================
# CONFIGURATION
# ====================================================================

DATA_FILE = Path(__file__).parent / "tt_data" / "tt_offers_parsed.json"

DB_CONFIG = {
    key: APP_DB_CONFIG[key]
    for key in ('host', 'port', 'user', 'password', 'database', 'charset')
}


# ====================================================================
# TRANSFORMATION (adaptee de tt_scraper/src/etl.py)
# ====================================================================

def _clean_text(text) -> str:
    """Nettoie une valeur textuelle."""
    if not isinstance(text, str):
        return ""
    text = re.sub(r"\s+", " ", text)
    text = text.replace("\xa0", " ")
    return text.strip()


def _extract_price_numeric(price_str: str):
    """Extrait la valeur numerique d'un prix (ex: '21 DT HT' -> 21.0)."""
    if not price_str:
        return None
    cleaned = price_str.replace(",", ".")
    match = re.search(r"(\d+(?:\.\d+)?)", cleaned)
    if match:
        return float(match.group(1))
    return None


def _extract_data_gb(data_str: str):
    """Extrait la quantite de data en Go."""
    if not data_str:
        return None
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(go|gb|mo|mb)", data_str.lower())
    if match:
        val = float(match.group(1).replace(",", "."))
        unit = match.group(2)
        if unit in ("mo", "mb"):
            val = val / 1024
        return val
    return None


def _extract_voice_min(voice_str: str):
    """Extrait les minutes de voix depuis une chaine."""
    if not voice_str:
        return None
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*h", voice_str.lower())
    if match:
        return float(match.group(1).replace(",", ".")) * 60
    match = re.search(r"(\d+(?:[.,]\d+)?)\s*(mn|min)", voice_str.lower())
    if match:
        return float(match.group(1).replace(",", "."))
    return None


def transform_offers(raw_data):
    """
    Transforme les donnees brutes JSON en deux listes :
    - offers : une entree par offre (knowledge_base)
    - plans : une entree par forfait/option (plans)
    """
    offers = []
    plans = []

    for item in raw_data:
        if not item or item.get("status", "").startswith("error"):
            continue

        url = item.get("url", "")
        category = _clean_text(item.get("category", ""))
        subcategory = _clean_text(item.get("subcategory", ""))
        sub_subcategory = _clean_text(item.get("sub_subcategory", ""))
        title = _clean_text(item.get("title", ""))
        slogan = _clean_text(item.get("slogan", ""))
        description = _clean_text(item.get("description", ""))
        advantages = [_clean_text(a) for a in item.get("advantages", []) if _clean_text(a)]
        extra_options = [_clean_text(o) for o in item.get("extra_options", []) if _clean_text(o)]

        # offer_id : cle unique lisible
        offer_id = re.sub(r"[^a-zA-Z0-9]+", "_", f"{category}_{subcategory}_{title}").strip("_").lower()

        offers.append({
            "offer_id": offer_id,
            "title": title or "Sans titre",
            "slogan": slogan,
            "category": category or "Non classe",
            "subcategory": subcategory,
            "sub_subcategory": sub_subcategory,
            "description": description,
            "advantages": " | ".join(advantages),
            "advantages_count": len(advantages),
            "extra_options": " | ".join(extra_options),
            "url": url,
        })

        item_plans = item.get("plans", [])
        if not item_plans:
            # Offre sans forfait : ligne indicative
            plans.append({
                "offer_id": offer_id,
                "offer_title": title or "Sans titre",
                "category": category or "Non classe",
                "subcategory": subcategory,
                "price": "",
                "price_value": None,
                "data_allowance": "",
                "data_gb": None,
                "voice_allowance": "",
                "voice_min": None,
                "sms_allowance": "",
                "details": "",
                "has_plan": False,
            })
        else:
            for plan in item_plans:
                price = _clean_text(plan.get("price", ""))
                data = _clean_text(plan.get("data", ""))
                voice = _clean_text(plan.get("voice", ""))
                sms = _clean_text(plan.get("sms", ""))
                details = _clean_text(plan.get("details", ""))

                plans.append({
                    "offer_id": offer_id,
                    "offer_title": title or "Sans titre",
                    "category": category or "Non classe",
                    "subcategory": subcategory,
                    "price": price,
                    "price_value": _extract_price_numeric(price),
                    "data_allowance": data,
                    "data_gb": _extract_data_gb(data),
                    "voice_allowance": voice,
                    "voice_min": int(_extract_voice_min(voice)) if _extract_voice_min(voice) else None,
                    "sms_allowance": sms,
                    "details": details,
                    "has_plan": True,
                })

    return offers, plans


# ====================================================================
# INSERTION MYSQL
# ====================================================================

def insert_offers(cursor, offers):
    """Insere ou met a jour les offres dans knowledge_base."""
    sql = """
        INSERT INTO knowledge_base
            (offer_id, title, slogan, category, subcategory, sub_subcategory,
             description, advantages, advantages_count, extra_options, url)
        VALUES (%(offer_id)s, %(title)s, %(slogan)s, %(category)s, %(subcategory)s,
                %(sub_subcategory)s, %(description)s, %(advantages)s, %(advantages_count)s,
                %(extra_options)s, %(url)s)
        ON DUPLICATE KEY UPDATE
            title=VALUES(title), slogan=VALUES(slogan),
            category=VALUES(category), subcategory=VALUES(subcategory),
            sub_subcategory=VALUES(sub_subcategory),
            description=VALUES(description), advantages=VALUES(advantages),
            advantages_count=VALUES(advantages_count),
            extra_options=VALUES(extra_options), url=VALUES(url)
    """
    for offer in offers:
        cursor.execute(sql, offer)
    return len(offers)


def insert_plans(cursor, plans):
    """Insere les forfaits dans plans (apres suppression des anciens)."""
    # Vider la table plans pour eviter les doublons
    cursor.execute("DELETE FROM plans")

    sql = """
        INSERT INTO plans
            (offer_id, offer_title, category, subcategory, price, price_value,
             data_allowance, data_gb, voice_allowance, voice_min, sms_allowance,
             details, has_plan)
        VALUES (%(offer_id)s, %(offer_title)s, %(category)s, %(subcategory)s,
                %(price)s, %(price_value)s, %(data_allowance)s, %(data_gb)s,
                %(voice_allowance)s, %(voice_min)s, %(sms_allowance)s,
                %(details)s, %(has_plan)s)
    """
    for plan in plans:
        cursor.execute(sql, plan)
    return len(plans)


# ====================================================================
# MAIN
# ====================================================================

def load_data(json_path=None):
    """Charge les donnees JSON dans MySQL."""
    json_file = Path(json_path) if json_path else DATA_FILE

    if not json_file.exists():
        print(f"[ERREUR] Fichier de donnees introuvable : {json_file}")
        return False

    # 1. Lire le JSON
    print(f"[DATA] Lecture : {json_file}")
    with open(json_file, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    print(f"   -> {len(raw_data)} offres brutes trouvees")

    # 2. Transformer
    offers, plans = transform_offers(raw_data)
    print(f"   -> {len(offers)} offres transformees")
    print(f"   -> {len(plans)} forfaits transformes")

    # 3. Inserer dans MySQL
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        n_offers = insert_offers(cursor, offers)
        n_plans = insert_plans(cursor, plans)

        conn.commit()
        cursor.close()
        conn.close()

        print(f"[OK] {n_offers} offres inserees dans knowledge_base")
        print(f"[OK] {n_plans} forfaits inserees dans plans")
        return True

    except Error as e:
        print(f"[ERREUR] MySQL : {e}")
        return False


if __name__ == "__main__":
    print("=" * 60)
    print("[DATA] Chargement des donnees scrapees vers MySQL")
    print("=" * 60)

    json_arg = sys.argv[1] if len(sys.argv) > 1 else None

    if load_data(json_arg):
        print("\n[OK] Chargement termine !")
        print("Lancez l'application : python run.py")
    else:
        print("\n[ERREUR] Echec du chargement.")
        sys.exit(1)
