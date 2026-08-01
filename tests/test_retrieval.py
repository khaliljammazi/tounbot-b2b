"""Unit tests for retrieval without a live MySQL server."""

import unittest

from backend.rag_system.retrieval import DocumentRetriever
from backend.services.hybrid_rag import HybridRagService


class RetrievalTests(unittest.TestCase):
    def test_reranking_prefers_title_match(self):
        retriever = DocumentRetriever()
        documents = [
            {"id": 1, "title": "Office", "description": "suite bureautique"},
            {"id": 2, "title": "Box 5G Pro", "description": "internet entreprise"},
        ]
        ranked = retriever._rerank_by_relevance("box 5g", documents)
        self.assertEqual(ranked[0]["id"], 2)

    def test_context_includes_source_url(self):
        retriever = DocumentRetriever()
        context = retriever._format_document_context(
            {"title": "Box 5G Pro", "url": "https://example.test/box"}
        )
        self.assertIn("Box 5G Pro", context)
        self.assertIn("https://example.test/box", context)

    def test_generic_offer_query_is_catalogue_query(self):
        self.assertTrue(HybridRagService._is_catalogue_query("offres ?"))
        self.assertTrue(HybridRagService._is_catalogue_query("quelles sont les offres"))
        self.assertFalse(HybridRagService._is_catalogue_query("prix exact de la fibre pro"))

    def test_catalogue_query_uses_active_documents_as_evidence(self):
        service = HybridRagService(db=object())
        service._browse_active = lambda limit=15: [{
            "document_id": "1",
            "chunk_id": "1:main",
            "title": "Fibre Rapido Pro",
            "content": "Offre Internet pour les entreprises.",
            "url": "https://www.tunisietelecom.tn/entreprise/offre/",
            "relevance": 1.0,
        }]
        service._semantic = lambda query, limit=15: []

        hits, sufficient, evidence = service.evidence("offres ?")

        self.assertTrue(sufficient)
        self.assertEqual(hits[0].title, "Fibre Rapido Pro")
        self.assertEqual(evidence["reason"], "sufficient_evidence")


if __name__ == "__main__":
    unittest.main()
