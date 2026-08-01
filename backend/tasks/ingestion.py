"""Background ingestion entrypoint."""

from backend.extensions import celery_app


@celery_app.task(name="backend.tasks.ingestion.refresh_knowledge")
def refresh_knowledge(path=None):
    from backend.services.ingestion_service import IngestionService
    return IngestionService().run(path)
