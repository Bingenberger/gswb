import unittest

from grundschul_woerterbuch.word_cleaning import clean_payload, normalize_for_compare
from scripts.import_words import validate_payload


def base_payload(**overrides):
    payload = {
        "lemma": "Hund",
        "wortart": "Nomen",
        "silben": "Hund",
        "beispielsatz": "Der Hund bellt.",
        "begriffserklaerung": "Ein Tier.",
        "rechtschreibstrategie": "Verlängere: Hunde.",
        "rechtschreibkategorien": ["Verlängerungswort"],
        "wortfamilie_basen": ["Hund"],
        "uebersetzungen": [{"language_code": "ar", "translation": "كلب"}],
        "beziehungen": [],
        "grammatische_formen": {
            "artikel": "der",
            "singular": "Hund",
            "plural": "Hunde",
            "deklination": {
                "singular": {"nominativ": "der Hund", "genitiv": "des Hundes", "dativ": "dem Hund", "akkusativ": "den Hund"},
                "plural": {"nominativ": "die Hunde", "genitiv": "der Hunde", "dativ": "den Hunden", "akkusativ": "die Hunde"},
            },
        },
        "fehlschreibungen": ["Hunt"],
    }
    payload.update(overrides)
    return payload


class WordCleaningTest(unittest.TestCase):
    def test_cyrillic_and_soft_hyphen_are_replaced(self):
        payload = base_payload(silben="Hу­nd", fehlschreibungen=["hунт"])
        cleaned, changes = clean_payload(payload)
        self.assertEqual(cleaned["silben"], "Hund")
        self.assertEqual(cleaned["fehlschreibungen"], ["hunt"])
        self.assertTrue(changes)
        # Arabische Uebersetzung bleibt unangetastet
        self.assertEqual(cleaned["uebersetzungen"][0]["translation"], "كلب")

    def test_misspellings_equal_to_lemma_or_other_words_are_removed(self):
        payload = base_payload(fehlschreibungen=["Hund", "hund", "Hunt", "Hunt", "Mund"])
        known = {normalize_for_compare(w) for w in ["Hund", "Mund"]}
        cleaned, _ = clean_payload(payload, known_lemmas=known)
        self.assertEqual(cleaned["fehlschreibungen"], ["Hunt"])

    def test_self_and_duplicate_relations_are_removed(self):
        payload = base_payload(
            beziehungen=[
                {"relation_type": "word_family", "target_lemma": "hund"},
                {"relation_type": "word_field", "target_lemma": "Katze"},
                {"relation_type": "word_field", "target_lemma": "Katze"},
            ]
        )
        cleaned, _ = clean_payload(payload)
        self.assertEqual(cleaned["beziehungen"], [{"relation_type": "word_field", "target_lemma": "Katze"}])

    def test_relation_to_homograph_is_kept(self):
        payload = base_payload(beziehungen=[{"relation_type": "word_family", "target_lemma": "hund"}])
        cleaned, _ = clean_payload(payload, known_exact_lemmas={"Hund", "hund"})
        self.assertEqual(cleaned["beziehungen"], [{"relation_type": "word_family", "target_lemma": "hund"}])

    def test_family_targets_are_not_repeated_in_word_field_and_bases_are_lowercase(self):
        payload = base_payload(beziehungen=[
            {"relation_type": "word_family", "target_lemma": "Hündin"},
            {"relation_type": "word_field", "target_lemma": "Hündin"},
            {"relation_type": "synonym", "target_lemma": "Köter"},
        ])
        cleaned, _ = clean_payload(payload)
        self.assertEqual(
            [(r["relation_type"], r["target_lemma"]) for r in cleaned["beziehungen"]],
            [("word_family", "Hündin"), ("synonym", "Köter")],
        )
        self.assertEqual(cleaned["wortfamilie_basen"], ["hund"])

    def test_clean_payload_is_idempotent(self):
        cleaned, _ = clean_payload(base_payload(fehlschreibungen=["Hund", "Hunt"]))
        _, changes = clean_payload(cleaned)
        self.assertEqual(changes, [])


class CategoryValidationTest(unittest.TestCase):
    def test_valid_payload_passes(self):
        self.assertEqual(validate_payload(base_payload(), "hund.json"), [])

    def test_merkwort_without_letter_is_rejected(self):
        errors = validate_payload(base_payload(rechtschreibkategorien=["Merkwort mit ie"]), "hund.json")
        self.assertTrue(any("Merkwort mit ie" in e for e in errors))

    def test_merkwort_mit_x_accepts_chs_and_merkwort_mit_ae_exists(self):
        fuchs = base_payload(lemma="Fuchs", rechtschreibkategorien=["Merkwort mit X"])
        self.assertEqual(validate_payload(fuchs, "fuchs.json"), [])
        baer = base_payload(lemma="Bär", rechtschreibkategorien=["Merkwort mit ä"])
        self.assertEqual(validate_payload(baer, "baer.json"), [])

    def test_mitsprechwort_must_stand_alone(self):
        errors = validate_payload(base_payload(rechtschreibkategorien=["Mitsprechwort", "Verlängerungswort"]), "hund.json")
        self.assertTrue(any("Mitsprechwort" in e for e in errors))

    def test_lemma_with_two_forms_is_rejected(self):
        errors = validate_payload(base_payload(lemma="Lehrerin / der Lehrer"), "lehrerin-der-lehrer.json")
        self.assertTrue(any("ein Wort" in error for error in errors), errors)

    def test_cyrillic_letters_are_rejected(self):
        errors = validate_payload(base_payload(silben="Hуnd"), "hund.json")
        self.assertTrue(any("kyrillisch" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
