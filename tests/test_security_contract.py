import os
import unittest
from unittest.mock import patch


class SecurityContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["SESSION_TYPE"] = "filesystem"
        os.environ["RATELIMIT_STORAGE_URI"] = "memory://"
        from backend.main import create_app
        cls.app = create_app()
        cls.app.config["TESTING"] = True

    def test_v1_mutation_requires_csrf_then_creates_isolated_guest(self):
        client = self.app.test_client()
        token = client.get("/api/v1/csrf").get_json()["csrf_token"]
        missing = client.post("/api/v1/chat/messages", json={"message": "test"})
        self.assertEqual(missing.status_code, 403)
        with patch(
            "backend.utils.database.DatabaseManager.create_user", return_value=901
        ), patch(
            "backend.services.chat_service.ChatService.send",
            return_value={"success": True, "conversation_id": 1},
        ):
            guest = client.post(
                "/api/v1/chat/messages",
                json={"message": "test"},
                headers={"X-CSRF-Token": token},
            )
        self.assertEqual(guest.status_code, 200)
        with client.session_transaction() as guest_session:
            self.assertEqual(guest_session["role"], "guest")
            self.assertEqual(guest_session["user_id"], 901)

    def test_security_headers_and_request_id(self):
        response = self.app.test_client().get("/api/chatbot/languages")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertTrue(response.headers["X-Request-ID"])


if __name__ == "__main__":
    unittest.main()
