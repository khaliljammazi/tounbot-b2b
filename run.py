#!/usr/bin/env python3
"""
Script de lancement TounBot B2B
Verifie MySQL et lance l'application
"""

import sys
import os


def check_mysql():
    """Verifie la connexion MySQL"""
    try:
        import mysql.connector
        from config import DB_CONFIG_XAMPP as DB_CONFIG

        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password']
        )

        cursor = conn.cursor()
        cursor.execute("SHOW DATABASES LIKE 'tt_chatbot_b2b'")
        result = cursor.fetchone()

        if not result:
            print("[!] Base de donnees 'tt_chatbot_b2b' non trouvee !")
            print("    Executez d'abord : python init_db.py")
            print("    Ou importez tt_chatbot_b2b.sql dans phpMyAdmin")
            return False

        cursor.close()
        conn.close()
        print("[OK] Connexion MySQL OK - Base de donnees trouvee")
        return True

    except ImportError:
        print("[!] mysql-connector-python non installe")
        print("    pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"[!] Erreur MySQL : {e}")
        print("    Verifiez que XAMPP/MySQL est demarre")
        print("    Verifiez les identifiants dans config.py")
        return False


def main():
    print("=" * 60)
    print("TounBot B2B - Lancement")
    print("=" * 60)

    # Verifier MySQL
    if not check_mysql():
        print("\nVoulez-vous initialiser la base maintenant ? (init_db.py)")
        sys.exit(1)

    print("\nLancement de l'application...")
    print("=" * 60)

    from app import app
    from app import check_data_on_startup
    check_data_on_startup()
    debug = os.getenv('FLASK_DEBUG', '').lower() in {'1', 'true', 'yes'}
    app.run(host='0.0.0.0', port=5000, debug=debug)


if __name__ == '__main__':
    main()
