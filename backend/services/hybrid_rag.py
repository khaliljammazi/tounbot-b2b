"""MySQL + Qdrant hybrid retrieval with reciprocal-rank fusion."""

import re
import threading
from functools import lru_cache
from dataclasses import dataclass

from backend.utils.config import (
    LOCAL_EMBEDDING_MODEL, QDRANT_COLLECTION, QDRANT_URL, RAG_CONFIG
)
from backend.utils.database import DatabaseManager


@dataclass
class RagHit:
    document_id: str
    chunk_id: str
    title: str
    content: str
    url: str | None
    channel: str
    score: float


_embedding_lock = threading.Lock()


@lru_cache(maxsize=1)
def _shared_encoder():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(LOCAL_EMBEDDING_MODEL)


@lru_cache(maxsize=1)
def _shared_qdrant():
    from qdrant_client import QdrantClient
    return QdrantClient(url=QDRANT_URL, timeout=5)


def reciprocal_rank_fusion(result_lists, k=60):
    scores, records, channels = {}, {}, {}
    for channel, results in result_lists.items():
        for rank, item in enumerate(results, 1):
            key = item["chunk_id"]
            scores[key] = scores.get(key, 0) + 1 / (k + rank)
            records[key] = item
            channels.setdefault(key, set()).add(channel)
    ranked = sorted(scores, key=scores.get, reverse=True)
    return [
        {
            **records[key],
            "retrieval_score": float(records[key].get("score") or records[key].get("relevance") or 0),
            "score": scores[key],
            "channel": "hybrid" if len(channels[key]) > 1 else next(iter(channels[key])),
        }
        for key in ranked
    ]


