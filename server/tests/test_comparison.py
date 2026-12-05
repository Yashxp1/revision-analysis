from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from unittest import TestCase

import pymupdf
from app.services.comparison import compare_drawings

SAMPLES = Path(__file__).resolve().parents[2] / "samples"
LOCAL = Path(__file__).resolve().parents[1] / ".local"


class ComparisonTests(TestCase):
    def compare(self, revised_name: str) -> dict:
        LOCAL.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=LOCAL) as temp:
            run = Path(temp)
            copyfile(SAMPLES / "original.pdf", run / "original.pdf")
            copyfile(SAMPLES / revised_name, run / "revised.pdf")
            return compare_drawings(run)

    def test_identical_pages_have_no_changes(self):
        result = self.compare("original.pdf")
        self.assertEqual(result["changes"], [])

    def test_shifted_page_has_no_content_changes(self):
        result = self.compare("shifted-unchanged.pdf")
        self.assertEqual(result["changes"], [])

    def test_changed_width_is_found_at_the_note(self):
        result = self.compare("revised.pdf")
        self.assertEqual(len(result["changes"]), 1)

        with pymupdf.open(SAMPLES / "revised.pdf") as pdf:
            page = pdf[0]
            note = page.search_for("800 mm")[0]
            x0, x1 = note.x0 / page.rect.width, note.x1 / page.rect.width
            y0, y1 = note.y0 / page.rect.height, note.y1 / page.rect.height

        box = result["changes"][0]["bbox"]
        overlaps_note = (
            box["x"] < x1
            and box["x"] + box["width"] > x0
            and box["y"] < y1
            and box["y"] + box["height"] > y0
        )
        self.assertTrue(overlaps_note)