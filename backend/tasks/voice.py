"""Local faster-whisper task; raw audio is always deleted."""

import os
import subprocess
import tempfile
import time

from backend.extensions import celery_app
from backend.utils.config import WHISPER_COMPUTE_TYPE, WHISPER_MODEL

_model = None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel
        _model = WhisperModel(
            WHISPER_MODEL, device="cpu", compute_type=WHISPER_COMPUTE_TYPE,
            cpu_threads=max(1, int(os.getenv("WHISPER_CPU_THREADS", "4"))),
        )
    return _model


@celery_app.task(name="backend.tasks.voice.transcribe_audio")
def transcribe_audio(path, language_hint=None):
    started = time.perf_counter()
    normalized = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
    normalized.close()
    try:
        duration_result = subprocess.run(
            [
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1", path,
            ],
            check=True, capture_output=True, text=True, timeout=10,
        )
        if float(duration_result.stdout.strip()) > 60:
            raise ValueError("Audio duration exceeds 60 seconds")
        subprocess.run(
            [
                "ffmpeg", "-y", "-i", path, "-ac", "1", "-ar", "16000",
                normalized.name,
            ],
            check=True, capture_output=True, timeout=75,
        )
        language = {"ar-TN": "ar", "fr-FR": "fr"}.get(language_hint, language_hint)
        segments, info = _get_model().transcribe(
            normalized.name,
            language=language if language in {"ar", "fr", "en"} else None,
            vad_filter=True,
            # Beam 5 is disproportionately slow on a CPU-only VPS. Beam 1 keeps
            # multilingual accuracy acceptable while cutting interactive delay.
            beam_size=max(1, int(os.getenv("WHISPER_BEAM_SIZE", "1"))),
            best_of=1,
            condition_on_previous_text=False,
            vad_parameters={
                "min_silence_duration_ms": 350,
                "speech_pad_ms": 180,
            },
        )
        collected = list(segments)
        text = " ".join(segment.text.strip() for segment in collected).strip()
        confidence = (
            sum(max(0.0, 1.0 - segment.no_speech_prob) for segment in collected)
            / len(collected) if collected else 0.0
        )
        return {
            "transcription": text,
            "language": info.language,
            "duration": info.duration,
            "confidence": round(confidence, 3),
            "latency_ms": round((time.perf_counter() - started) * 1000),
        }
    finally:
        for candidate in (path, normalized.name):
            try:
                os.remove(candidate)
            except FileNotFoundError:
                pass
