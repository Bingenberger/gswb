import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import ton_satz  # noqa: E402


class WortbeginnTest(unittest.TestCase):
    def test_word_after_heisst(self):
        self.assertEqual(ton_satz.wortbeginn([" Das", " Wort", " heißt:", " Ast."]), 3)
        self.assertEqual(ton_satz.wortbeginn([" das", " wort", " heisst", " Lkw-", "Fahrer"]), 3)

    def test_none_without_carrier_or_word(self):
        self.assertIsNone(ton_satz.wortbeginn([" Das", " Wort", " ist", " Ast."]))
        self.assertIsNone(ton_satz.wortbeginn([" Das", " Wort", " heißt."]))
