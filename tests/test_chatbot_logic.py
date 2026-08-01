"""Fast tests for deterministic chatbot behavior."""

import unittest

from backend.api.chatbot import _classify_intent, _detect_urgency


class ChatbotLogicTests(unittest.TestCase):
    def test_price_intent(self):
        self.assertEqual(_classify_intent("prix box 5g", []), "devis")

    def test_outage_is_high_priority(self):
        self.assertEqual(_detect_urgency("internet en panne", "panne"), "haute")

    def test_urgent_outage_is_critical(self):
        self.assertEqual(
            _detect_urgency("panne urgente tout de suite", "panne"),
            "critique",
        )


if __name__ == "__main__":
    unittest.main()
