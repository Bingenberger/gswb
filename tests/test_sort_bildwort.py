import json
import tempfile
import unittest
from pathlib import Path

from scripts import sort_bildwort as sb

KOPF = "Stichwort;id;label;description;imageUrl;transparentPngUrl;svgUrl;revision;language;caption;transparentPngSource;license;licenseUrl;attribution"


def zeile(wort, id_, label, svg="https://bilder.bildwort.app/images/x.svg"):
    return f"{wort};{id_};{label};{label};;;{svg};{id_}-01;de;Grundrepertoire;;CC-BY-4.0;;symbole.urff.app"


class LesenTest(unittest.TestCase):
    def test_gruppiert_mehrdeutige_stichwoerter(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv = Path(tmp) / "b.csv"
            csv.write_text(
                "﻿" + "\n".join([KOPF, zeile("Hund", "hund", "Hund"),
                                      zeile("abbrechen", "abbrechen-stueck", "abbrechen (ein Stück)"),
                                      zeile("abbrechen", "abbrechen-taetigkeit", "abbrechen (Tätigkeit)")]),
                encoding="utf-8")
            eintraege = sb.read_bildwort(csv)
        self.assertEqual([e["wort"] for e in eintraege], ["Hund", "abbrechen"])
        self.assertEqual([b["label"] for b in eintraege[1]["bedeutungen"]],
                         ["abbrechen (ein Stück)", "abbrechen (Tätigkeit)"])
        self.assertEqual(eintraege[0]["bedeutungen"][0]["svg"], "https://bilder.bildwort.app/images/x.svg")

    def test_vorhandene_lemmata_aus_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "aal.json").write_text(json.dumps({"lemma": "Aal"}), encoding="utf-8")
            (Path(tmp) / "kaputt.json").write_text("{", encoding="utf-8")
            self.assertEqual(sb.existing_lemmas(Path(tmp)), {"Aal"})


class VorsortierenTest(unittest.TestCase):
    def test_regeln(self):
        vorhanden = {"Hund"}
        self.assertEqual(sb.pre_sort("Hund", vorhanden), "vorhanden")
        self.assertEqual(sb.pre_sort("Aa", vorhanden), "buchstabe")
        self.assertEqual(sb.pre_sort("Ää", vorhanden), "buchstabe")
        self.assertIsNone(sb.pre_sort("Ja", vorhanden))
        self.assertIsNone(sb.pre_sort("Ah", vorhanden))
        self.assertEqual(sb.pre_sort("3D-Modell", vorhanden), "abkuerzung")
        self.assertEqual(sb.pre_sort("AR-Filter", vorhanden), "abkuerzung")
        self.assertIsNone(sb.pre_sort("Katze", vorhanden))
        self.assertIsNone(sb.pre_sort("Nordrhein-Westfalen", vorhanden))


class AntwortTest(unittest.TestCase):
    def setUp(self):
        self.gruppe = [
            {"wort": "Katze", "bedeutungen": [{"label": "Katze"}]},
            {"wort": "abbrechen", "bedeutungen": [{"label": "abbrechen (ein Stück)"}, {"label": "abbrechen (Tätigkeit)"}]},
        ]

    def test_prompt_nennt_bedeutungen_nummeriert(self):
        prompt = sb.build_prompt(self.gruppe)
        self.assertIn("Katze", prompt)
        self.assertIn("1: abbrechen (ein Stück)", prompt)
        self.assertIn("2: abbrechen (Tätigkeit)", prompt)

    def test_gueltige_antwort(self):
        antwort = {"woerter": [
            {"wort": "Katze", "wortart": "Nomen", "geeignet": True, "klassenstufe": "1/2", "bedeutung": 1, "grund": "Tier"},
            {"wort": "abbrechen", "wortart": "Verb", "geeignet": True, "klassenstufe": "3/4", "bedeutung": 2, "grund": ""},
        ]}
        ergebnis = sb.check_answer(self.gruppe, antwort)
        self.assertEqual(ergebnis["abbrechen"]["bedeutung"], 2)
        self.assertEqual(ergebnis["Katze"]["klassenstufe"], "1/2")

    def test_fehlende_oder_falsche_werte_werden_abgelehnt(self):
        nur_eins = {"woerter": [
            {"wort": "Katze", "wortart": "Nomen", "geeignet": True, "klassenstufe": "1/2", "bedeutung": 1, "grund": ""}]}
        with self.assertRaises(ValueError):
            sb.check_answer(self.gruppe, nur_eins)
        falsche_bedeutung = {"woerter": [
            {"wort": "Katze", "wortart": "Nomen", "geeignet": True, "klassenstufe": "1/2", "bedeutung": 1, "grund": ""},
            {"wort": "abbrechen", "wortart": "Verb", "geeignet": True, "klassenstufe": "3/4", "bedeutung": 3, "grund": ""}]}
        with self.assertRaises(ValueError):
            sb.check_answer(self.gruppe, falsche_bedeutung)