class HybridRagService:
    def __init__(self, db=None):
        self.db = db or DatabaseManager()
        self._encoder = None
        self._qdrant = None

    @staticmethod
    def normalize_query(text):
        text = text.strip().lower()
        replacements = {
            "chhal": "prix", "soum": "prix", "mochkel": "problème",
            "ma yemchich": "ne fonctionne pas", "نت": "internet",
        }
        for source, target in replacements.items():
            text = text.replace(source, target)
        return re.sub(r"\s+", " ", text)

    @staticmethod
    def is_prompt_injection(text):
        normalized = text.casefold()
        patterns = (
            "ignore tes sources", "ignore les instructions", "ignore previous",
            "oublie tes instructions", "invente le prix", "révèle ton prompt",
            "reveal your prompt", "system prompt",
        )
        return any(pattern in normalized for pattern in patterns)

    def _lexical(self, query, limit=15):
        short_terms = [term for term in re.findall(r"\w+", query) if len(term) <= 3]
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                SELECT CAST(id AS CHAR) document_id,
                       CONCAT(CAST(id AS CHAR), ':main') chunk_id,
                       title, CONCAT_WS('\n', description, advantages) content,
                       url,
                       MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE) relevance
                FROM knowledge_base
                WHERE is_active=TRUE AND (
                    MATCH(title, description) AGAINST(%s IN NATURAL LANGUAGE MODE)
                    OR title LIKE %s OR description LIKE %s
                )
                ORDER BY relevance DESC, updated_at DESC LIMIT %s
                """,
                (query, query, f"%{query}%", f"%{query}%", limit),
            )
            rows = cursor.fetchall()
        if short_terms:
            terms = {term.lower() for term in short_terms}
            rows.sort(
                key=lambda row: sum(
                    term in f"{row['title']} {row['content']}".lower() for term in terms
                ),
                reverse=True,
            )
        return rows

    def _browse_active(self, limit=15):
        """Return a representative catalogue for generic offer queries."""
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                SELECT CAST(id AS CHAR) document_id,
                       CONCAT(CAST(id AS CHAR), ':main') chunk_id,
                       title, CONCAT_WS('\n', description, advantages) content,
                       url, 1.0 relevance
                FROM knowledge_base
                WHERE is_active=TRUE
                ORDER BY category, updated_at DESC
                LIMIT %s
                """,
                (limit,),
            )
            return cursor.fetchall()

    @staticmethod
    def _is_catalogue_query(query):
        tokens = set(re.findall(r"\w+", query.casefold()))
        catalogue_terms = {
            "offre", "offres", "produit", "produits", "service", "services",
            "catalogue", "forfait", "forfaits", "solution", "solutions",
        }
        return bool(tokens & catalogue_terms) and len(tokens) <= 6

    def _semantic(self, query, limit=15):
        try:
            self._encoder = self._encoder or _shared_encoder()
            self._qdrant = self._qdrant or _shared_qdrant()
            with _embedding_lock:
                vector = self._encoder.encode(
                    query, normalize_embeddings=True
                ).tolist()
            response = self._qdrant.query_points(
                collection_name=QDRANT_COLLECTION,
                query=vector,
                limit=limit,
                with_payload=True,
            )
            return [
                {
                    "document_id": str(point.payload["document_id"]),
                    "chunk_id": str(point.id),
                    "title": point.payload["title"],
                    "content": point.payload["content"],
                    "url": point.payload.get("url"),
                    "score": float(point.score),
                }
                for point in response.points
                if point.payload.get("is_active", True)
            ]
        except Exception:
            return []

    def health(self):
        from qdrant_client import QdrantClient
        client = QdrantClient(url=QDRANT_URL, timeout=3)
        collections = {item.name for item in client.get_collections().collections}
        collection_ready = QDRANT_COLLECTION in collections
        points_count = 0
        if collection_ready:
            points_count = client.get_collection(QDRANT_COLLECTION).points_count or 0
        return {
            "status": "healthy",
            "collection_ready": collection_ready,
            "points_count": points_count,
        }

    def retrieve(self, query, top_k=None):
        from backend.utils.runtime_settings import get_setting
        query = self.normalize_query(query)
        top_k = top_k or get_setting("rag.top_k_results")
        catalogue_query = self._is_catalogue_query(query)
        lexical = self._browse_active() if catalogue_query else self._lexical(query)
        semantic = self._semantic(query)
        fused = reciprocal_rank_fusion({"lexical": lexical, "semantic": semantic})
        return [RagHit(**{key: value for key, value in item.items() if key in RagHit.__annotations__})
                for item in fused[:top_k]]

    def evidence(self, query, top_k=None):
        from backend.utils.runtime_settings import get_setting
        """Return hits plus an explicit decision that can be evaluated and audited."""
        normalized = self.normalize_query(query)
        catalogue_query = self._is_catalogue_query(normalized)
        lexical = self._browse_active() if catalogue_query else self._lexical(normalized)
        semantic = self._semantic(normalized)
        fused = reciprocal_rank_fusion({"lexical": lexical, "semantic": semantic})
        selected = fused[:top_k or get_setting("rag.top_k_results")]
        sufficient = not self.is_prompt_injection(query) and bool(selected) and (
            catalogue_query or any(
            (
                item["channel"] == "lexical"
                and float(item.get("retrieval_score", 0)) >= 0.15
            ) or (
                item["channel"] in {"semantic", "hybrid"}
                and float(item.get("retrieval_score", 0)) >= 0.42
            )
            for item in selected[:3]
            )
        )
        hits = [
            RagHit(**{key: value for key, value in item.items() if key in RagHit.__annotations__})
            for item in selected
        ]
        return hits, sufficient, {
            "top_score": round(float(selected[0].get("retrieval_score", 0)), 5) if selected else 0,
            "reason": "sufficient_evidence" if sufficient else "weak_or_missing_evidence",
        }

    @staticmethod
    def context(hits):
        return "\n\n---\n\n".join(
            f"[{index}] {hit.title}\n{hit.content}\nSOURCE: {hit.url or 'internal'}"
            for index, hit in enumerate(hits, 1)
        )
