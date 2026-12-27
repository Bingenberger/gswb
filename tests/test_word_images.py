"""Bilder der Serverfassung: dieselben SVG-Zeichnungen wie offline, sonst ein vorhandenes WebP."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from grundschul_woerterbuch import create_app
from grundschul_woerterbuch.db import init_db
from grundschul_woerterbuch.services.word_images import WordImages

SVG = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><path d="M1 1L9 9"/></svg>'


class WordImagesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        self.svg_dir = base / "svg"
        self.image_dir = base / "images"
        self.svg_dir.mkdir()
        self.image_dir.mkdir()
        (self.svg_dir / "dorf-aaaa.svg").write_text(SVG, encoding="utf-8")
        (self.svg_dir / "bbbb.svg").write_text(SVG, encoding="utf-8")
        (self.image_dir / "Hund.webp").write_bytes(b"RIFF0000WEBP")
        (self.image_dir / "Katze.webp").write_bytes(b"RIFF0000WEBP")
        (self.image_dir / "Maus.webp").write_bytes(b"RIFF0000WEBP")
        self.symbols = base / "symbols.json"
        self.symbols.write_text(json.dumps({
            "Hund": {"svg": "dorf-aaaa.svg", "quelle": "dorf"},
            "Aal": {"id": "aal", "svg": "bbbb.svg"},
            "Maus": None,
            "Igel": {"svg": "dorf-fehlt.svg", "quelle": "dorf"},
        }), encoding="utf-8")
        self.images = WordImages(self.symbols, self.svg_dir, self.image_dir)

    def tearDown(self):
        self.tmp.cleanup()

    def test_svg_wins_over_webp(self):
        self.assertEqual(self.images.url("Hund", "Hund.webp"), "/bild/dorf-aaaa.svg")

    def test_webp_when_no_svg(self):
        self.assertEqual(self.images.url("Katze", "Katze.webp"), "/static/images/Katze.webp")
        self.assertEqual(self.images.url("Maus", "Maus.webp"), "/static/images/Maus.webp")

    def test_svg_missing_on_disk_falls_back(self):
        self.assertIsNone(self.images.url("Igel", "Igel.webp"))

    def test_nothing(self):
        self.assertIsNone(self.images.url("Quatsch", "Quatsch.webp"))
        self.assertIsNone(self.images.url("Quatsch", None))

    def test_bildwort_needs_credit(self):
        self.assertTrue(self.images.is_bildwort("Aal"))
        self.assertFalse(self.images.is_bildwort("Hund"))
        self.assertFalse(self.images.is_bildwort("Katze"))

    def test_missing_symbols_file_means_webp_only(self):
        images = WordImages(Path(self.tmp.name) / "fehlt.json", self.svg_dir, self.image_dir)
        self.assertEqual(images.url("Hund", "Hund.webp"), "/static/images/Hund.webp")


class WordImageRoutesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name)
        svg_dir = base / "svg"
        svg_dir.mkdir()
        (svg_dir / "dorf-aaaa.svg").write_text(SVG, encoding="utf-8")
        (svg_dir / "bbbb.svg").write_text(SVG, encoding="utf-8")
        (base / "geheim.svg").write_text(SVG, encoding="utf-8")
        symbols = base / "symbols.json"
        symbols.write_text(json.dumps({
            "Hund": {"svg": "dorf-aaaa.svg", "quelle": "dorf"},
            "Aal": {"id": "aal", "svg": "bbbb.svg"},
        }), encoding="utf-8")
        db = base / "test.sqlite3"
        init_db(str(db))
        connection = sqlite3.connect(db)
        for lemma in ("Hund", "Aal"):
            connection.execute(
                "INSERT INTO words (lemma, normalized_lemma, part_of_speech, syllables, image_filename)"
                " VALUES (?, ?, 'Nomen', ?, ?)",
                (lemma, lemma.lower(), lemma, lemma + ".webp"),
            )
        connection.commit()
        connection.close()
        app = create_app({
            "TESTING": True, "SECRET_KEY": "x" * 40, "DATABASE": str(db), "IMPORT_DIR": str(base / "import"),
            "MEDIA_IMAGE_DIR": str(base / "images"), "MEDIA_AUDIO_DIR": str(base / "audio"),
            "HANDWRITING_UPLOAD_DIR": str(base / "uploads"), "HANDWRITING_MODE": "mock",
            "SESSION_COOKIE_SECURE": False,
            "SYMBOLS_FILE": str(symbols), "SYMBOL_DIR": str(svg_dir),
        })
        self.client = app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def test_svg_is_served(self):
        response = self.client.get("/bild/dorf-aaaa.svg")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.mimetype, "image/svg+xml")
        self.assertIn("<svg", response.get_data(as_text=True))
        response.close()

    def test_unknown_or_outside_svg_is_404(self):
        for path in ("/bild/fehlt.svg", "/bild/..%2Fgeheim.svg", "/bild/dorf-aaaa.txt"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_word_page_shows_svg(self):
        page = self.client.get("/word/Hund").get_data(as_text=True)
        self.assertIn('src="/bild/dorf-aaaa.svg"', page)
        self.assertNotIn("image-credit", page)

    def test_bildwort_picture_gets_credit(self):
        page = self.client.get("/word/Aal").get_data(as_text=True)
        self.assertIn('src="/bild/bbbb.svg"', page)
        self.assertIn('class="image-credit"', page)


if __name__ == "__main__":
    unittest.main()
