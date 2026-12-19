"""Wortfelder für den Aufsatz (sagen, gehen, ...). Run: python -m unittest discover -s tests"""
import sqlite3
import tempfile
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_homographs import make_app  # noqa: E402

WORDS = [
    ("sagen", "Verb", "Wenn du etwas sagst, sprichst du."),
    ("flüstern", "Verb", "Ganz leise sprechen."),
    ("rufen", "Verb", "Laut sprechen."),
    ("antworten", "Verb", "Auf eine Frage etwas sagen."),
]


def add_relation(db, source, target, kind="word_field"):
    connection = sqlite3.connect(db)
    ids = dict(connection.execute("SELECT lemma, id FROM words"))
    connection.execute(
        "INSERT INTO relations (source_word_id, target_word_id, relation_type) VALUES (?, ?, ?)",
        (ids[source], ids[target], kind),
    )
    connection.commit()
    connection.close()


class IncomingFieldTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = make_app(Path(self.tmp.name), WORDS)
        db = Path(self.tmp.name) / "app.sqlite3"
        add_relation(db, "flüstern", "sagen")
        add_relation(db, "rufen", "sagen")
        add_relation(db, "antworten", "sagen", "synonym")
        add_relation(db, "sagen", "rufen")

    def tearDown(self):
        self.tmp.cleanup()

    def test_word_page_shows_words_pointing_to_it(self):
        payload = self.client.get("/api/word/sagen").get_json()
        own = payload["word_field_boxes"][0]
        self.assertEqual(own["field_lemma"], "sagen")
        self.assertEqual(own["related_words"], ["antworten", "flüstern", "rufen"])
        html = self.client.get("/word/sagen").get_data(as_text=True)
        self.assertIn('href="/word/fl%C3%BCstern"', html)

    def test_word_without_incoming_has_no_own_box(self):
        boxes = self.client.get("/api/word/flüstern").get_json()["word_field_boxes"]
        self.assertEqual([box["field_lemma"] for box in boxes], ["sagen"])


if __name__ == "__main__":
    unittest.main()
