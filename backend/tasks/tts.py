"""Local XTTS-v2 synthesis task with one model instance per worker."""

import logging
import os
import time
import uuid
from pathlib import Path

from celery.signals import worker_process_init
from backend.tts_worker import celery_app

logger = logging.getLogger(__name__)
_model = None


def _speech_excerpt(text):
    """Keep local CPU synthesis interactive while the full answer stays visible."""
    clean = " ".join(str(text or "").split())
    limit = max(120, int(os.getenv("XTTS_MAX_CHARS", "220")))
    if len(clean) <= limit:
        return clean
    candidate = clean[:limit]
    boundary = max(candidate.rfind(". "), candidate.rfind("؟ "), candidate.rfind("! "))
    if boundary >= int(limit * 0.55):
        candidate = candidate[:boundary + 1]
    else:
        word_boundary = candidate.rfind(" ")
        if word_boundary > 0:
            candidate = candidate[:word_boundary]
        candidate += "…"
    return candidate


def _get_model():
    global _model
    if _model is None:
        import torch
        from TTS.api import TTS

        torch.set_num_threads(max(1, int(os.getenv("XTTS_CPU_THREADS", "4"))))
        model_name = os.getenv(
            "XTTS_MODEL", "tts_models/multilingual/multi-dataset/xtts_v2"
        )
        logger.info("Loading local XTTS model=%s", model_name)
        _model = TTS(model_name=model_name, progress_bar=False).to("cpu")
    return _model


def _speaker(model):
    requested = os.getenv("XTTS_SPEAKER", "").strip()
    speakers = list(getattr(model, "speakers", None) or [])
    if requested:
        if speakers and requested not in speakers:
            raise ValueError("Configured XTTS speaker does not exist")
        return requested
    if not speakers:
        raise RuntimeError("XTTS model has no built-in speakers")
    return speakers[0]


@worker_process_init.connect
def preload_xtts(**_kwargs):
    """Pay the expensive model-load cost before the worker accepts jobs."""
    if os.getenv("PRELOAD_XTTS_MODEL", "true").lower() == "true":
        logger.info("Preloading XTTS model before accepting speech jobs")
        _get_model()
        logger.info("XTTS model ready")


@celery_app.task(name="backend.tasks.tts.synthesize_speech")
def synthesize_speech(text, language):
    started = time.perf_counter()
    original_text = " ".join(str(text or "").split())
    text = _speech_excerpt(original_text)
    shared = Path(os.getenv("VOICE_SHARED_DIR", "/shared/voice"))
    shared.mkdir(parents=True, exist_ok=True)
    for stale in shared.glob("tts-*.wav"):
        try:
            if time.time() - stale.stat().st_mtime > 3600:
                stale.unlink()
        except OSError:
            pass

    audio_id = uuid.uuid4().hex
    path = shared / f"tts-{audio_id}.wav"
    model = _get_model()
    normalized_language = "fr" if language.startswith("fr") else "ar"
    try:
        import torch
        with torch.inference_mode():
            model.tts_to_file(
                text=text,
                language=normalized_language,
                speaker=_speaker(model),
                file_path=str(path),
                split_sentences=False,
            )
        if not path.exists() or path.stat().st_size == 0:
            raise RuntimeError("XTTS produced empty audio")
        return {
            "audio_id": audio_id,
            "language": normalized_language,
            "spoken_text": text,
            "truncated": len(text) < len(original_text),
            "latency_ms": round((time.perf_counter() - started) * 1000),
        }
    except Exception:
        path.unlink(missing_ok=True)
        raise
