"""Versioned HTTP routes."""

import os
import logging
import secrets
import time
import uuid
from pathlib import Path

from celery.result import AsyncResult
from flask import after_this_request, jsonify, request, send_file, session
from pydantic import ValidationError
from redis import Redis

from backend.api.auth import admin_required, login_required, chat_access
from backend.api_v1 import v1_bp
from backend.api_v1.schemas import (
    ChatRequest, ConversationUpdate, FeedbackRequest, SpeechRequest
)
from backend.extensions import celery_app, limiter
from backend.repositories.conversation_repository import ConversationRepository
from backend.services.chat_service import ChatService
from backend.tasks.voice import transcribe_audio
from backend.utils.config import MAX_AUDIO_BYTES, REDIS_URL

logger = logging.getLogger(__name__)


def _payload(model):
    try:
        return model.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        return jsonify({
            "error": {"code": "validation_error", "message": "Requête invalide",
                      "details": exc.errors(include_url=False)}
        }), 422


@v1_bp.get("/csrf")
def csrf_token():
    token = session.get("csrf_token") or secrets.token_urlsafe(32)
    session["csrf_token"] = token
    return jsonify({"csrf_token": token})


@v1_bp.post("/client-errors")
@chat_access
@limiter.limit("20 per minute")
def client_error():
    data = request.get_json(silent=True) or {}
    message = str(data.get("message", "Unknown client error"))[:1000]
    component_stack = str(data.get("component_stack", ""))[:6000]
    page = str(data.get("page", ""))[:500]
    logger.error(
        "CLIENT_RENDER_ERROR user_id=%s page=%s message=%s component_stack=%s",
        session.get("user_id"),
        page,
        message,
        component_stack,
    )
    return jsonify({"received": True}), 202


@v1_bp.post("/chat/messages")
@chat_access
@limiter.limit("30 per minute")
def chat_message():
    parsed = _payload(ChatRequest)
    if isinstance(parsed, tuple):
        return parsed
    return jsonify(ChatService().send(session["user_id"], parsed))


@v1_bp.get("/conversations")
@chat_access
def conversations():
    limit = min(max(request.args.get("limit", 20, type=int), 1), 100)
    offset = max(request.args.get("offset", 0, type=int), 0)
    search = request.args.get("search", "")[:120]
    items = ConversationRepository().list(session["user_id"], limit, offset, search)
    return jsonify({"items": items, "limit": limit, "offset": offset})


@v1_bp.get("/conversations/<int:conversation_id>")
@chat_access
def conversation_detail(conversation_id):
    messages = ConversationRepository().messages(
        conversation_id, session["user_id"], 200
    )
    return jsonify({"id": conversation_id, "messages": messages})


@v1_bp.patch("/conversations/<int:conversation_id>")
@chat_access
def conversation_update(conversation_id):
    parsed = _payload(ConversationUpdate)
    if isinstance(parsed, tuple):
        return parsed
    ConversationRepository().rename(conversation_id, session["user_id"], parsed.title)
    return jsonify({"success": True})


@v1_bp.delete("/conversations/<int:conversation_id>")
@chat_access
def conversation_delete(conversation_id):
    ConversationRepository().delete(conversation_id, session["user_id"])
    return "", 204


@v1_bp.post("/feedback")
@chat_access
def message_feedback():
    parsed = _payload(FeedbackRequest)
    if isinstance(parsed, tuple):
        return parsed
    ConversationRepository().feedback(
        parsed.message_id, session["user_id"], parsed.category,
        parsed.rating, parsed.comment,
    )
    return jsonify({"success": True}), 201


