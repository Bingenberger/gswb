"""Fehler melden und Druckmaterial aus Wortlisten."""
import re
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path

from grundschul_woerterbuch import create_app
from grundschul_woerterbuch.db import init_db


class ReportAndMaterialTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.db = base / "test.sqlite3"
        init_db(str(self.db))
        connection = sqlite3.connect(self.db)
        for lemma, syllables, pos, sentence, category in [
            ("Hund", "Hund", "Nomen", "Der Hund bellt.", "Verlängerungswort"),
            ("Mutter", "Mut-ter", "Nomen", "Meine Mutter lacht.", "Kürzezeichen"),
            ("rot", "rot", "Adjektiv", "Die Ampel ist rot.", None),
        ]:
            cursor = connection.execute(
                "INSERT INTO words (lemma, normalized_lemma, part_of_speech, syllables, example_sentence) VALUES (?, ?, ?, ?, ?)",
                (lemma, lemma.lower(), pos, syllables, sentence),
            )
            if pos == "Nomen":
                plural = "die Hunde" if lemma == "Hund" else "die Mütter"
                article = "der" if lemma == "Hund" else "die"
                connection.execute(
                    "INSERT INTO noun_forms (word_id, article, singular_form, plural_form) VALUES (?, ?, ?, ?)",
                    (cursor.lastrowid, article, lemma, plural),
                )
            if category:
                connection.execute("INSERT INTO spelling_categories (word_id, category) VALUES (?, ?)", (cursor.lastrowid, category))
        connection.commit()
        connection.close()
        self.app = create_app({
            "TESTING": True, "SECRET_KEY": "x" * 40, "DATABASE": str(self.db), "IMPORT_DIR": str(base / "import"),
            "MEDIA_IMAGE_DIR": str(base / "images"), "SYMBOLS_FILE": str(Path(base) / "keine-symbole.json"), "MEDIA_AUDIO_DIR": str(base / "audio"),
            "HANDWRITING_UPLOAD_DIR": str(base / "uploads"), "HANDWRITING_MODE": "mock",
            "SESSION_COOKIE_SECURE": False, "EDITOR_USERNAME": "lehrer",
        })
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def csrf(self, path):
        html = self.client.get(path).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)

    def reports(self):
        with sqlite3.connect(self.db) as connection:
            return connection.execute("SELECT lemma, kind, message, done FROM word_reports").fetchall()

    def test_report_is_stored(self):
        self.assertIn("/word/Hund/melden", self.client.get("/word/Hund").get_data(as_text=True))
        token = self.csrf("/word/Hund/melden")
        response = self.client.post("/word/Hund/melden", data={
            "csrf_token": token, "kind": "erklaerung", "message": "Die Erklärung passt nicht.", "website": "",
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.reports(), [("Hund", "erklaerung", "Die Erklärung passt nicht.", 0)])

    def test_report_rejects_missing_csrf_and_honeypot(self):
        response = self.client.post("/word/Hund/melden", data={"kind": "sonstiges", "message": "x"})
        self.assertEqual(response.status_code, 403)
        token = self.csrf("/word/Hund/melden")
        self.client.post("/word/Hund/melden", data={
            "csrf_token": token, "kind": "sonstiges", "message": "Spam", "website": "http://spam",
        })
        self.assertEqual(self.reports(), [])
        self.assertEqual(self.client.get("/word/Gibtsnicht/melden").status_code, 404)

    def test_review_requires_login_and_can_close(self):
        self.assertEqual(self.client.get("/review/meldungen").status_code, 401)
        token = self.csrf("/word/Hund/melden")
        self.client.post("/word/Hund/melden", data={"csrf_token": token, "kind": "bild", "message": "Falsches Bild"})
        with self.client.session_transaction() as session:
            session.update(editor="lehrer", editor_expires=time.time() + 3600, editor_csrf="tok")
        page = self.client.get("/review/meldungen").get_data(as_text=True)
        self.assertIn("Falsches Bild", page)
        self.assertEqual(self.client.post("/review/meldungen", data={"id": 1}).status_code, 403)
        self.client.post("/review/meldungen", data={"csrf_token": "tok", "id": 1})
        self.assertEqual(self.reports()[0][3], 1)
        self.assertNotIn("Falsches Bild", self.client.get("/review/meldungen").get_data(as_text=True))
        self.client.post("/review/meldungen", data={"csrf_token": "tok", "id": 1, "action": "delete"})
        self.assertEqual(self.reports(), [])

    def test_material_pages(self):
        token = self.csrf("/liste/neu")
        edit_path = self.client.post("/liste/neu", data={"csrf_token": token, "title": "Tiere", "words": "Hund\nMutter\nrot"}).headers["Location"]
        edit_page = self.client.get(edit_path).get_data(as_text=True)
        material = re.search(r'href="(/liste/[^"/]+/material)/wortkarten"', edit_page).group(1)
        cards = self.client.get(material + "/wortkarten").get_data(as_text=True)
        self.assertIn("Mut</span>", cards)
        self.assertIn("der", cards)
        gaps = self.client.get(material + "/luecken").get_data(as_text=True)
        self.assertIn("Hun<span class=\"gap-box\"></span>", gaps)
        self.assertIn("Lösung", gaps)
        sort = self.client.get(material + "/sortieren").get_data(as_text=True)
        self.assertIn("Verlängerungswort", sort)
        self.assertIn("Kürzezeichen", sort)
        self.assertIn("Meine Mutter lacht.", self.client.get(material + "/diktat").get_data(as_text=True))
        self.assertEqual(self.client.get(material + "/unbekannt").status_code, 404)
        self.assertEqual(self.client.get("/liste/gibtsnicht/material/silben").status_code, 404)


if __name__ == "__main__":
    unittest.main()
