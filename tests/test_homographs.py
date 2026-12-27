"""Gleiche Schreibung, verschiedene Wörter (arm/Arm). Run: python -m unittest discover -s tests"""
import json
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


class HomographFakeRepository:
    WORDS = [
        {"lemma": "arm", "normalized_lemma": "arm", "part_of_speech": "Adjektiv", "definition": "wenig Geld"},
        {"lemma": "Arm", "normalized_lemma": "arm", "part_of_speech": "Nomen", "definition": "Körperteil"},
    ]

    def get_search_terms(self):
        return {"words": self.WORDS, "misspellings": [], "forms": []}

    def get_words_by_normalized_lemma(self, normalized):
        return [w for w in self.WORDS if w["normalized_lemma"] == normalized]

    def get_word_by_normalized_lemma(self, normalized):
        words = self.get_words_by_normalized_lemma(normalized)
        return words[0] if words else None

    def get_word_by_misspelling(self, normalized):
        return None

    def get_prefix_matches(self, normalized, limit=8):
        return [w for w in self.WORDS if w["normalized_lemma"].startswith(normalized)][:limit]

    def get_misspelling_prefix_matches(self, normalized, limit=8):
        return []


class HomographSearchServiceTest(unittest.TestCase):
    def test_resolve_query_returns_choices_for_homographs(self):
        from grundschul_woerterbuch.services.search_service import SearchService
        service = SearchService(HomographFakeRepository())
        for query in ("arm", "Arm"):
            result = service.resolve_query(query)
            self.assertIsNone(result["match"], query)
            self.assertEqual([c["lemma"] for c in result["choices"]], ["arm", "Arm"], query)


def make_app(base, words, extra_config=None):
    from grundschul_woerterbuch import create_app
    db = base / "app.sqlite3"
    init_db(str(db))
    connection = sqlite3.connect(db)
    for lemma, pos, definition in words:
        connection.execute(
            "INSERT INTO words (lemma, normalized_lemma, part_of_speech, definition) VALUES (?, ?, ?, ?)",
            (lemma, lemma.lower(), pos, definition),
        )
    connection.commit()
    connection.close()
    for name in ("images", "audio", "import", "uploads"):
        (base / name).mkdir(exist_ok=True)
    app = create_app({
        "TESTING": True, "SECRET_KEY": "x" * 40, "DATABASE": str(db), "IMPORT_DIR": str(base / "import"),
        "MEDIA_IMAGE_DIR": str(base / "images"), "SYMBOLS_FILE": str(Path(base) / "keine-symbole.json"), "MEDIA_AUDIO_DIR": str(base / "audio"),
        "HANDWRITING_UPLOAD_DIR": str(base / "uploads"), "HANDWRITING_MODE": "mock",
        **(extra_config or {}),
    })
    return app.test_client()


HOMOGRAPH_WORDS = [
    ("arm", "Adjektiv", "Wer arm ist, hat wenig Geld."),
    ("Arm", "Nomen", "Der Arm ist ein Körperteil."),
    ("Hand", "Nomen", "Mit der Hand kann man greifen."),
]


class HomographRouteTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.client = make_app(Path(self.tmp.name), HOMOGRAPH_WORDS)

    def tearDown(self):
        self.tmp.cleanup()

    def test_search_route_shows_choice_page(self):
        response = self.client.get("/search?q=arm")
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)
        self.assertIn('href="/word/arm"', html)
        self.assertIn('href="/word/Arm"', html)

    def test_search_single_match_still_redirects(self):
        response = self.client.get("/search?q=hand")
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/word/Hand"))

    def test_autocomplete_lists_both(self):
        suggestions = self.client.get("/api/autocomplete?q=arm").get_json()["suggestions"]
        lemmas = [s["lemma"] for s in suggestions]
        self.assertIn("arm", lemmas)
        self.assertIn("Arm", lemmas)


    def test_word_page_links_homograph(self):
        html = self.client.get("/word/arm").get_data(as_text=True)
        self.assertIn("Gleiche Schreibung", html)
        self.assertIn('href="/word/Arm"', html)
        payload = self.client.get("/api/word/arm").get_json()
        self.assertEqual(payload["homographs"], [{"lemma": "Arm", "part_of_speech": "Nomen"}])
        self.assertEqual(self.client.get("/api/word/Hand").get_json()["homographs"], [])


    def _app(self):
        return self.client.application

    def test_word_list_keeps_homographs_by_exact_lemma(self):
        from grundschul_woerterbuch.routes import _resolve_words
        with self._app().test_request_context():
            self.assertEqual(_resolve_words("arm\nArm\nHand"), (["arm", "Arm", "Hand"], []))

    def test_handwriting_links_exact_homograph(self):
        from grundschul_woerterbuch.services.handwriting_service import enrich_handwriting_analysis
        ext = self._app().extensions
        result = enrich_handwriting_analysis({"errors": [{"correct_word": "Arm"}]}, ext["word_repository"], ext["search_service"])
        self.assertEqual(result["errors"][0]["word_lemma"], "Arm")

    def test_fuzzy_suggestions_keep_both_homographs(self):
        lemmas = [item["lemma"] for item in self._app().extensions["search_service"].autocomplete("armm")]
        self.assertIn("arm", lemmas)
        self.assertIn("Arm", lemmas)



class HomographDataTest(unittest.TestCase):
    def test_arm_and_Arm_do_not_share_a_family_base(self):
        root = Path(__file__).resolve().parent.parent / "data"
        def bases(name):
            return set(json.loads((root / name).read_text(encoding="utf-8")).get("wortfamilie_basen") or [])
        self.assertFalse(bases("import_words/arm.json") & bases("import_words/arm-adjektiv.json"))
        self.assertNotIn("arm", bases("import_words/salzarm.json"))


if __name__ == "__main__":
    unittest.main()