@v1_bp.post("/voice/transcriptions")
@chat_access
@limiter.limit("6 per minute")
def voice_transcription():
    upload = request.files.get("audio")
    if not upload:
        return jsonify({"error": {"code": "missing_audio", "message": "Audio requis"}}), 400
    mime_type = (upload.mimetype or "").split(";", 1)[0].lower()
    if mime_type not in {
        "audio/webm", "audio/ogg", "audio/wav", "audio/mpeg", "audio/mp4"
    }:
        return jsonify({"error": {"code": "invalid_audio", "message": "Format audio refusé"}}), 415
    upload.seek(0, os.SEEK_END)
    size = upload.tell()
    upload.seek(0)
    if size <= 0 or size > MAX_AUDIO_BYTES:
        return jsonify({"error": {"code": "audio_size", "message": "Audio vide ou supérieur à 12 Mo"}}), 413

    shared = Path(os.getenv("VOICE_SHARED_DIR", "/shared/voice"))
    shared.mkdir(parents=True, exist_ok=True)
    for stale in shared.glob("*.audio"):
        try:
            if time.time() - stale.stat().st_mtime > 3600:
                stale.unlink()
        except OSError:
            pass
    path = shared / f"{uuid.uuid4().hex}.audio"
    upload.save(path)
    task = transcribe_audio.apply_async(
        args=[str(path), request.form.get("language")], queue="voice"
    )
    Redis.from_url(REDIS_URL).setex(
        f"job-owner:{task.id}", 3600, str(session["user_id"])
    )
    return jsonify({"job_id": task.id, "status": "queued"}), 202


@v1_bp.post("/voice/speech")
@chat_access
@limiter.limit("12 per minute")
def voice_speech():
    """Queue ephemeral local XTTS-v2 speech generation."""
    parsed = _payload(SpeechRequest)
    if isinstance(parsed, tuple):
        return parsed
    clean_text = " ".join(parsed.text.split())
    task = celery_app.send_task(
        "backend.tasks.tts.synthesize_speech",
        args=[clean_text, parsed.language], queue="tts"
    )
    Redis.from_url(REDIS_URL).setex(
        f"job-owner:{task.id}", 3600, str(session["user_id"])
    )
    return jsonify({"job_id": task.id, "status": "queued"}), 202


@v1_bp.get("/voice/speech/<job_id>/audio")
@chat_access
def voice_speech_audio(job_id):
    redis = Redis.from_url(REDIS_URL)
    owner = redis.get(f"job-owner:{job_id}")
    if session.get("role") != "admin" and (
        not owner or owner.decode() != str(session["user_id"])
    ):
        return jsonify({"error": {
            "code": "not_found", "message": "Audio introuvable"
        }}), 404
    result = AsyncResult(job_id, app=celery_app)
    if not result.successful() or not isinstance(result.result, dict):
        return jsonify({"error": {
            "code": "audio_not_ready", "message": "Audio pas encore disponible"
        }}), 409
    audio_id = str(result.result.get("audio_id", ""))
    if len(audio_id) != 32 or any(char not in "0123456789abcdef" for char in audio_id):
        return jsonify({"error": {
            "code": "audio_invalid", "message": "Audio invalide"
        }}), 500
    path = Path(os.getenv("VOICE_SHARED_DIR", "/shared/voice")) / f"tts-{audio_id}.wav"
    if not path.is_file():
        return jsonify({"error": {
            "code": "audio_expired", "message": "Audio expiré"
        }}), 410

    @after_this_request
    def remove_ephemeral_audio(response):
        try:
            path.unlink()
        except OSError:
            logger.warning("Could not remove ephemeral TTS audio=%s", audio_id)
        return response

    return send_file(
        path, mimetype="audio/wav", as_attachment=False,
        download_name="tounbot-answer.wav", conditional=False,
        max_age=0,
    )


