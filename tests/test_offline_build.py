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
            args = type("A", (), {"words": str(words), "symbols": str(Path(tmp) / "none.json"), "svg_dir": tmp, "out": str(out), "ohne_bilder": True, "ohne_svgo": True})
            b.build(args)
            html = out.read_text(encoding="utf-8")
            self.assertIn("DecompressionStream", html)
            self.assertNotIn("__DATA__", html)
            self.assertNotIn("</script>\n</svg", html)


if __name__ == "__main__":
    unittest.main()
