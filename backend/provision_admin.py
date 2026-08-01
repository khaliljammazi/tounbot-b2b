"""Idempotently provision the production administrator from environment values."""

import os
import sys

from werkzeug.security import generate_password_hash

from backend.utils.database import DatabaseManager


def main() -> int:
    username = os.getenv("ADMIN_USERNAME", "").strip().lower()
    password = os.getenv("ADMIN_PASSWORD", "")
    email = os.getenv("ADMIN_EMAIL", "").strip()
    if not username or not password:
        print("ADMIN_USERNAME/ADMIN_PASSWORD not set; admin provisioning skipped")
        return 0
    if len(username) < 3 or len(password) < 12:
        print("Production admin username must be >=3 chars and password >=12 chars")
        return 1

    db = DatabaseManager()
    with db.get_cursor() as cursor:
        cursor.execute(
            """
            INSERT INTO users
                (username, password_hash, display_name, email, role, is_active)
            VALUES (%s, %s, %s, %s, 'admin', TRUE)
            ON DUPLICATE KEY UPDATE
                password_hash = VALUES(password_hash),
                email = VALUES(email),
                role = 'admin',
                is_active = TRUE
            """,
            (username, generate_password_hash(password), "Administrateur", email),
        )
    print(f"Production administrator '{username}' provisioned")
    return 0


if __name__ == "__main__":
    sys.exit(main())
