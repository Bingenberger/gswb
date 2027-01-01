"""Was das Image mitbringt: Dateien, die nicht unter /app/data liegen dürfen (dort liegt ein Volume).
Run: python -m unittest discover -s tests"""
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


class EssayFieldsFileTest(unittest.TestCase):
    def test_essay_fields_file_comes_from_environment(self):
        from grundschul_woerterbuch import create_app
        with tempfile.TemporaryDirectory() as tmp:
            fields = Path(tmp) / "wortfelder.json"
            fields.write_text(json.dumps([{"lemma": "sagen", "einleitung": "", "gruppen": []}]), encoding="utf-8")
            with mock.patch.dict(os.environ, {"ESSAY_FIELDS_FILE": str(fields)}):
                app = create_app({"TESTING": True, "DATABASE": str(Path(tmp) / "db.sqlite3"), "AUTO_INIT_DB": True,
                                  "MEDIA_IMAGE_DIR": tmp, "MEDIA_AUDIO_DIR": tmp, "HANDWRITING_UPLOAD_DIR": tmp,
                                  "SECRET_KEY": "x" * 32, "HANDWRITING_MODE": "mock"})
            self.assertEqual(app.config["ESSAY_FIELDS_FILE"], str(fields))


class DockerImageTest(unittest.TestCase):
    def setUp(self):
        self.dockerfile = (ROOT / "Dockerfile").read_text()
        self.ignore = (ROOT / ".dockerignore").read_text().splitlines()

    def test_essay_fields_are_shipped_outside_the_data_volume(self):
        self.assertIn("!data/wortfelder_aufsatz.json", self.ignore)
        self.assertRegex(self.dockerfile, r"COPY data/wortfelder_aufsatz\.json \./seed/")
        self.assertRegex(self.dockerfile, r"ESSAY_FIELDS_FILE=/app/seed/wortfelder_aufsatz\.json")

    def test_audio_is_shipped_in_the_image_and_not_masked_by_a_volume(self):
        self.assertIn("!audio/*.mp3", self.ignore)
        self.assertRegex(self.dockerfile, r"COPY audio \./static/audio")
        compose = (ROOT / "docker-compose.yml").read_text()
        self.assertNotIn("/app/static/audio", compose)
        self.assertIsNone(re.search(r"^  audio:", compose, re.M))

    def test_every_word_has_its_audio_in_the_repository(self):
        tracked = {p.name for p in (ROOT / "audio").glob("*.mp3")}
        missing = [json.loads(f.read_text(encoding="utf-8")).get("audio_datei")
                   for f in (ROOT / "data/import_words").glob("*.json")]
        missing = [name for name in missing if name and name not in tracked]
        self.assertEqual(missing[:10], [])


if __name__ == "__main__":
    unittest.main()
