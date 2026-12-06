import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app.main import app

RUN_ID = "74e60b28a8a94f3fb67844eb62dae585"
QUESTION_URL = f"/api/analyses/{RUN_ID}/questions"
OLLAMA_REQUEST = httpx.Request("POST", "http://127.0.0.1:11434/api/chat")


class FakeClient:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.payload = None

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def post(self, _url, *, json):
        self.payload = json
        if self.error:
            raise self.error
        return self.response


class QuestionTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.runs_dir = Path(self.temp.name)
        run_dir = self.runs_dir / RUN_ID
        run_dir.mkdir()
        (run_dir / "comparison.json").write_text(
            json.dumps({"changes": [{"id": 1, "bbox": {
                "x": 0.1, "y": 0.2, "width": 0.1, "height": 0.1,
            }}]}),
            encoding="utf-8",
        )
        self.client = TestClient(app)

    def post_question(self, fake):
        with (
            patch("app.api.questions.RUNS_DIR", self.runs_dir),
            patch("app.api.questions.crop_as_base64", return_value="image-data"),
            patch("app.api.questions.httpx.Client", return_value=fake),
        ):
            return self.client.post(
                QUESTION_URL,
                json={"change_id": 1, "question": "What changed here?"},
            )

    def test_question_sends_both_crops_and_returns_answer(self):
        fake = FakeClient(httpx.Response(
            200,
            json={"message": {"content": json.dumps({
                "answer": "The note changed.",
                "evidence": ["The revised crop has different text."],
                "uncertain": False,
            })}},
            request=OLLAMA_REQUEST,
        ))

        response = self.post_question(fake)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["answer"], "The note changed.")
        self.assertEqual(fake.payload["model"], "qwen3-vl:4b-instruct")
        self.assertEqual(len(fake.payload["messages"][0]["images"]), 2)
        self.assertFalse(fake.payload["stream"])

    def test_missing_model_has_actionable_error(self):
        fake = FakeClient(httpx.Response(
            404,
            json={"error": "model not found"},
            request=OLLAMA_REQUEST,
        ))

        response = self.post_question(fake)

        self.assertEqual(response.status_code, 502)
        self.assertIn("ollama pull", response.json()["detail"])

    def test_ollama_not_running_has_actionable_error(self):
        fake = FakeClient(error=httpx.ConnectError("connection refused", request=OLLAMA_REQUEST))

        response = self.post_question(fake)

        self.assertEqual(response.status_code, 503)
        self.assertIn("Ollama is not running", response.json()["detail"])
