"""Lueckenaufgaben zu den Rechtschreibstrategien und die Uebungsseite."""
import unittest

from grundschul_woerterbuch.services.exercise_service import build_gap


def gap(lemma, categories, extension=None, known=None, prefer=None):
    result = build_gap({"lemma": lemma, "categories": categories, "extension": extension}, known=known, prefer=prefer)
    return (result["before"] + "_" + result["after"], result["answer"], sorted(result["options"])) if result else None


class BuildGapTest(unittest.TestCase):
    def test_verlaengerung_at_end_and_inside(self):
        self.assertEqual(gap("Hund", ["Verlängerungswort"], "Hunde"), ("Hun_", "d", ["d", "t"]))
        self.assertEqual(gap("Bandwurm", ["Verlängerungswort"]), ("Ban_wurm", "d", ["d", "t"]))
        self.assertIsNone(gap("Ring", ["Verlängerungswort"]))

    def test_kuerzezeichen_skips_morpheme_boundary(self):
        known = {"fahr", "rad", "schloss"}
        self.assertEqual(gap("Fahrradschloss", ["Wort mit Kürzezeichen"], known=known)[0], "Fahrradschlo_")
        self.assertEqual(gap("Katze", ["Wort mit Kürzezeichen"]), ("Ka_e", "tz", ["tz", "z"]))

    def test_merkwoerter(self):
        self.assertEqual(gap("Biene", ["Merkwort mit ie"]), ("B_ne", "ie", ["i", "ie"]))
        self.assertEqual(gap("Vogel", ["Merkwort mit V"]), ("_ogel", "V", ["F", "V"]))
        self.assertEqual(gap("Fuchs", ["Merkwort mit X"]), ("Fu_", "chs", ["chs", "ks"]))
        self.assertEqual(gap("Bahn", ["Merkwort mit Dehnungs-h"]), ("B_n", "ah", ["a", "ah"]))

    def test_preferred_category_is_used(self):
        self.assertEqual(gap("Bäcker", ["Ableitungswort", "Wort mit Kürzezeichen"], prefer="Ableitungswort")[0], "B_cker")

    def test_mitsprechwort_has_no_gap(self):
        self.assertIsNone(gap("Oma", ["Mitsprechwort"]))


if __name__ == "__main__":
    unittest.main()