@v1_bp.get("/admin/overview")
@admin_required
def admin_overview():
    """Compact, truthful operational KPIs for the admin workspace."""
    from backend.utils.database import DatabaseManager
    from backend.services.hybrid_rag import HybridRagService

    with DatabaseManager().get_cursor() as cursor:
        cursor.execute("""
            SELECT
              (SELECT COUNT(*) FROM conversations WHERE started_at >= NOW() - INTERVAL 7 DAY) conversations_7d,
              (SELECT COUNT(*) FROM conversation_messages WHERE created_at >= NOW() - INTERVAL 7 DAY) messages_7d,
              (SELECT COUNT(DISTINCT user_id) FROM conversations WHERE started_at >= NOW() - INTERVAL 7 DAY) users_7d,
              (SELECT COUNT(*) FROM knowledge_base WHERE is_active = 1) active_documents,
              (SELECT ROUND(AVG(rating), 1) FROM message_feedback WHERE created_at >= NOW() - INTERVAL 30 DAY) avg_rating,
              (SELECT ROUND(100 * SUM(category = 'helpful') / NULLIF(COUNT(*), 0), 1)
                 FROM message_feedback WHERE created_at >= NOW() - INTERVAL 30 DAY) satisfaction_rate,
              (SELECT COUNT(*) FROM message_feedback
                 WHERE created_at >= NOW() - INTERVAL 30 DAY) feedback_30d,
              (SELECT COUNT(*) FROM message_feedback
                 WHERE created_at >= NOW() - INTERVAL 30 DAY
                   AND (rating < 3 OR category != 'helpful')) low_rated_30d,
              (SELECT COUNT(*) FROM unanswered_questions WHERE status='open') unanswered_open,
              (SELECT TIMESTAMPDIFF(HOUR, MAX(updated_at), NOW())
                 FROM knowledge_base WHERE is_active=1) dataset_age_hours,
              (SELECT MAX(finished_at) FROM ingestion_runs
                 WHERE status='succeeded') last_indexed_at
        """)
        kpis = cursor.fetchone()
        cursor.execute("""
            SELECT DATE(started_at) day, COUNT(*) count
            FROM conversations WHERE started_at >= NOW() - INTERVAL 14 DAY
            GROUP BY DATE(started_at) ORDER BY day
        """)
        activity = cursor.fetchall()
        cursor.execute("""
            SELECT category, COUNT(*) count
            FROM knowledge_base
            WHERE is_active=1
            GROUP BY category
            ORDER BY count DESC, category
        """)
        offer_categories = cursor.fetchall()
        cursor.execute("""
            SELECT
              COUNT(*) total_plans,
              SUM(price_value IS NOT NULL) priced_plans,
              MIN(price_value) minimum_price,
              MAX(price_value) maximum_price
            FROM plans
        """)
        plan_summary = cursor.fetchone()
        cursor.execute("""
            SELECT COALESCE(
                     JSON_UNQUOTE(JSON_EXTRACT(metadata, '$.intent')),
                     'info_generale'
                   ) intent,
                   COUNT(*) count
            FROM conversation_messages
            WHERE role='user'
              AND created_at >= NOW() - INTERVAL 30 DAY
            GROUP BY intent
            ORDER BY count DESC
            LIMIT 8
        """)
        demand_intents = cursor.fetchall()
        cursor.execute("""
            SELECT citations.title, COUNT(*) citation_count
            FROM conversation_messages cm
            JOIN JSON_TABLE(
              IF(JSON_VALID(cm.metadata), cm.metadata, JSON_OBJECT()),
              '$.citations[*]' COLUMNS (
                title VARCHAR(255) PATH '$.title'
              )
            ) citations
            WHERE cm.role='assistant'
              AND cm.created_at >= NOW() - INTERVAL 30 DAY
              AND citations.title IS NOT NULL
            GROUP BY citations.title
            ORDER BY citation_count DESC, citations.title
            LIMIT 8
        """)
        most_cited_offers = cursor.fetchall()
        cursor.execute("""
            SELECT COALESCE(intent, 'non_classe') intent,
                   SUM(occurrences) occurrences
            FROM unanswered_questions
            WHERE status IN ('open','planned')
            GROUP BY intent
            ORDER BY occurrences DESC
            LIMIT 6
        """)
        unmet_needs = cursor.fetchall()

    redis = Redis.from_url(REDIS_URL)
    components = {
        "database": "healthy",
        "redis": "healthy" if redis.ping() else "unhealthy",
        "voice": "busy" if redis.llen("voice") else "ready",
        "tts": "busy" if redis.llen("tts") else "ready",
        "maintenance": "busy" if redis.llen("maintenance") else "ready",
    }
    qdrant_points = 0
    try:
        qdrant_health = HybridRagService().health()
        components["qdrant"] = qdrant_health.get("status", "unhealthy")
        qdrant_points = qdrant_health.get("points_count", 0)
    except Exception:
        components["qdrant"] = "unhealthy"
    return jsonify({
        "success": True, "kpis": kpis, "activity": activity,
        "telecom": {
            "offer_categories": offer_categories,
            "plan_summary": plan_summary,
            "demand_intents": demand_intents,
            "most_cited_offers": most_cited_offers,
            "unmet_needs": unmet_needs,
        },
        "components": components,
        "queues": {
            "voice": redis.llen("voice"),
            "tts": redis.llen("tts"),
            "maintenance": redis.llen("maintenance"),
        },
        "rag": {
            "mysql_documents": kpis.get("active_documents", 0),
            "qdrant_points": qdrant_points,
            "in_sync": int(kpis.get("active_documents") or 0) == int(qdrant_points or 0),
        },
    })


