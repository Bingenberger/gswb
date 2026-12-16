import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import audit_word_json  # noqa: E402


def checks(payload, name="wort.json"):
    return {c for c, _ in audit_word_json.audit_file(Path(name), payload)}


class AuditErgaenzungenTest(unittest.TestCase):
    def test_silbe_beginnt_mit_pf_nach_konsonant(self):
        self.assertIn("silben_pf", checks({"lemma": "dämpfen", "silben": "däm-pfen"}, "daempfen.json"))

    def test_richtige_pf_trennung_kein_befund(self):
        self.assertNotIn("silben_pf", checks({"lemma": "dämpfen", "silben": "dämp-fen"}, "daempfen.json"))
        self.assertNotIn("silben_pf", checks({"lemma": "Pfeife", "silben": "Pfei-fe"}, "pfeife.json"))

    def test_pf_am_anfang_eines_bausteins_kein_befund(self):
        self.assertNotIn("silben_pf", checks({"lemma": "Nilpferd", "silben": "Nil-pferd"}, "nilpferd.json"))
        self.assertNotIn("silben_pf", checks({"lemma": "anpflanzen", "silben": "an-pflan-zen"}, "anpflanzen.json"))

    def test_nomen_singular_ohne_artikel(self):
        payload = {"lemma": "Klappe", "wortart": "Nomen", "grammatische_formen": {
            "artikel": "die", "singular": "Klappe", "plural": "Klappen"}}
        self.assertIn("nomen_formen_ohne_artikel", checks(payload, "klappe.json"))

    def test_nomen_mit_artikel_kein_befund(self):
        payload = {"lemma": "Klappe", "wortart": "Nomen", "grammatische_formen": {
            "artikel": "die", "singular": "die Klappe", "plural": "die Klappen"}}
        self.assertNotIn("nomen_formen_ohne_artikel", checks(payload, "klappe.json"))

    def test_nomen_ohne_plural_kein_befund(self):
        payload = {"lemma": "Abitur", "wortart": "Nomen", "grammatische_formen": {
            "artikel": "das", "singular": "das Abitur", "plural": "–"}}
        self.assertNotIn("nomen_formen_ohne_artikel", checks(payload, "abitur.json"))


if __name__ == "__main__":
    unittest.main()
