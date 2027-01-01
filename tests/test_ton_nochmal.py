import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ton_nochmal  # noqa: E402


class AusspracheTest(unittest.TestCase):
    def test_pronunciation_list_replaces_spoken_text_only(self):
        tmp = Path(tempfile.mkdtemp())
        tsv = tmp / "a.tsv"
        tsv.write_text("wort\tsprechen als\nGPS\tGe, Pe, Es\nGnocchi\tNjokki\n", encoding="utf-8")
        sprechen = ton_nochmal.aussprache(tsv)
        self.assertEqual(sprechen, {"GPS": "Ge, Pe, Es", "Gnocchi": "Njokki"})
        words = [{"lemma": "GPS"}, {"lemma": "Hund"}]
        auftraege = ton_nochmal.auftraege(words, tmp / "ziel", 1, sprechen)
        self.assertEqual([a["text"] for a in auftraege], ["Ge, Pe, Es", "Hund"])
        self.assertEqual(auftraege[0]["key"], "w:GPS")
        self.assertEqual(auftraege[0]["mp3"], "GPS.mp3")
