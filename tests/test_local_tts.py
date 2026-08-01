import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

os.environ.setdefault("RATELIMIT_STORAGE_URI", "memory://")
os.environ.setdefault("SESSION_TYPE", "filesystem")

from backend.tasks import tts


class LocalTtsTests(unittest.TestCase):
    def setUp(self):
        tts._model = None

    def test_selects_requested_or_default_speaker(self):
        model = Mock(speakers=["speaker-a", "speaker-b"])
        with patch.dict(os.environ, {"XTTS_SPEAKER": ""}):
            self.assertEqual(tts._speaker(model), "speaker-a")
        with patch.dict(os.environ, {"XTTS_SPEAKER": "speaker-b"}):
            self.assertEqual(tts._speaker(model), "speaker-b")

    def test_rejects_unknown_speaker(self):
        model = Mock(speakers=["speaker-a"])
        with patch.dict(os.environ, {"XTTS_SPEAKER": "missing"}):
            with self.assertRaises(ValueError):
                tts._speaker(model)

    def test_limits_long_cpu_synthesis_to_a_readable_excerpt(self):
        text = ("Cette réponse contient une première phrase utile. " * 20).strip()
        with patch.dict(os.environ, {"XTTS_MAX_CHARS": "180"}):
            excerpt = tts._speech_excerpt(text)
        self.assertLessEqual(len(excerpt), 180)
        self.assertTrue(excerpt.endswith(".") or excerpt.endswith("…"))

    def test_synthesizes_arabic_to_ephemeral_wav(self):
        model = Mock(speakers=["speaker-a"])

        def write_audio(**kwargs):
            Path(kwargs["file_path"]).write_bytes(b"RIFF-local-audio")

        model.tts_to_file.side_effect = write_audio
        with tempfile.TemporaryDirectory() as shared, patch.dict(os.environ, {
            "VOICE_SHARED_DIR": shared,
            "XTTS_SPEAKER": "",
        }), patch("backend.tasks.tts._get_model", return_value=model):
            result = tts.synthesize_speech.run("مرحبا", "ar-TN")
            output = Path(shared) / f"tts-{result['audio_id']}.wav"
            self.assertTrue(output.is_file())
            self.assertEqual(result["language"], "ar")
            self.assertEqual(
                model.tts_to_file.call_args.kwargs["speaker"], "speaker-a"
            )


if __name__ == "__main__":
    unittest.main()
