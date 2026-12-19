"""Offline-Fassung: FRESCH-Zuordnung, Tipps und Bau der HTML-Datei."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "offline"))
import build_offline as b  # noqa: E402

LEMMAS = {"Hund", "Mutter", "Haus", "Tür", "Haustür", "Garten", "Kinder", "Kindergarten", "backen", "Bäcker", "lieren"}


def word(lemma, categories, silben=None, strategy="", forms=None, relations=()):
    return {"lemma": lemma, "rechtschreibkategorien": categories, "silben": silben or lemma, "rechtschreibstrategie": strategy,
            "grammatische_formen": forms or {}, "beziehungen": [{"relation_type": "word_family", "target_lemma": r} for r in relations]}


class OfflineBuildTest(unittest.TestCase):
    def test_categories_map_to_fresch(self):
        w = word("Bäcker", ["Wort mit Kürzezeichen", "Ableitungswort", "Merkwort mit ä"], "Bä-cker", relations=["backen"])
        strategies = [s for s, _ in b.fresch_strategies(w, LEMMAS)]
        self.assertEqual(strategies, ["Mitsprechen", "Ableiten", "Merken"])

    def test_tips(self):
        hund = word("Hund", ["Verlängerungswort"], forms={"plural": "Hunde"})
        self.assertIn("Hund – Hunde", b.fresch_strategies(hund, LEMMAS)[0][1])
        mutter = word("Mutter", ["Wort mit Kürzezeichen"], "Mut-ter")
        self.assertIn("„tt“", b.fresch_strategies(mutter, LEMMAS)[0][1])
        baecker = word("Bäcker", ["Ableitungswort"], relations=["backen"])
        self.assertIn("kommt von backen", b.fresch_strategies(baecker, LEMMAS)[0][1])

    def test_split_parts(self):
        self.assertEqual(b.split_parts(word("Haustür", [], strategy="„Haus“ und „Tür“"), LEMMAS), ["Haus", "Tür"])
        self.assertEqual(b.split_parts(word("Kindergarten", []), LEMMAS), ["Kinder", "Garten"])
        self.assertEqual(b.split_parts(word("verlieren", [], strategy="beginnt mit „ver-“, lang „ie“"), LEMMAS), ["ver-", "lieren"])

    def test_build_writes_single_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            words = Path(tmp) / "words"
            words.mkdir()
            (words / "Hund.json").write_text(json.dumps({**word("Hund", ["Verlängerungswort"]), "wortart": "Nomen"}), encoding="utf-8")
            out = Path(tmp) / "out.html"
            args = type("A", (), {"words": str(words), "symbols": str(Path(tmp) / "none.json"), "svg_dir": tmp, "out": str(out), "site": None, "ohne_bilder": True, "ohne_svgo": True})
            b.build(args)
            html = out.read_text(encoding="utf-8")
            self.assertIn("DecompressionStream", html)
            self.assertNotIn("__DATA__", html)
            self.assertNotIn("</script>\n</svg", html)

    def test_build_keeps_homographs(self):
        import base64
        import gzip
        import re
        with tempfile.TemporaryDirectory() as tmp:
            words = Path(tmp) / "words"
            words.mkdir()
            (words / "arm.json").write_text(json.dumps({**word("Arm", ["Mitsprechwort"]), "wortart": "Nomen"}), encoding="utf-8")
            (words / "arm-adjektiv.json").write_text(json.dumps({**word("arm", ["Mitsprechwort"]), "wortart": "Adjektiv"}), encoding="utf-8")
            out = Path(tmp) / "out.html"
            args = type("A", (), {"words": str(words), "symbols": str(Path(tmp) / "none.json"), "svg_dir": tmp, "out": str(out), "site": None, "ohne_bilder": True, "ohne_svgo": True})
            b.build(args)
            html = out.read_text(encoding="utf-8")
        data = re.search(r'<script id="data" type="application/octet-stream">([^<]+)</script>', html).group(1)
        entries = json.loads(gzip.decompress(base64.b64decode(data)))
        self.assertEqual(sorted(e["l"] for e in entries), ["Arm", "arm"])
        self.assertIn("function homographs(", html)
        self.assertIn("Gleiche Schreibung", html)
        self.assertIn("gibt es zweimal", html)
        self.assertIn("function incomingField(", html)
        self.assertIn("function essayFieldPage(", html)
        self.assertIn('"essay": [', html)

    def _build_site(self, tmp):
        words = Path(tmp) / "words"
        words.mkdir()
        (words / "Hund.json").write_text(json.dumps({**word("Hund", ["Verlängerungswort"]), "wortart": "Nomen"}), encoding="utf-8")
        site = Path(tmp) / "site"
        args = type("A", (), {"words": str(words), "symbols": str(Path(tmp) / "none.json"), "svg_dir": tmp, "out": None,
                              "site": str(site), "ohne_bilder": True, "ohne_svgo": True})
        b.build(args)
        return site

    def test_site_contains_pwa_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = self._build_site(tmp)
            for name in ["index.html", "woerterbuch.html", "manifest.webmanifest", "sw.js", "icons/icon-192.png",
                         "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png"]:
                self.assertTrue((site / name).exists(), name)
            m = json.loads((site / "manifest.webmanifest").read_text(encoding="utf-8"))
            self.assertEqual((m["name"], m["short_name"], m["start_url"], m["scope"], m["display"], m["lang"]),
                             ("Grundschul-Wörterbuch", "Wörterbuch", "./", "./", "standalone", "de"))
            self.assertIn("maskable", [i.get("purpose") for i in m["icons"]])
            self.assertEqual((site / "index.html").read_bytes(), (site / "woerterbuch.html").read_bytes())

    def test_template_pwa_hooks(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = (self._build_site(tmp) / "index.html").read_text(encoding="utf-8")
        for needle in ['<link rel="manifest" href="manifest.webmanifest">',
                       '<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">',
                       '<meta name="theme-color" content="#243042">',
                       'IS_WEB && "serviceWorker" in navigator', "Als App installieren",
                       "Wörterbuch als Datei herunterladen"]:
            self.assertTrue(needle in html, needle)  # assertIn würde die ganze Seite ausgeben

    def test_service_worker_has_build_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            site, site2 = Path(tmp) / "a", Path(tmp) / "b"
            build_id = b.write_site("<html>a</html>", site)
            sw = (site / "sw.js").read_text(encoding="utf-8")
            self.assertIn(f"gswb-{build_id}", sw)
            self.assertNotIn("__BUILD__", sw)
            self.assertNotIn("__FILES__", sw)
            self.assertIn("self.location.origin", sw)
            self.assertIn('"icons/apple-touch-icon.png"', sw)
            files_line = next(line for line in sw.splitlines() if line.startswith("const FILES"))
            self.assertNotIn("woerterbuch.html", files_line)
            self.assertNotIn('"./"', files_line)  # die große Seite nur einmal vorladen
            self.assertNotEqual(build_id, b.write_site("<html>b</html>", site2))


if __name__ == "__main__":
    unittest.main()
