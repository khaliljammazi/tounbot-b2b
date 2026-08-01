"""Idempotent MySQL/Qdrant knowledge ingestion."""

import hashlib
import json
import uuid
from pathlib import Path

from backend.rag_system.chunking import DocumentChunker
from backend.utils.config import (
    LOCAL_EMBEDDING_MODEL, QDRANT_COLLECTION, QDRANT_URL, TT_OFFERS_PATH
)
from backend.utils.database import DatabaseManager


class IngestionService:
    def __init__(self, db=None):
        self.db = db or DatabaseManager()

    def run(self, path=None):
        source = Path(path or TT_OFFERS_PATH)
        records = json.loads(source.read_text(encoding="utf-8"))
        if isinstance(records, dict):
            records = records.get("offers", records.get("data", []))
        run_id = self._start_run(str(source))
        active_ids, points = set(), []
        encoder = None
        try:
            from sentence_transformers import SentenceTransformer
            from qdrant_client import QdrantClient, models

            encoder = SentenceTransformer(LOCAL_EMBEDDING_MODEL)
            qdrant = QdrantClient(url=QDRANT_URL, timeout=30)
            dimension = encoder.get_sentence_embedding_dimension()
            if not qdrant.collection_exists(QDRANT_COLLECTION):
                qdrant.create_collection(
                    QDRANT_COLLECTION,
                    vectors_config=models.VectorParams(
                        size=dimension, distance=models.Distance.COSINE
                    ),
                )

            for index, record in enumerate(records):
                stable_id = str(record.get("offer_id") or record.get("id") or index)
                content = "\n".join(str(record.get(field, "")) for field in (
                    "title", "description", "advantages", "extra_options"
                )).strip()
                digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
                active_ids.add(stable_id)
                self._upsert_document(stable_id, digest, record)
                chunks = DocumentChunker(chunk_size=700, chunk_overlap=80).chunk_semantic({
                    "id": stable_id, "title": record.get("title", ""),
                    "category": record.get("category", ""),
                    "subcategory": record.get("subcategory", ""),
                    "url": record.get("url", ""), "content": content,
                })
                texts = [chunk.content for chunk in chunks]
                vectors = encoder.encode(texts, normalize_embeddings=True).tolist()
                for chunk, vector in zip(chunks, vectors):
                    point_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{stable_id}:{chunk.id}"))
                    points.append(models.PointStruct(
                        id=point_id, vector=vector,
                        payload={
                            "document_id": stable_id, "title": record.get("title", ""),
                            "content": chunk.content, "url": record.get("url"),
                            "category": record.get("category"), "is_active": True,
                            "content_hash": digest,
                        },
                    ))
                if len(points) >= 100:
                    qdrant.upsert(QDRANT_COLLECTION, points=points)
                    points = []
            if points:
                qdrant.upsert(QDRANT_COLLECTION, points=points)
            qdrant.delete(
                collection_name=QDRANT_COLLECTION,
                points_selector=models.FilterSelector(
                    filter=models.Filter(
                        must_not=[
                            models.FieldCondition(
                                key="document_id",
                                match=models.MatchAny(any=sorted(active_ids)),
                            )
                        ]
                    )
                ),
                wait=True,
            )
            self._deactivate_missing(active_ids)
            self._finish_run(run_id, "succeeded", len(active_ids), None)
            return {"run_id": run_id, "documents": len(active_ids)}
        except Exception as exc:
            self._finish_run(run_id, "failed", len(active_ids), str(exc)[:1000])
            raise

    def _start_run(self, source):
        with self.db.get_cursor() as cursor:
            cursor.execute(
                "INSERT INTO ingestion_runs (source,status) VALUES (%s,'running')",
                (source,),
            )
            return cursor.lastrowid

    def _finish_run(self, run_id, status, count, error):
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                UPDATE ingestion_runs SET status=%s, document_count=%s,
                    error_message=%s, finished_at=NOW() WHERE id=%s
                """, (status, count, error, run_id)
            )

    def _upsert_document(self, stable_id, digest, record):
        with self.db.get_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO knowledge_base
                    (offer_id,title,category,subcategory,description,advantages,
                     extra_options,url,content_hash,is_active,source_updated_at)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,TRUE,NOW())
                ON DUPLICATE KEY UPDATE title=VALUES(title),
                    category=VALUES(category), subcategory=VALUES(subcategory),
                    description=VALUES(description), advantages=VALUES(advantages),
                    extra_options=VALUES(extra_options), url=VALUES(url),
                    content_hash=VALUES(content_hash), is_active=TRUE,
                    source_updated_at=NOW()
                """, (
                    stable_id, record.get("title") or "Sans titre",
                    record.get("category") or "non-classe",
                    record.get("subcategory"), record.get("description"),
                    json.dumps(record.get("advantages"), ensure_ascii=False)
                    if not isinstance(record.get("advantages"), str)
                    else record.get("advantages"),
                    json.dumps(record.get("extra_options"), ensure_ascii=False)
                    if not isinstance(record.get("extra_options"), str)
                    else record.get("extra_options"),
                    record.get("url"), digest,
                )
            )

    def _deactivate_missing(self, active_ids):
        if not active_ids:
            return
        placeholders = ",".join(["%s"] * len(active_ids))
        with self.db.get_cursor() as cursor:
            cursor.execute(
                f"UPDATE knowledge_base SET is_active=FALSE WHERE offer_id NOT IN ({placeholders})",
                tuple(active_ids),
            )
