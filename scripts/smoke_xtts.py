"""One-time deployed-worker smoke test for local XTTS."""

from pathlib import Path

from backend.tts_worker import celery_app


def run(text, language):
    result = celery_app.send_task(
        "backend.tasks.tts.synthesize_speech",
        args=[text, language],
        queue="tts",
    )
    payload = result.get(timeout=600)
    audio_path = Path("/shared/voice") / f"tts-{payload['audio_id']}.wav"
    size = audio_path.stat().st_size
    audio_path.unlink()
    print(language, payload["latency_ms"], size)


run("Bonjour, je suis TounBot.", "fr-FR")
run("مرحبا، أنا تون بوت.", "ar-TN")