@v1_bp.get("/jobs/<job_id>")
@chat_access
def job_status(job_id):
    owner = Redis.from_url(REDIS_URL).get(f"job-owner:{job_id}")
    if session.get("role") != "admin" and (
        not owner or owner.decode() != str(session["user_id"])
    ):
        return jsonify({"error": {"code": "not_found", "message": "Job non trouvé"}}), 404
    result = AsyncResult(job_id, app=celery_app)
    body = {"job_id": job_id, "status": result.state.lower()}
    if result.successful():
        body["result"] = result.result
    elif result.failed():
        body["error"] = "Le traitement a échoué"
    return jsonify(body)


@v1_bp.get("/admin/system")
@admin_required
def admin_system():
    from backend.utils.database import DatabaseManager
    from backend.services.hybrid_rag import HybridRagService

    database = DatabaseManager().health_check()
    try:
        qdrant = HybridRagService().health()
    except Exception as exc:
        qdrant = {"status": "unhealthy", "error": str(exc)}
    return jsonify({"database": database, "qdrant": qdrant})


@v1_bp.post("/admin/ingestion")
@admin_required
def admin_ingestion():
    return admin_index()


@v1_bp.post("/admin/scrape")
@admin_required
def admin_scrape():
    from backend.tasks.scraping import scrape_offers
    from backend.utils.database import DatabaseManager
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute("""
            UPDATE scrape_runs
            SET status='failed',
                error_message='Exécution interrompue ou worker redémarré',
                finished_at=NOW()
            WHERE status='running'
              AND started_at < NOW() - INTERVAL 30 MINUTE
        """)
        cursor.execute("SELECT id FROM scrape_runs WHERE status IN ('queued','running') LIMIT 1")
        if cursor.fetchone():
            return jsonify({"error": {
                "code": "scrape_running", "message": "Un scraping est déjà en cours"
            }}), 409
        cursor.execute("INSERT INTO scrape_runs(status) VALUES('queued')")
        queued_id = cursor.lastrowid
    task = scrape_offers.apply_async(args=[queued_id], queue="maintenance")
    return jsonify({"job_id": task.id, "run_id": queued_id, "status": "queued"}), 202


@v1_bp.post("/admin/index")
@admin_required
def admin_index():
    from backend.tasks.ingestion import refresh_knowledge
    from backend.utils.database import DatabaseManager
    data_path = os.getenv("SCRAPED_DATA_PATH", "/data/latest.json")
    if not Path(data_path).exists():
        return jsonify({"error": {
            "code": "no_scrape", "message": "Lancez et validez un scraping avant l’indexation"
        }}), 409
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute(
            "SELECT id FROM scrape_runs WHERE status='succeeded' ORDER BY id DESC LIMIT 1"
        )
        if not cursor.fetchone():
            return jsonify({"error": {
                "code": "no_valid_scrape", "message": "Aucun scraping validé"
            }}), 409
        cursor.execute(
            "SELECT id FROM ingestion_runs WHERE status IN ('queued','running') LIMIT 1"
        )
        if cursor.fetchone():
            return jsonify({"error": {
                "code": "index_running", "message": "Une indexation est déjà en cours"
            }}), 409
    task = refresh_knowledge.apply_async(args=[data_path], queue="maintenance")
    return jsonify({"job_id": task.id, "status": "queued"}), 202


