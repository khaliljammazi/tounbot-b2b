#!/usr/bin/env python3
"""
Script d'initialisation de la base de donnees MySQL pour TounBot B2B.

Etapes :
1. Cree la base de donnees tt_chatbot_b2b
2. Execute le schema SQL (tt_chatbot_b2b.sql)
3. Charge les VRAIES offres scrapees (tt_data/tt_offers_parsed.json)

Usage : python init_db.py
"""

import mysql.connector
from mysql.connector import Error
import sys
import os
from pathlib import Path
from config import DB_CONFIG as APP_DB_CONFIG

# Configuration MySQL (XAMPP par defaut)
DB_CONFIG = {
    key: APP_DB_CONFIG[key]
    for key in ('host', 'port', 'user', 'password')
}

DATABASE_NAME = APP_DB_CONFIG['database']


def create_database():
    """Cree la base de donnees."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        cursor = conn.cursor()

        if os.getenv("RESET_DATABASE", "").lower() in {"1", "true", "yes"}:
            cursor.execute(f"DROP DATABASE IF EXISTS `{DATABASE_NAME}`")
        cursor.execute(
            f"CREATE DATABASE IF NOT EXISTS `{DATABASE_NAME}` "
            f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
        )
        print(f"[OK] Base de donnees '{DATABASE_NAME}' creee")

        cursor.close()
        conn.close()
        return True

    except Error as e:
        print(f"[ERREUR] Creation base : {e}")
        return False


def execute_sql_file(filepath):
    """Execute un fichier SQL."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG, database=DATABASE_NAME)
        cursor = conn.cursor()

        with open(filepath, 'r', encoding='utf-8') as f:
            sql_commands = f.read()

        # Executer commande par commande
        for command in sql_commands.split(';'):
            command = command.strip()
            if command:
                try:
                    cursor.execute(command + ';')
                except Error as e:
                    print(f"  [!] Erreur SQL (ignoree) : {e}")

        conn.commit()
        print(f"[OK] Fichier SQL execute : {filepath}")

        cursor.close()
        conn.close()
        return True

    except Error as e:
        print(f"[ERREUR] Execution SQL : {e}")
        return False


def load_scraped_data():
    """
    Charge les offres scrapees dans MySQL via data_loader.py.
    Etape clee de la fusion des deux projets.
    """
    json_file = Path(__file__).parent / "tt_data" / "tt_offers_parsed.json"

    if not json_file.exists():
        print(f"  [!] Fichier de donnees scrapees introuvable : {json_file}")
        print("      (Le dashboard affichera des tables vides)")
        return False

    try:
        from data_loader import load_data
        return load_data(str(json_file))
    except Exception as e:
        print(f"  [!] Erreur chargement des donnees : {e}")
        return False


def verify_data():
    """Verifie que les donnees sont bien inserees."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG, database=DATABASE_NAME)
        cursor = conn.cursor(dictionary=True)

        tables = ['users', 'knowledge_base', 'plans', 'faq_entries', 'intent_keywords']
        print("\n[STATS] Verification des donnees :")

        for table in tables:
            cursor.execute(f"SELECT COUNT(*) as count FROM {table}")
            result = cursor.fetchone()
            print(f"   {table:25} : {result['count']:3d} lignes")

        cursor.close()
        conn.close()
        return True

    except Error as e:
        print(f"[ERREUR] Verification : {e}")
        return False


def ensure_default_users():
    """Create demo accounts using hashes compatible with the active Flask backend."""
    from werkzeug.security import generate_password_hash

    if os.getenv('CREATE_DEMO_USERS', 'true').lower() not in {'1', 'true', 'yes'}:
        print("[INFO] Création des comptes de démonstration désactivée")
        return True

    users = [
        ('admin', 'admin123', 'Administrateur', 'admin@tt.tn', 'admin'),
        ('demo', 'demo1234', 'Utilisateur Demo', 'demo@tt.tn', 'user'),
    ]
    try:
        conn = mysql.connector.connect(**DB_CONFIG, database=DATABASE_NAME)
        cursor = conn.cursor()
        for username, password, display_name, email, role in users:
            cursor.execute(
                """
                INSERT INTO users (username, password_hash, display_name, email, role)
                VALUES (%s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    password_hash = VALUES(password_hash),
                    display_name = VALUES(display_name),
                    email = VALUES(email),
                    role = VALUES(role),
                    is_active = TRUE
                """,
                (username, generate_password_hash(password), display_name, email, role),
            )
        conn.commit()
        cursor.close()
        conn.close()
        print("[OK] Comptes de démonstration synchronisés")
        return True
    except Error as e:
        print(f"[ERREUR] Comptes de démonstration : {e}")
        return False


def main():
    print("=" * 60)
    print("[INIT] Initialisation Base de Donnees TounBot B2B")
    print("=" * 60)

    # 1. Creer la base
    print("\n[1/4] Creation de la base de donnees...")
    if not create_database():
        sys.exit(1)

    # 2. Executer le fichier SQL
    print("\n[2/4] Execution du schema SQL...")
    sql_file = Path(__file__).parent / 'tt_chatbot_b2b.sql'
    if not Path(sql_file).exists():
        print(f"[ERREUR] Fichier SQL introuvable : {sql_file}")
        sys.exit(1)
    if not execute_sql_file(sql_file):
        print("  Essayez d'executer manuellement dans phpMyAdmin")
        sys.exit(1)
    ensure_default_users()

    # 3. Charger les donnees scrapees (NOUVEAU - fusion des projets)
    print("\n[3/4] Chargement des offres scrapees...")
    load_scraped_data()

    # 4. Verifier
    print("\n[4/4] Verification des donnees...")
    verify_data()

    print("\n" + "=" * 60)
    print("[OK] Initialisation terminee !")
    print("=" * 60)
    print("\nLancez l'application : python run.py")
    print("URL : http://localhost:5000")
    print("\nIdentifiants par defaut :")
    print("   admin / admin123")
    print("   demo  / demo1234")
    print("=" * 60)


if __name__ == '__main__':
    main()
