import unittest

from pydantic import ValidationError

from backend.api_v1.schemas import ChatRequest, FeedbackRequest
from backend.services.hybrid_rag import reciprocal_rank_fusion


class V1ContractTests(unittest.TestCase):
    def test_chat_rejects_oversized_message(self):
        with self.assertRaises(ValidationError):
            ChatRequest(message="x" * 4001)

    def test_feedback_is_message_level(self):
        feedback = FeedbackRequest(message_id=4, category="incorrect", rating=1)
        self.assertEqual(feedback.message_id, 4)

    def test_rank_fusion_rewards_cross_channel_hit(self):
        shared = {
            "document_id": "d1", "chunk_id": "shared", "title": "VPN",
            "content": "VPN entreprise", "url": None,
        }
        lexical = [shared, {**shared, "chunk_id": "lexical"}]
        semantic = [{**shared}, {**shared, "chunk_id": "semantic"}]
        result = reciprocal_rank_fusion({"lexical": lexical, "semantic": semantic})
        self.assertEqual(result[0]["chunk_id"], "shared")
        self.assertEqual(result[0]["channel"], "hybrid")


if __name__ == "__main__":
    unittest.main()
