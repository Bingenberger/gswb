"""Gleiche Schreibung, verschiedene Wörter (arm/Arm). Run: python -m unittest discover -s tests"""
import sqlite3
import tempfile
import unittest
from pathlib import Path

from grundschul_woerterbuch.db import init_db

OLD_WORDS_TABLE = """
CREATE TABLE words (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    lemma TEXT NOT NULL UNIQUE,
    normalized_lemma TEXT NOT NULL UNIQUE,
    part_of_speech TEXT NOT NULL,
    syllables TEXT,
    example_sentence TEXT,
    definition TEXT,
    spelling_strategy TEXT,
    image_filename TEXT,
    audio_filename TEXT,
    grade_level TEXT,
    basic_vocabulary TEXT
);
"""


def insert(connection, lemma, pos):
    return connection.execute(
        "INSERT INTO words (lemma, normalized_lemma, part_of_speech) VALUES (?, ?, ?)",
        (lemma, lemma.lower(), pos),
    ).lastrowid


class HomographDatabaseTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.sqlite3"

    def tearDown(self):
        self.tmp.cleanup()

    def test_init_db_allows_same_normalized_lemma(self):
        init_db(str(self.db))
        connection = sqlite3.connect(self.db)
        insert(connection, "arm", "Adjektiv")
        insert(connection, "Arm", "Nomen")
        with self.assertRaises(sqlite3.IntegrityError):
            insert(connection, "Arm", "Nomen")
        connection.close()

    def test_migration_keeps_ids_and_relations(self):
        connection = sqlite3.connect(self.db)
        connection.executescript(OLD_WORDS_TABLE)
        connection.close()
        init_db(str(self.db))  # legt die übrigen Tabellen an, migriert words
        connection = sqlite3.connect(self.db)
        connection.execute("PRAGMA foreign_keys = ON")
        # Zustand vor der Migration nachbauen: alte Tabelle mit Daten
        connection.executescript("PRAGMA foreign_keys = OFF; DROP TABLE words;" + OLD_WORDS_TABLE)
        hand = insert(connection, "Hand", "Nomen")
        arm = insert(connection, "Arm", "Nomen")
        connection.execute(
            "INSERT INTO relations (source_word_id, target_word_id, relation_type) VALUES (?, ?, 'word_field')",
            (hand, arm),
        )
        list_id = connection.execute(
            "INSERT INTO word_lists (public_id, edit_token_hash, title, created_at, updated_at)"
            " VALUES ('p', 'h', 't', 'now', 'now')"
        ).lastrowid
        connection.execute("INSERT INTO word_list_items (list_id, position, lemma) VALUES (?, 0, 'Arm')", (list_id,))
        connection.commit()
        connection.close()

        init_db(str(self.db))
        init_db(str(self.db))

        connection = sqlite3.connect(self.db)
        ids = dict(connection.execute("SELECT lemma, id FROM words").fetchall())
        self.assertEqual(ids, {"Hand": hand, "Arm": arm})
        self.assertEqual(
            connection.execute("SELECT source_word_id, target_word_id FROM relations").fetchall(), [(hand, arm)]
        )
        self.assertEqual(connection.execute("SELECT lemma FROM word_list_items").fetchall(), [("Arm",)])
        insert(connection, "arm", "Adjektiv")
        self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
        connection.close()


REPO = Path(__file__).resolve().parent.parent


def run_import(import_dir, database):
    import subprocess
    import sys
    base = Path(database).parent
    return subprocess.run(
        [sys.executable, str(REPO / "scripts" / "import_words.py"), "--rebuild",
         "--database", str(database), "--import-dir", str(import_dir),
         "--missing-relations-file", str(base / "m.txt"),
         "--missing-relations-report", str(base / "m.json"),
         "--missing-relations-next-file", str(base / "n.txt")],
        capture_output=True, text=True, cwd=REPO,
    )


def word_json(lemma, wortart):
    import json
    source = {"Nomen": "arm.json", "Adjektiv": "lang.json"}[wortart]
    payload = json.loads((REPO / "data" / "import_words" / source).read_text(encoding="utf-8"))
    payload["lemma"] = lemma
    payload["beziehungen"] = []
    return json.dumps(payload, ensure_ascii=False)


class HomographImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name)
        self.words = self.base / "words"
        self.words.mkdir()
        self.db = self.base / "test.sqlite3"

    def tearDown(self):
        self.tmp.cleanup()

    def test_import_accepts_homographs_with_other_pos(self):
        (self.words / "arm.json").write_text(word_json("Arm", "Nomen"), encoding="utf-8")
        (self.words / "arm-adjektiv.json").write_text(word_json("arm", "Adjektiv"), encoding="utf-8")
        result = run_import(self.words, self.db)
        self.assertEqual(result.returncode, 0, result.stderr)
        connection = sqlite3.connect(self.db)
        rows = connection.execute("SELECT lemma, part_of_speech FROM words ORDER BY part_of_speech").fetchall()
        connection.close()
        self.assertEqual(rows, [("arm", "Adjektiv"), ("Arm", "Nomen")])

    def test_import_rejects_same_pos_homograph(self):
        (self.words / "bank.json").write_text(word_json("Bank", "Nomen"), encoding="utf-8")
        (self.words / "bank-nomen.json").write_text(word_json("bank", "Nomen"), encoding="utf-8")
        result = run_import(self.words, self.db)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("bank.json", result.stderr)
        self.assertIn("bank-nomen.json", result.stderr)


if __name__ == "__main__":
    unittest.main()
