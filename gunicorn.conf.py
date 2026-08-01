"""Gunicorn production hooks."""

import logging
import os


def post_fork(server, worker):
    """Load the embedding model before a worker accepts its first request."""
    if os.getenv("PRELOAD_RAG_MODEL", "true").lower() != "true":
        return
    logger = logging.getLogger("gunicorn.error")
    logger.info("Preloading the shared RAG embedding model")
    from backend.services.hybrid_rag import _shared_encoder
    _shared_encoder()
    logger.info("RAG embedding model ready")
