import json
import tempfile
import unittest
from pathlib import Path

from scripts.offline.dorf_symbols import assign_dorf, count, dorf_index


def svg(text="x"):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><title>{text}</title><path d="M1 1L9 9"/></svg>'


class DorfSymbolsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.satz3 = self.tmp / "satz3"
        self.satz10 = self.tmp / "satz10"
        self.satz3.mkdir()
        self.satz10.mkdir()
        (self.satz3 / "Hund.svg").write_text(svg("Hund"), encoding="utf-8")
        (self.satz3 / "arm.svg").write_text(svg("arm"), encoding="utf-8")
        (self.satz3 / "Arm.svg").write_text(svg("Arm"), encoding="utf-8")
        (self.satz10 / "Banjo.svg").write_text(svg("Banjo"), encoding="utf-8")
        (self.satz10 / "Hund.svg").write_text(svg("anderer Hund"), encoding="utf-8")

    def test_first_folder_wins_and_case_is_kept(self):
        index = dorf_index([self.satz3, self.satz10])
        self.assertEqual(index["Hund"], self.satz3 / "Hund.svg")
        self.assertEqual(index["arm"], self.satz3 / "arm.svg")
        self.assertEqual(index["Arm"], self.satz3 / "Arm.svg")
        self.assertEqual(index["Banjo"], self.satz10 / "Banjo.svg")

    def test_plural_drawing_is_used_when_lemma_has_none(self):
        (self.satz3 / "Butterkekse.svg").write_text(svg("Butterkekse"), encoding="utf-8")
        index = dorf_index([self.satz3, self.satz10])
        neu, dateien = assign_dorf(["Butterkeks", "Hund"], index, {}, ersatz={"Butterkeks": ["Butterkekse"], "Hund": ["Hunde"]})
        self.assertEqual(dateien[neu["Butterkeks"]["svg"]], self.satz3 / "Butterkekse.svg")
        self.assertEqual(dateien[neu["Hund"]["svg"]], self.satz3 / "Hund.svg")

    def test_plural_form_is_read_from_entry(self):
        from scripts.offline.dorf_symbols import ersatz_namen
        eintrag = {"lemma": "Butterkeks", "wortart": "Nomen", "grammatische_formen": {"plural": "die Butterkekse"}}
        self.assertEqual(ersatz_namen(eintrag), ["Butterkekse"])
        self.assertEqual(ersatz_namen({"lemma": "Milch", "wortart": "Nomen", "grammatische_formen": {"plural": "–"}}), [])
        self.assertEqual(ersatz_namen({"lemma": "gehen", "wortart": "Verb"}), [])

    def test_dorf_replaces_bildwort_and_bildwort_stays_where_no_dorf(self):
        symbols = {"Hund": {"id": "hund", "svg": "aaa.svg"}, "Aal": {"id": "aal", "svg": "bbb.svg"}}
        index = dorf_index([self.satz3, self.satz10])
        neu, dateien = assign_dorf(["Hund", "Aal", "Banjo", "Katze"], index, symbols)
        self.assertEqual(neu["Aal"], {"id": "aal", "svg": "bbb.svg"})
        self.assertEqual(neu["Hund"]["quelle"], "dorf")
        self.assertTrue(neu["Hund"]["svg"].startswith("dorf-"))
        self.assertIn("Banjo", neu)
        self.assertNotIn("Katze", neu)
        self.assertEqual(dateien[neu["Hund"]["svg"]], self.satz3 / "Hund.svg")

    def test_checked_without_symbol_stays_null_unless_dorf(self):
        index = dorf_index([self.satz3])
        neu, _ = assign_dorf(["Abbild", "Hund"], index, {"Abbild": None, "Hund": None})
        self.assertIsNone(neu["Abbild"])
        self.assertEqual(neu["Hund"]["quelle"], "dorf")
        self.assertEqual(count(neu), (1, 0))

    def test_same_drawing_gets_same_file_name(self):
        index = dorf_index([self.satz3])
        a, _ = assign_dorf(["Hund"], index, {})
        b, _ = assign_dorf(["Hund"], index, {})
        self.assertEqual(a["Hund"]["svg"], b["Hund"]["svg"])
        c, _ = assign_dorf(["arm", "Arm"], index, {})
        self.assertNotEqual(c["arm"]["svg"], c["Arm"]["svg"])


if __name__ == "__main__":
    unittest.main()
