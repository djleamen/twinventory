import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

os.environ.setdefault("ELASTICSEARCH_URL", "http://localhost:9200")
os.environ.setdefault("ELASTICSEARCH_API_KEY", "test-key")
os.environ.setdefault("OPENAI_API_KEY", "test-key")

import main
from routers import inventory, speech


class InventoryUploadLimitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(main.app)

    @patch("routers.inventory.remove_background")
    def test_rejects_non_image_uploads_before_processing(self, remove_background) -> None:
        response = self.client.post(
            "/inventory/upload",
            params={"user_id": "u1"},
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )

        self.assertEqual(response.status_code, 415)
        remove_background.assert_not_called()

    @patch("routers.inventory.remove_background")
    def test_rejects_oversized_images_before_processing(self, remove_background) -> None:
        with patch.object(inventory, "MAX_UPLOAD_BYTES", 8):
            response = self.client.post(
                "/inventory/upload",
                params={"user_id": "u1"},
                files={"file": ("big.png", b"x" * 9, "image/png")},
            )

        self.assertEqual(response.status_code, 413)
        remove_background.assert_not_called()

    @patch("routers.inventory.remove_background")
    def test_rejects_empty_uploads(self, remove_background) -> None:
        response = self.client.post(
            "/inventory/upload",
            params={"user_id": "u1"},
            files={"file": ("empty.png", b"", "image/png")},
        )

        self.assertEqual(response.status_code, 400)
        remove_background.assert_not_called()


class TranscribeLimitTests(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(main.app)

    @patch("routers.speech.transcribe_audio", return_value="red dress")
    def test_forwards_audio_within_the_limit(self, transcribe_audio) -> None:
        response = self.client.post(
            "/speech/transcribe",
            files={"audio": ("clip.webm", b"abc", "audio/webm")},
        )

        self.assertEqual(response.json(), {"text": "red dress"})
        transcribe_audio.assert_called_once_with(b"abc", "clip.webm", "audio/webm")

    @patch("routers.speech.transcribe_audio")
    def test_rejects_oversized_audio(self, transcribe_audio) -> None:
        with patch.object(speech, "MAX_AUDIO_BYTES", 2):
            response = self.client.post(
                "/speech/transcribe",
                files={"audio": ("clip.webm", b"abc", "audio/webm")},
            )

        self.assertEqual(response.status_code, 413)
        transcribe_audio.assert_not_called()


if __name__ == "__main__":
    unittest.main()
