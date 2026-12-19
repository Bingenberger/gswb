"""Symbole der BildWort-Einträge über die bildwort_id. Run: python -m unittest discover -s tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts" / "offline"))

import fetch_bildwort_symbols as f  # noqa: E402

CSV = "Stichwort;id;svgUrl;license\nArm;arm-koerper;https://x/a.svg;CC-BY-4.0\narm;arm-geld;https://x/b.svg;CC-BY-4.0\nFrei;frei;https://x/c.svg;andere\n"


class BildWortSymbolsTest(unittest.TestCase):
    def test_maps_by_id_and_keeps_existing_hits(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "s.csv").write_text(CSV, encoding="utf-8")
            words = base / "words"
            words.mkdir()
            for name, lemma, bid in (("arm.json", "Arm", "arm-koerper"), ("arm-adjektiv.json", "arm", "arm-geld"),
                                     ("frei.json", "Frei", "frei"), ("hund.json", "Hund", None)):
                (words / name).write_text(json.dumps({"lemma": lemma, "bildwort_id": bid}), encoding="utf-8")
            downloaded = []
            mapping = {"Hund": {"id": "hund", "svg": "h.svg"}, "Arm": None}
            result = f.assign(mapping, f.load_csv(base / "s.csv"), words, base / "svg",
                              download=lambda url, path: downloaded.append(url) or path.write_text("<svg/>"))
        self.assertEqual(result["Arm"]["id"], "arm-koerper")
        self.assertEqual(result["arm"]["id"], "arm-geld")
        self.assertNotEqual(result["Arm"]["svg"], result["arm"]["svg"])
        self.assertEqual(result["Hund"], {"id": "hund", "svg": "h.svg"})
        self.assertNotIn("Frei", result)  # andere Lizenz
        self.assertEqual(sorted(downloaded), ["https://x/a.svg", "https://x/b.svg"])


    def test_entries_without_id_use_unique_keyword(self):
        csv_text = CSV + "Brunnen;brunnen;https://x/d.svg;CC-BY-4.0\nBank;bank-sitz;https://x/e.svg;CC-BY-4.0\nBank;bank-geld;https://x/f.svg;CC-BY-4.0\n"
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "s.csv").write_text(csv_text, encoding="utf-8")
            words = base / "words"
            words.mkdir()
            for name, lemma in (("brunnen.json", "Brunnen"), ("bank.json", "Bank")):
                (words / name).write_text(json.dumps({"lemma": lemma}), encoding="utf-8")
            result = f.assign({}, f.load_csv(base / "s.csv"), words, base / "svg",
                              download=lambda url, path: path.write_text("<svg/>"))
        self.assertEqual(result["Brunnen"]["id"], "brunnen")
        self.assertNotIn("Bank", result)  # zwei Bedeutungen: unklar, welches Bild


if __name__ == "__main__":
    unittest.main()