@v1_bp.post("/admin/evaluations")
@admin_required
def admin_evaluation():
    from backend.tasks.evaluation import run_evaluation
    task = run_evaluation.apply_async(
        args=[(request.get_json(silent=True) or {}).get("name", "default")],
        queue="maintenance",
    )
    return jsonify({"job_id": task.id, "status": "queued"}), 202


@v1_bp.get("/admin/evaluations/<int:run_id>")
@admin_required
def admin_evaluation_detail(run_id):
    from backend.utils.database import DatabaseManager
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute("SELECT * FROM evaluation_runs WHERE id=%s", (run_id,))
        run = cursor.fetchone()
        if not run:
            return jsonify({"error": {"code": "not_found", "message": "Évaluation introuvable"}}), 404
        cursor.execute("""
            SELECT id,case_key,language,question,answerable,passed,
                   retrieved_documents,failure_reason,created_at
            FROM evaluation_cases WHERE run_id=%s
            ORDER BY passed ASC, id ASC
        """, (run_id,))
        cases = cursor.fetchall()
    return jsonify({"run": run, "cases": cases})


@v1_bp.get("/admin/unanswered")
@admin_required
def admin_unanswered():
    from backend.utils.database import DatabaseManager
    status = request.args.get("status", "open")
    if status not in {"open", "planned", "resolved", "dismissed", "all"}:
        return jsonify({"error": {"code": "validation_error", "message": "Statut invalide"}}), 422
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute(f"""
            SELECT id,question,language,intent,reason,top_score,occurrences,status,
                   resolution_note,first_seen_at,last_seen_at,resolved_at
            FROM unanswered_questions
            {"WHERE status=%s" if status != "all" else ""}
            ORDER BY occurrences DESC,last_seen_at DESC LIMIT 200
        """, (status,) if status != "all" else ())
        items = cursor.fetchall()
    return jsonify({"items": items})


@v1_bp.patch("/admin/unanswered/<int:item_id>")
@admin_required
def admin_update_unanswered(item_id):
    from backend.utils.database import DatabaseManager
    payload = request.get_json(silent=True) or {}
    status = payload.get("status")
    note = str(payload.get("resolution_note") or "").strip()[:2000] or None
    if status not in {"open", "planned", "resolved", "dismissed"}:
        return jsonify({"error": {"code": "validation_error", "message": "Statut invalide"}}), 422
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute("""
            UPDATE unanswered_questions SET status=%s,resolution_note=%s,
                resolved_at=IF(%s IN ('resolved','dismissed'),NOW(),NULL)
            WHERE id=%s
        """, (status, note, status, item_id))
        if cursor.rowcount == 0:
            return jsonify({"error": {"code": "not_found", "message": "Question introuvable"}}), 404
    return jsonify({"success": True})


@v1_bp.get("/admin/runs")
@admin_required
def admin_runs():
    from backend.utils.database import DatabaseManager
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute("SELECT * FROM scrape_runs ORDER BY id DESC LIMIT 30")
        scrapes = cursor.fetchall()
        cursor.execute("SELECT * FROM ingestion_runs ORDER BY id DESC LIMIT 30")
        ingestion = cursor.fetchall()
        cursor.execute("SELECT * FROM evaluation_runs ORDER BY id DESC LIMIT 30")
        evaluations = cursor.fetchall()
    return jsonify({
        "scrapes": scrapes, "ingestion": ingestion, "evaluations": evaluations
    })


@v1_bp.get("/admin/review-queue")
@admin_required
def admin_review_queue():
    from backend.utils.database import DatabaseManager
    with DatabaseManager().get_cursor() as cursor:
        cursor.execute(
            """
            SELECT mf.*, cm.content answer, c.user_message question
            FROM message_feedback mf
            JOIN conversation_messages cm ON cm.id=mf.message_id
            JOIN conversations c ON c.id=cm.conversation_id
            WHERE mf.category != 'helpful' OR mf.rating < 3
            ORDER BY mf.updated_at DESC LIMIT 100
            """
        )
        items = cursor.fetchall()
    return jsonify({"items": items})
