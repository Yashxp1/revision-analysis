import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app


RUN_ID = "74e60b28a8a94f3fb67844eb62dae585"


class FakeClient:
    def __init__(self, interaction):
        self.interactions = SimpleNamespace(create=interaction)

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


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

    def post_question(self):
        return self.client.post(
            f"/api/analyses/{RUN_ID}/questions",
            json={"change_id": 1, "question": "What changed here?"},
        )

    def test_question_sends_both_crops_and_returns_answer(self):
        def create(**kwargs):
            self.assertEqual(
                [part["type"] for part in kwargs["input"]].count("image"), 2
            )
            return SimpleNamespace(output_text=json.dumps({
                "answer": "The note changed.",
                "evidence": ["The revised crop has different text."],
                "uncertain": False,
            }))

        with (
            patch("app.api.questions.RUNS_DIR", self.runs_dir),
            patch("app.api.questions.crop_as_base64", return_value="image-data"),
            patch("app.api.questions.genai.Client", return_value=FakeClient(create)),
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
        ):
            response = self.post_question()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["answer"], "The note changed.")

    def test_upstream_busy_error_is_actionable(self):
        class UpstreamBusy(Exception):
            status_code = 503

        def create(**_kwargs):
            raise UpstreamBusy("temporary high demand")

        with (
            patch("app.api.questions.RUNS_DIR", self.runs_dir),
            patch("app.api.questions.crop_as_base64", return_value="image-data"),
            patch("app.api.questions.genai.Client", return_value=FakeClient(create)),
            patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}),
        ):
            response = self.post_question()

        self.assertEqual(response.status_code, 502)
        self.assertEqual(
            response.json()["detail"],
            "Gemini is temporarily busy. Try again shortly.",
        )
