"""Wortlisten fuer Lehrkraefte: anlegen, ansehen, bearbeiten, loeschen."""
import re
import sqlite3
import tempfile
import unittest
from pathlib import Path

from grundschul_woerterbuch import create_app
from grundschul_woerterbuch.db import init_db
from scripts.import_words import clear_tables


class WordListTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.db = base / "test.sqlite3"
        init_db(str(self.db))
        connection = sqlite3.connect(self.db)
        for lemma, syllables, pos in [("Kind", "Kind", "Nomen"), ("Baum", "Baum", "Nomen"), ("fahren", "fah-ren", "Verb")]:
            cursor = connection.execute(
                "INSERT INTO words (lemma, normalized_lemma, part_of_speech, syllables) VALUES (?, ?, ?, ?)",
                (lemma, lemma.lower(), pos, syllables),
            )
            if lemma == "Kind":
                connection.execute(
                    "INSERT INTO noun_forms (word_id, article, singular_form, plural_form) VALUES (?, 'das', 'Kind', 'Kinder')",
                    (cursor.lastrowid,),
                )
        connection.commit()
        connection.close()
        app = create_app({
            "TESTING": True, "SECRET_KEY": "x" * 40, "DATABASE": str(self.db), "IMPORT_DIR": str(base / "import"),
            "MEDIA_IMAGE_DIR": str(base / "images"), "SYMBOLS_FILE": str(Path(base) / "keine-symbole.json"), "MEDIA_AUDIO_DIR": str(base / "audio"),
            "HANDWRITING_UPLOAD_DIR": str(base / "uploads"), "HANDWRITING_MODE": "mock",
            "SESSION_COOKIE_SECURE": False,
        })
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def csrf(self, path):
        html = self.client.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def create(self, words="Kinder\nBaum, fahren; Quatschwort", title="Woche 12"):
        token = self.csrf("/liste/neu")
        response = self.client.post("/liste/neu", data={"csrf_token": token, "title": title, "words": words})
        self.assertEqual(response.status_code, 302)
        return response.headers["Location"]

    def test_create_view_and_api(self):
        edit_path = self.create()
        page = self.client.get(edit_path).get_data(as_text=True)
        self.assertIn("Nicht im Wörterbuch gefunden: Quatschwort", page)
        self.assertIn("<svg", page)
        public_path = re.search(r'href="https?://[^/"]+(/liste/[^"/]+)"', page).group(1)
        view = self.client.get(public_path).get_data(as_text=True)
        self.assertIn("Woche 12", view)
        self.assertIn("fah", view)
        data = self.client.get("/api" + public_path).get_json()
        self.assertEqual([w["lemma"] for w in data["words"]], ["Kind", "Baum", "fahren"])

    def test_post_without_csrf_is_rejected(self):
        response = self.client.post("/liste/neu", data={"title": "x", "words": "Baum"})
        self.assertEqual(response.status_code, 403)

    def test_edit_and_delete(self):
        edit_path = self.create()
        token = self.csrf(edit_path)
        self.client.post(edit_path, data={"csrf_token": token, "title": "Neu", "words": "Baum"})
        page = self.client.get(edit_path).get_data(as_text=True)
        self.assertIn("Neu", page)
        public_path = re.search(r'href="https?://[^/"]+(/liste/[^"/]+)"', page).group(1)
        self.assertEqual([w["lemma"] for w in self.client.get("/api" + public_path).get_json()["words"]], ["Baum"])
        self.client.post(edit_path, data={"csrf_token": token, "action": "delete"})
        self.assertEqual(self.client.get(edit_path).status_code, 404)
        self.assertEqual(self.client.get(public_path).status_code, 404)

    def test_exercise_pages(self):
        edit_path = self.create()
        page = self.client.get(edit_path).get_data(as_text=True)
        public_id = re.search(r'href="https?://[^/"]+/liste/([^"/]+)"', page).group(1)
        for mode in ("luecke", "merken", "silben"):
            response = self.client.get(f"/ueben?liste={public_id}&modus={mode}")
            self.assertEqual(response.status_code, 200)
        self.assertIn("exercise-data", self.client.get(f"/ueben?liste={public_id}&modus=merken").get_data(as_text=True))
        self.assertEqual(self.client.get("/ueben").status_code, 200)
        self.assertEqual(self.client.get("/ueben?liste=gibtsnicht").status_code, 404)

    def test_unknown_edit_token_is_404(self):
        self.assertEqual(self.client.get("/liste/bearbeiten/falsch").status_code, 404)

    def test_lists_survive_dictionary_rebuild(self):
        edit_path = self.create()
        connection = sqlite3.connect(self.db)
        clear_tables(connection)
        connection.commit()
        connection.close()
        self.assertEqual(self.client.get(edit_path).status_code, 200)


if __name__ == "__main__":
    unittest.main()
