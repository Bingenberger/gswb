"""Tonerzeugung für die Serverfassung. Run: python -m unittest discover -s tests"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import ton_erzeugen as t  # noqa: E402


class SprechtextTest(unittest.TestCase):
    def test_plain_lemma(self):
        self.assertEqual(t.sprechtext({"lemma": "Hund"}), "Hund")

    def test_slash_lemma_uses_first_part(self):
        self.assertEqual(t.sprechtext({"lemma": "Lehrerin / der Lehrer"}), "Lehrerin")
        self.assertEqual(t.sprechtext({"lemma": "der Klassensprecher / die Klassensprecherin"}), "Klassensprecher")


class AuftraegeTest(unittest.TestCase):
    def test_skips_existing_and_uses_audio_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            words, wav = base / "w", base / "wav"
            words.mkdir()
            wav.mkdir()
            for name, lemma, audio in (("hund.json", "Hund", "Hund.mp3"), ("arm-adjektiv.json", "arm", "arm-Adjektiv.mp3"),
                                       ("arm.json", "Arm", "Arm.mp3")):
                (words / name).write_text(json.dumps({"lemma": lemma, "audio_datei": audio}), encoding="utf-8")
            (wav / "Hund.wav").write_bytes(b"x")
            auftraege = t.auftraege(words, wav)
        self.assertEqual([(a["key"], a["text"], Path(a["wav"]).name) for a in auftraege],
                         [("w:Arm", "Arm", "Arm.wav"), ("w:arm", "arm", "arm-Adjektiv.wav")])

    def test_pronunciation_list_changes_spoken_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            words, wav = base / "w", base / "wav"
            words.mkdir()
            wav.mkdir()
            (words / "gps.json").write_text(json.dumps({"lemma": "GPS"}), encoding="utf-8")
            (words / "hund.json").write_text(json.dumps({"lemma": "Hund"}), encoding="utf-8")
            tsv = base / "aussprache.tsv"
            tsv.write_text("wort\tsprechen als\nGPS\tGe, Pe, Es\n", encoding="utf-8")
            auftraege = t.auftraege(words, wav, t.aussprache(tsv))
            self.assertEqual(t.aussprache(base / "fehlt.tsv"), {})
        self.assertEqual([(a["key"], a["text"], Path(a["wav"]).name) for a in auftraege],
                         [("w:GPS", "Ge, Pe, Es", "GPS.wav"), ("w:Hund", "Hund", "Hund.wav")])

    def test_repo_pronunciation_list_is_read(self):
        liste = t.aussprache(t.AUSSPRACHE)
        self.assertEqual(liste["Gnocchi"], "Njokki")
        self.assertEqual(len(liste), 27)

    def test_slash_in_audio_name_does_not_create_folder(self):
        word = {"lemma": "Lehrerin / der Lehrer", "audio_datei": "Lehrerin / der Lehrer.mp3"}
        self.assertEqual(t.wav_name(word), "Lehrerin - der Lehrer.wav")
        self.assertEqual(t.mp3_name(word), "Lehrerin - der Lehrer.mp3")


if __name__ == "__main__":
    unittest.main()