class ZielTest(unittest.TestCase):
    def test_einordnung(self):
        self.assertEqual(sb.final_group({"wortart": "Nomen", "geeignet": True}), "aufnehmen")
        self.assertEqual(sb.final_group({"wortart": "Adverb", "geeignet": True}), "andere_wortart")
        self.assertEqual(sb.final_group({"wortart": "Nomen", "geeignet": False}), "nicht_geeignet")


class LaufTest(unittest.TestCase):
    def test_lauf_mit_zwischenspeicher(self):
        aufrufe = []

        def frage(gruppe):
            aufrufe.append([e["wort"] for e in gruppe])
            return {"woerter": [{"wort": e["wort"], "wortart": "Nomen", "geeignet": e["wort"] != "Panzerung",
                                 "klassenstufe": "3/4", "bedeutung": 1, "grund": ""} for e in gruppe]}

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            csv = tmp / "b.csv"
            csv.write_text("\n".join([KOPF, zeile("Hund", "hund", "Hund"), zeile("Aa", "aa", "Aa"),
                                      zeile("Deich", "deich", "Deich"), zeile("Panzerung", "p", "Panzerung")]),
                           encoding="utf-8")
            ziel = tmp / "aus"
            sb.run(csv, {"Hund"}, ziel, frage, gruppe_groesse=1)
            sb.run(csv, {"Hund"}, ziel, frage, gruppe_groesse=1)  # zweiter Lauf: alles aus dem Zwischenspeicher
            sortierung = json.loads((ziel / "sortierung.json").read_text(encoding="utf-8"))
            aufnehmen = (ziel / "aufnehmen.tsv").read_text(encoding="utf-8")
            with open(ziel / "BildWort_Woerterbuch_sortiert.csv", encoding="utf-8-sig", newline="") as datei:
                zeilen = list(__import__("csv").DictReader(datei, delimiter=";"))
        self.assertEqual(aufrufe, [["Deich"], ["Panzerung"]])
        gruppen = {e["wort"]: e["gruppe"] for e in sortierung}
        self.assertEqual(gruppen, {"Hund": "vorhanden", "Aa": "buchstabe", "Deich": "aufnehmen",
                                   "Panzerung": "nicht_geeignet"})
        self.assertIn("Deich\tNomen\t3/4", aufnehmen)
        self.assertEqual(len(zeilen), 4)
        self.assertEqual(zeilen[0]["Stichwort"], "Hund")
        self.assertEqual(zeilen[0]["Gruppe"], "vorhanden")
        self.assertEqual(zeilen[0]["svgUrl"], "https://bilder.bildwort.app/images/x.svg")
        deich = zeilen[2]
        self.assertEqual((deich["Gruppe"], deich["Wortart"], deich["Klassenstufe"], deich["Gewählt"]),
                         ("aufnehmen", "Nomen", "3/4", "ja"))
        self.assertNotIn("Panzerung", aufnehmen)


if __name__ == "__main__":
    unittest.main()
