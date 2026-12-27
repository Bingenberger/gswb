"""Schreibproben (Handschrift-Check) werden nur ausgewertet, nie öffentlich abgelegt."""
import io
import tempfile
import unittest
from pathlib import Path

from grundschul_woerterbuch import create_app
from grundschul_woerterbuch.db import init_db

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64


class WritingCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        db = base / "test.sqlite3"
        init_db(str(db))
        self.uploads = base / "uploads"
        app = create_app({
            "TESTING": True, "SECRET_KEY": "x" * 40, "DATABASE": str(db), "IMPORT_DIR": str(base / "import"),
            "MEDIA_IMAGE_DIR": str(base / "images"), "SYMBOLS_FILE": str(Path(base) / "keine-symbole.json"), "MEDIA_AUDIO_DIR": str(base / "audio"),
            "HANDWRITING_UPLOAD_DIR": str(self.uploads), "HANDWRITING_MODE": "mock",
        })
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def post(self, data, name="probe.png"):
        return self.client.post("/writing-check", data={"image": (io.BytesIO(data), name)},
                                content_type="multipart/form-data")

    def stored(self):
        return [p for p in self.uploads.rglob("*") if p.is_file()] if self.uploads.exists() else []

    def test_sample_is_shown_but_never_stored(self):
        response = self.post(PNG)
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('src="data:image/png;base64,', page)
        self.assertNotIn("/static/uploads/", page)
        self.assertEqual(self.stored(), [])

    def test_non_image_is_refused(self):
        page = self.post(b"<html><script>alert(1)</script></html>", "x.png").get_data(as_text=True)
        self.assertIn("kein Bild", page)
        self.assertEqual(self.stored(), [])

    def test_oversized_upload_is_refused(self):
        page = self.post(PNG + b"\x00" * (10 * 1024 * 1024)).get_data(as_text=True)
        self.assertIn("zu groß", page)
        self.assertEqual(self.stored(), [])


if __name__ == "__main__":
    unittest.main()
