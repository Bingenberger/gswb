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

    def test_maskulin_akkusativ_mit_der(self):
        payload = {"lemma": "Hering", "wortart": "Nomen", "grammatische_formen": {
            "artikel": "der", "singular": "der Hering", "plural": "die Heringe",
            "deklination": {"singular": {"nominativ": "der Hering", "akkusativ": "der Hering"}}}}
        self.assertIn("akkusativ_maskulin", checks(payload, "hering.json"))

    def test_maskulin_akkusativ_mit_den_kein_befund(self):
        payload = {"lemma": "Hering", "wortart": "Nomen", "grammatische_formen": {
            "artikel": "der", "singular": "der Hering", "plural": "die Heringe",
            "deklination": {"singular": {"nominativ": "der Hering", "akkusativ": "den Hering"}}}}
        self.assertNotIn("akkusativ_maskulin", checks(payload, "hering.json"))

    def test_leite_ab_gilt_als_ableitungsstrategie(self):
        payload = {"lemma": "Gepäckträger", "rechtschreibkategorien": ["Ableitungswort"],
                   "rechtschreibstrategie": "Leite ab: Gepäck gehört zu packen, Träger zu tragen."}
        self.assertNotIn("kategorie_ohne_strategie", checks(payload, "gepaecktraeger.json"))



class AuditHomographTest(unittest.TestCase):
    def test_media_name_accepts_homograph_suffix(self):
        ok = {"lemma": "arm", "wortart": "Adjektiv", "bild_datei": "arm-Adjektiv.webp", "audio_datei": "arm-Adjektiv.mp3"}
        self.assertNotIn("medien_dateiname", checks(ok, "arm-adjektiv.json"))
        falsch = dict(ok, bild_datei="arm-Nomen.webp", audio_datei="arm-Nomen.mp3")
        self.assertIn("medien_dateiname", checks(falsch, "arm-adjektiv.json"))

    def test_homograph_file_name_accepted(self):
        payload = {"lemma": "arm", "wortart": "Adjektiv"}
        self.assertNotIn("datei_lemma_abweichung", checks(payload, "arm-adjektiv.json"))
        self.assertIn("datei_lemma_abweichung", checks(payload, "arm-nomen.json"))

    def test_lemma_doppelt_only_for_same_pos(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            for name, lemma, pos in (("arm.json", "Arm", "Nomen"), ("arm-adjektiv.json", "arm", "Adjektiv"),
                                     ("bank.json", "Bank", "Nomen"), ("bank-nomen.json", "bank", "Nomen")):
                (base / name).write_text(json.dumps({"lemma": lemma, "wortart": pos}), encoding="utf-8")
            out = base / "out.json"
            subprocess.run([sys.executable, str(ROOT / "scripts" / "audit_word_json.py"), "--import-dir", str(base),
                            "--json", str(out)], capture_output=True, text=True, cwd=ROOT)
            doppelt = [x["lemma"] for x in json.loads(out.read_text(encoding="utf-8")).get("lemma_doppelt", [])]
        self.assertEqual(doppelt, ["bank"])

    def test_relation_to_homograph_is_not_self(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            entries = (("deutsch.json", "deutsch", "Adjektiv", "Deutsch"), ("deutsch-nomen.json", "Deutsch", "Nomen", "deutsch"),
                       ("hund.json", "Hund", "Nomen", "hund"))
            for name, lemma, pos, target in entries:
                (base / name).write_text(json.dumps({"lemma": lemma, "wortart": pos, "beziehungen": [
                    {"relation_type": "word_family", "target_lemma": target}]}), encoding="utf-8")
            out = base / "out.json"
            subprocess.run([sys.executable, str(ROOT / "scripts" / "audit_word_json.py"), "--import-dir", str(base),
                            "--json", str(out)], capture_output=True, text=True, cwd=ROOT)
            selbst = [x["lemma"] for x in json.loads(out.read_text(encoding="utf-8")).get("beziehung_selbst", [])]
        self.assertEqual(selbst, ["Hund"])


if __name__ == "__main__":
    unittest.main()
