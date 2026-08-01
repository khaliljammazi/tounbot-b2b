"""Conversation persistence with ownership enforced in every query."""

import json

from backend.errors import NotFoundError
from backend.utils.database import DatabaseManager


class ConversationRepository:
    def __init__(self, db=None):
        self.db = db or DatabaseManager()

    def assert_owner(self, conversation_id: int, user_id: int):
        if not self.db.conversation_belongs_to_user(conversation_id, user_id):
            raise NotFoundError("Conversation non trouvée")

    def create(self, user_id: int) -> int:
        conversation_id = self.db.create_conversation(user_id)
        if not conversation_id:
            raise RuntimeError("Unable to create conversation")
        return conversation_id

    def add_message(self, conversation_id, role, content, metadata=None):
        message_id = self.db.save_conversation_message(
            conversation_id, role, content, metadata
        )
        if not message_id:
            raise RuntimeError("Unable to save message")
        return message_id

    def list(self, user_id, limit=20, offset=0, search=""):
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                SELECT c.id, c.title, c.started_at, c.updated_at,
                       COUNT(cm.id) AS message_count
                FROM conversations c
                LEFT JOIN conversation_messages cm ON cm.conversation_id=c.id
                WHERE c.user_id=%s AND (%s='' OR c.title LIKE %s)
                GROUP BY c.id ORDER BY c.updated_at DESC LIMIT %s OFFSET %s
                """,
                (user_id, search, f"%{search}%", limit, offset),
            )
            return cursor.fetchall()

    def messages(self, conversation_id, user_id, limit=100):
        self.assert_owner(conversation_id, user_id)
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                SELECT id, role, content, metadata, created_at
                FROM conversation_messages WHERE conversation_id=%s
                ORDER BY created_at ASC LIMIT %s
                """,
                (conversation_id, limit),
            )
            rows = cursor.fetchall()
            for row in rows:
                if isinstance(row.get("metadata"), str):
                    try:
                        row["metadata"] = json.loads(row["metadata"])
                    except json.JSONDecodeError:
                        row["metadata"] = {}
            return rows

    def rename(self, conversation_id, user_id, title):
        self.assert_owner(conversation_id, user_id)
        with self.db.get_cursor() as cursor:
            cursor.execute(
                "UPDATE conversations SET title=%s WHERE id=%s AND user_id=%s",
                (title, conversation_id, user_id),
            )

    def delete(self, conversation_id, user_id):
        self.assert_owner(conversation_id, user_id)
        with self.db.get_cursor() as cursor:
            cursor.execute(
                "DELETE FROM conversations WHERE id=%s AND user_id=%s",
                (conversation_id, user_id),
            )

    def feedback(self, message_id, user_id, category, rating, comment):
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                SELECT cm.conversation_id FROM conversation_messages cm
                JOIN conversations c ON c.id=cm.conversation_id
                WHERE cm.id=%s AND cm.role='assistant' AND c.user_id=%s
                """,
                (message_id, user_id),
            )
            row = cursor.fetchone()
            if not row:
                raise NotFoundError("Message non trouvé")
            cursor.execute(
                """
                INSERT INTO message_feedback
                    (message_id, user_id, category, rating, comment)
                VALUES (%s,%s,%s,%s,%s)
                ON DUPLICATE KEY UPDATE category=VALUES(category),
                    rating=VALUES(rating), comment=VALUES(comment)
                """,
                (message_id, user_id, category, rating, comment),
            )
