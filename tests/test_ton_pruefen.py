import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ton_pruefen  # noqa: E402


class TonPruefenTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        words = self.tmp / "words"
        words.mkdir()
        (words / "aal.json").write_text(json.dumps({"lemma": "Aal"}), encoding="utf-8")
        (words / "arm-adjektiv.json").write_text(json.dumps({"lemma": "arm", "audio_datei": "arm-Adjektiv.mp3"}), encoding="utf-8")
        self.tsv = self.tmp / "hoerpruefung.tsv"
        self.tsv.write_text("passt\twort\tgehoert\n0.7\tarm\tarm.\n0.0\tAal\tEi.\n0\tAst\tIndexError: x\n", encoding="utf-8")
        self.words = words

    def test_worst_first_with_mp3_name_from_entry(self):
        rows = ton_pruefen.eintraege(self.tsv, self.words)
        self.assertEqual([r["wort"] for r in rows], ["Aal", "Ast", "arm"])
        self.assertEqual(rows[0]["mp3"], "Aal.mp3")
        self.assertIsNone(rows[1]["mp3"])
        self.assertEqual(rows[2]["mp3"], "arm-Adjektiv.mp3")

    def test_decision_is_saved_and_only_known_values(self):
        ablage = self.tmp / "e.json"
        ton_pruefen.speichere(ablage, "Aal", "neu")
        ton_pruefen.speichere(ablage, "arm", "passt")
        self.assertEqual(ton_pruefen.lade(ablage), {"Aal": "neu", "arm": "passt"})
        with self.assertRaises(ValueError):
            ton_pruefen.speichere(ablage, "Aal", "löschen")

    def test_server_serves_only_listed_mp3_and_saves(self):
        mp3 = self.tmp / "mp3"
        mp3.mkdir()
        (mp3 / "Aal.mp3").write_bytes(b"ID3x")
        (mp3 / "Hund.mp3").write_bytes(b"ID3y")
        ablage = self.tmp / "e.json"
        rows = ton_pruefen.eintraege(self.tsv, self.words)
        server = ThreadingHTTPServer(("127.0.0.1", 0), ton_pruefen.handler(rows, mp3, ablage))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        self.assertIn("Aal", urllib.request.urlopen(base + "/").read().decode())
        self.assertEqual(urllib.request.urlopen(base + "/mp3/Aal.mp3").read(), b"ID3x")
        for pfad in ("/mp3/Hund.mp3", "/mp3/..%2Fe.json"):
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + pfad)
        req = urllib.request.Request(base + "/entscheidung", data=json.dumps({"wort": "Aal", "entscheidung": "passt"}).encode(),
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req)
        self.assertEqual(ton_pruefen.lade(ablage), {"Aal": "passt"})
        bad = urllib.request.Request(base + "/entscheidung", data=json.dumps({"wort": "Hund", "entscheidung": "passt"}).encode())
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(bad)


if __name__ == "__main__":
    unittest.main()


class AuswahlTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.ton = self.tmp / "ton"
        words = self.tmp / "words"
        words.mkdir()
        for lemma in ("Aal", "Zeh", "Hund"):
            (words / f"{lemma.lower()}.json").write_text(json.dumps({"lemma": lemma}), encoding="utf-8")
        self.words = words
        (self.ton / "mp3").mkdir(parents=True)
        (self.ton / "neu/a").mkdir(parents=True)
        (self.ton / "neu/b").mkdir(parents=True)
        (self.ton / "entscheidungen.json").write_text(json.dumps({"Aal": "neu", "Zeh": "neu", "Hund": "passt"}), encoding="utf-8")
        for pfad in ("mp3/Aal.mp3", "mp3/Zeh.mp3", "neu/a/Aal.mp3", "neu/b/Aal.mp3", "neu/b/Zeh.mp3"):
            (self.ton / pfad).write_bytes(b"ID3")
        (self.ton / "neu/a/ergebnis-0.json").write_text(json.dumps({"w:Aal": {"gehoert": "Aal.", "passt": 1.0}}), encoding="utf-8")
        (self.ton / "neu/b/ergebnis-0.json").write_text(json.dumps({"w:Aal": {"gehoert": "Al", "passt": 0.8},
                                                                    "w:Zeh": {"gehoert": "See.", "passt": 0.33}}), encoding="utf-8")

    def test_only_words_marked_new_with_available_versions(self):
        rows = ton_pruefen.auswahl_eintraege(self.ton, self.words)
        self.assertEqual([r["wort"] for r in rows], ["Aal", "Zeh"])
        aal, zeh = rows
        self.assertEqual(aal["fassungen"], {"alt": "mp3/Aal.mp3", "a": "neu/a/Aal.mp3", "b": "neu/b/Aal.mp3"})
        self.assertEqual(aal["gehoert"], {"a": "Aal. (1.00)", "b": "Al (0.80)"})
        self.assertNotIn("a", zeh["fassungen"])

    def test_other_folder_and_explicit_words(self):
        (self.ton / "neu2/b").mkdir(parents=True)
        (self.ton / "neu2/b/Hund.mp3").write_bytes(b"ID3")
        rows = ton_pruefen.auswahl_eintraege(self.ton, self.words, ordner="neu2", woerter={"Hund"})
        self.assertEqual([r["wort"] for r in rows], ["Hund"])
        self.assertEqual(rows[0]["fassungen"], {"b": "neu2/b/Hund.mp3"})

    def test_choice_values(self):
        ablage = self.tmp / "auswahl.json"
        for wahl in ("alt", "a", "b", "keine"):
            ton_pruefen.speichere(ablage, "Aal", wahl, ton_pruefen.WAHLEN)
        self.assertEqual(ton_pruefen.lade(ablage), {"Aal": "keine"})
        with self.assertRaises(ValueError):
            ton_pruefen.speichere(ablage, "Aal", "passt", ton_pruefen.WAHLEN)

    def test_server_in_choice_mode_serves_versions_and_saves(self):
        rows = ton_pruefen.auswahl_eintraege(self.ton, self.words)
        ablage = self.ton / "auswahl.json"
        server = ThreadingHTTPServer(("127.0.0.1", 0), ton_pruefen.auswahl_handler(rows, self.ton, ablage))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.shutdown)
        base = f"http://127.0.0.1:{server.server_address[1]}"
        self.assertIn("Zeh", urllib.request.urlopen(base + "/").read().decode())
        self.assertEqual(urllib.request.urlopen(base + "/ton/neu/b/Zeh.mp3").read(), b"ID3")
        for pfad in ("/ton/neu/a/Zeh.mp3", "/ton/entscheidungen.json", "/ton/mp3/Hund.mp3"):
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(base + pfad)
        req = urllib.request.Request(base + "/entscheidung", data=json.dumps({"wort": "Zeh", "entscheidung": "b"}).encode())
        urllib.request.urlopen(req)
        self.assertEqual(ton_pruefen.lade(ablage), {"Zeh": "b"})
