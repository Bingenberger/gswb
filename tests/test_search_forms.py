import unittest

from grundschul_woerterbuch.services.search_service import SearchService


class FakeRepository:
    WORDS = {"rad": {"lemma": "Rad"}, "sein": {"lemma": "sein"}, "gross": {"lemma": "groß"}}

    def get_search_terms(self):
        return {
            "words": [
                {"lemma": "Rad", "normalized_lemma": "rad", "part_of_speech": "Nomen"},
                {"lemma": "sein", "normalized_lemma": "sein", "part_of_speech": "Verb"},
                {"lemma": "groß", "normalized_lemma": "gross", "part_of_speech": "Adjektiv"},
            ],
            "misspellings": [],
            "forms": [
                {"form": "die Räder", "lemma": "Rad", "part_of_speech": "Nomen"},
                {"form": "ist", "lemma": "sein", "part_of_speech": "Verb"},
                {"form": "ist/hat passiert", "lemma": "passieren", "part_of_speech": "Verb"},
                {"form": "am größten", "lemma": "groß", "part_of_speech": "Adjektiv"},
            ],
        }

    def get_word_by_normalized_lemma(self, normalized):
        return self.WORDS.get(normalized)

    def get_words_by_normalized_lemma(self, normalized):
        word = self.WORDS.get(normalized)
        return [word] if word else []

    def get_word_by_misspelling(self, normalized):
        return None


class SearchFormsTest(unittest.TestCase):
    def setUp(self):
        self.service = SearchService(FakeRepository())

    def test_inflected_forms_resolve_to_base_form(self):
        self.assertEqual(self.service.resolve_query("Räder")["match"]["lemma"], "Rad")
        self.assertEqual(self.service.resolve_query("ist")["match"]["lemma"], "sein")
        self.assertEqual(self.service.resolve_query("passiert")["match"]["lemma"], "passieren")
        self.assertEqual(self.service.resolve_query("am größten")["match"]["lemma"], "groß")

    def test_lemma_wins_over_form(self):
        self.assertEqual(self.service.resolve_query("Rad")["match"]["lemma"], "Rad")


if __name__ == "__main__":
    unittest.main()
