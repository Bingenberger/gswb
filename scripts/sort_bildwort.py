"""BildWort-Stichwörter für das Wörterbuch sortieren, bevor Einträge erzeugt werden.

Liest den BildWort-Export (CSV, Semikolon), fasst gleiche Stichwörter mit mehreren Bedeutungen zusammen und sortiert:

- ohne KI: schon im Wörterbuch (data/import_words), Buchstabenpaar („Aa“), Abkürzung oder Ziffer („3D-Modell“)
- mit Gemini, in Gruppen: Wortart, grundschulgeeignet ja/nein, Klassenstufe, bei mehreren Bedeutungen die für
  Kinder wichtigste

Gemini-Antworten landen in einem Zwischenspeicher (<ziel>/einschaetzung.json); ein abgebrochener Lauf macht dort
weiter. Es wird nichts erzeugt oder importiert.

    python3 scripts/sort_bildwort.py ~/Downloads/BildWort_Woerterbuch.csv --credentials-file key.json
    python3 scripts/sort_bildwort.py ~/Downloads/BildWort_Woerterbuch.csv --ohne-gemini   # nur Vorsortierung
    python3 scripts/sort_bildwort.py ... --limit 100                                       # Probelauf

Ergebnis in data/bildwort/: sortierung.json (alles), aufnehmen.tsv, nicht_geeignet.tsv, andere_wortart.tsv
(zum Durchsehen, mit Begründung), mehrdeutig.tsv (Stichwörter mit mehreren Bildern und der gewählten Bedeutung) und
BildWort_Woerterbuch_sortiert.csv (der ganze Export mit den Spalten Gruppe, Wortart, Klassenstufe,
Grundschulgeeignet, Gewählt, Begründung).
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

WORTARTEN = ["Nomen", "Verb", "Adjektiv", "Adverb", "Präposition", "Pronomen", "Konjunktion", "Interjektion",
             "Numerale", "Sonstiges"]
UNTERSTUETZT = {"Nomen", "Verb", "Adjektiv"}
KLASSENSTUFEN = ["1/2", "3/4", "ab 5"]
GRUPPE_GROESSE = 40

SCHEMA = {
    "type": "object",
    "properties": {
        "woerter": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "wort": {"type": "string"},
                    "wortart": {"type": "string", "enum": WORTARTEN},
                    "geeignet": {"type": "boolean"},
                    "klassenstufe": {"type": "string", "enum": KLASSENSTUFEN},
                    "bedeutung": {"type": "integer"},
                    "grund": {"type": "string"},
                },
                "required": ["wort", "wortart", "geeignet", "klassenstufe", "bedeutung", "grund"],
            },
        }
    },
    "required": ["woerter"],
}


def read_bildwort(pfad: Path) -> list[dict]:
    """Einträge je Stichwort in Reihenfolge der Datei, mit allen Bedeutungen (label, id, svg)."""
    eintraege: dict[str, dict] = {}
    with open(pfad, encoding="utf-8-sig", newline="") as datei:
        for zeile in csv.DictReader(datei, delimiter=";"):
            wort = zeile["Stichwort"].strip()
            if not wort:
                continue
            eintrag = eintraege.setdefault(wort, {"wort": wort, "bedeutungen": []})
            eintrag["bedeutungen"].append({"id": zeile["id"], "label": zeile["label"], "svg": zeile["svgUrl"]})
    return list(eintraege.values())


def existing_lemmas(import_dir: Path) -> set[str]:
    lemmata = set()
    for pfad in import_dir.glob("*.json"):
        try:
            lemma = json.loads(pfad.read_text(encoding="utf-8")).get("lemma")
        except (json.JSONDecodeError, OSError):
            continue
        if lemma:
            lemmata.add(lemma)
    return lemmata


def pre_sort(wort: str, vorhanden: set[str]) -> str | None:
    """Gruppe ohne KI, oder None, wenn Gemini einschätzen soll."""
    if wort in vorhanden:
        return "vorhanden"
    if len(wort) == 2 and wort[0].isupper() and wort[0].lower() == wort[1]:
        return "buchstabe"
    if re.search(r"\d", wort) or re.search(r"[A-ZÄÖÜ]{2}", wort):
        return "abkuerzung"
    return None


def build_prompt(gruppe: list[dict]) -> str:
    zeilen = []
    for eintrag in gruppe:
        bedeutungen = eintrag["bedeutungen"]
        if len(bedeutungen) == 1:
            zeilen.append(f"- {eintrag['wort']}")
        else:
            liste = "; ".join(f"{i}: {b['label']}" for i, b in enumerate(bedeutungen, 1))
            zeilen.append(f"- {eintrag['wort']} (Bedeutungen {liste})")
    woerter = "\n".join(zeilen)
    return f"""
Du hilfst bei einem Wörterbuch für Kinder der Grundschule (Klasse 1 bis 4, Nordrhein-Westfalen).
Schätze für jedes der folgenden deutschen Wörter ein:

- wortart: die Wortart des Stichworts ({", ".join(WORTARTEN)})
- geeignet: true, wenn ein Grundschulkind das Wort im Alltag, im Unterricht, in Kinderbüchern oder beim Schreiben
  eigener Texte brauchen oder nachschlagen könnte. false bei Wörtern, die nur Erwachsene oder Fachleute brauchen
  (Fachsprache, Verwaltung, Politik und Parteien, Medizin und Diagnosen, Sexualität und Verhütung, Drogen,
  Schimpfwörter und abwertende Wörter, Markennamen, seltene Zusammensetzungen ohne Mehrwert).
  Wörter zu Körper, Gefühlen, Familie, Schule, Natur, Tieren, Essen, Spiel, Sport, Technik im Kinderalltag sind geeignet.
- klassenstufe: ab wann Kinder das Wort typischerweise kennen und schreiben ("1/2", "3/4" oder "ab 5")
- bedeutung: Nummer der Bedeutung, die für Kinder am wichtigsten ist (1, wenn nur eine angegeben ist)
- grund: kurze Begründung, höchstens zehn Wörter

Gib für jedes Wort genau einen Eintrag zurück, "wort" genau wie in der Liste (ohne Bedeutungen).

Wörter:
{woerter}
""".strip()


def check_answer(gruppe: list[dict], antwort: dict) -> dict[str, dict]:
    """Prüft die Gemini-Antwort gegen die Gruppe; ValueError, wenn etwas fehlt oder nicht passt."""
    erwartet = {e["wort"]: e for e in gruppe}
    ergebnis = {}
    for eintrag in antwort.get("woerter", []):
        wort = eintrag.get("wort")
        if wort not in erwartet:
            continue
        if eintrag.get("wortart") not in WORTARTEN or eintrag.get("klassenstufe") not in KLASSENSTUFEN:
            raise ValueError(f"{wort}: unbekannte Wortart oder Klassenstufe")
        if not isinstance(eintrag.get("geeignet"), bool):
            raise ValueError(f"{wort}: geeignet fehlt")
        bedeutung = eintrag.get("bedeutung")
        if not isinstance(bedeutung, int) or not 1 <= bedeutung <= len(erwartet[wort]["bedeutungen"]):
            raise ValueError(f"{wort}: Bedeutung {bedeutung} gibt es nicht")
        ergebnis[wort] = {k: eintrag[k] for k in ("wortart", "geeignet", "klassenstufe", "bedeutung")} | {
            "grund": eintrag.get("grund", "")}
    fehlend = set(erwartet) - set(ergebnis)
    if fehlend:
        raise ValueError(f"Antwort ohne: {', '.join(sorted(fehlend))}")
    return ergebnis


def final_group(einschaetzung: dict) -> str:
    if not einschaetzung["geeignet"]:
        return "nicht_geeignet"
    if einschaetzung["wortart"] not in UNTERSTUETZT:
        return "andere_wortart"
    return "aufnehmen"


def _tsv(pfad: Path, kopf: list[str], zeilen: list[list]) -> None:
    pfad.write_text("\n".join("\t".join(str(x) for x in z) for z in [kopf, *zeilen]) + "\n", encoding="utf-8")


def run(csv_pfad: Path, vorhanden: set[str], ziel: Path, frage, gruppe_groesse: int = GRUPPE_GROESSE,
        limit: int | None = None) -> Counter:
    """Sortiert alle Stichwörter; frage(gruppe) -> Gemini-Antwort (dict) oder None für „ohne Gemini“."""
    ziel.mkdir(parents=True, exist_ok=True)
    speicher_pfad = ziel / "einschaetzung.json"
    speicher = json.loads(speicher_pfad.read_text(encoding="utf-8")) if speicher_pfad.exists() else {}

    eintraege = read_bildwort(csv_pfad)
    for eintrag in eintraege:
        eintrag["gruppe"] = pre_sort(eintrag["wort"], vorhanden)
    offen = [e for e in eintraege if e["gruppe"] is None and e["wort"] not in speicher]
    if limit is not None:
        offen = offen[:limit]

    if frage is not None:
        for start in range(0, len(offen), gruppe_groesse):
            gruppe = offen[start:start + gruppe_groesse]
            speicher.update(check_answer(gruppe, frage(gruppe)))
            speicher_pfad.write_text(json.dumps(speicher, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"eingeschätzt: {min(start + gruppe_groesse, len(offen))}/{len(offen)}", file=sys.stderr)

    for eintrag in eintraege:
        if eintrag["gruppe"] is None:
            einschaetzung = speicher.get(eintrag["wort"])
            if einschaetzung is None:
                eintrag["gruppe"] = "offen"
            else:
                eintrag.update(einschaetzung)
                eintrag["gruppe"] = final_group(einschaetzung)

    (ziel / "sortierung.json").write_text(json.dumps(eintraege, ensure_ascii=False, indent=1), encoding="utf-8")

    def bild(e):
        return e["bedeutungen"][e.get("bedeutung", 1) - 1]

    kopf = ["wort", "wortart", "klassenstufe", "bedeutung", "grund", "svg"]
    for name in ("aufnehmen", "nicht_geeignet", "andere_wortart"):
        auswahl = sorted((e for e in eintraege if e["gruppe"] == name),
                         key=lambda e: (e["klassenstufe"], e["wort"].lower()))
        _tsv(ziel / f"{name}.tsv", kopf, [[e["wort"], e["wortart"], e["klassenstufe"], bild(e)["label"], e["grund"],
                                           bild(e)["svg"]] for e in auswahl])
    mehrdeutig = [e for e in eintraege if len(e["bedeutungen"]) > 1 and e["gruppe"] in ("aufnehmen", "vorhanden")]
    _tsv(ziel / "mehrdeutig.tsv", ["wort", "gruppe", "gewaehlt", "alle_bedeutungen"],
         [[e["wort"], e["gruppe"], bild(e)["label"] if "bedeutung" in e else "",
           " | ".join(b["label"] for b in e["bedeutungen"])] for e in mehrdeutig])
    _sortierte_csv(csv_pfad, {e["wort"]: e for e in eintraege}, ziel / "BildWort_Woerterbuch_sortiert.csv")
    return Counter(e["gruppe"] for e in eintraege)


NEUE_SPALTEN = ["Gruppe", "Wortart", "Klassenstufe", "Grundschulgeeignet", "Gewählt", "Begründung"]


def _sortierte_csv(csv_pfad: Path, nach_wort: dict[str, dict], ziel: Path) -> None:
    """Der BildWort-Export Zeile für Zeile, ergänzt um das Sortierergebnis (Semikolon, UTF-8 mit BOM für Excel).
    „Gewählt“: ja bei der Bedeutung, die ins Wörterbuch käme, nein bei den anderen Bedeutungen desselben Stichworts."""
    with open(csv_pfad, encoding="utf-8-sig", newline="") as quelle:
        leser = csv.DictReader(quelle, delimiter=";")
        zeilen = list(leser)
        spalten = list(leser.fieldnames or []) + NEUE_SPALTEN
    with open(ziel, "w", encoding="utf-8-sig", newline="") as datei:
        schreiber = csv.DictWriter(datei, fieldnames=spalten, delimiter=";")
        schreiber.writeheader()
        for zeile in zeilen:
            e = nach_wort.get(zeile["Stichwort"].strip(), {})
            gewaehlt = ""
            if "bedeutung" in e:
                gewaehlt = "ja" if e["bedeutungen"][e["bedeutung"] - 1]["id"] == zeile["id"] else "nein"
            geeignet = {True: "ja", False: "nein"}.get(e.get("geeignet"), "")
            schreiber.writerow(zeile | {"Gruppe": e.get("gruppe", ""), "Wortart": e.get("wortart", ""),
                                        "Klassenstufe": e.get("klassenstufe", ""), "Grundschulgeeignet": geeignet,
                                        "Gewählt": gewaehlt, "Begründung": e.get("grund", "")})


def gemini_frage(args):
    from google import genai
    from google.genai.types import HttpOptions

    from scripts.generate_words_with_gemini import configure_auth, request_json_with_schema

    auth = configure_auth(args.credentials_file, args.location)
    client = genai.Client() if auth["mode"] == "api_key" else genai.Client(http_options=HttpOptions(api_version="v1"))

    def frage(gruppe):
        letzter = None
        for versuch in range(1, args.max_retries + 1):
            try:
                antwort = request_json_with_schema(client, args.model, build_prompt(gruppe), SCHEMA,
                                                   gruppe[0]["wort"], "bildwort")
                check_answer(gruppe, antwort)
                return antwort
            except Exception as exc:  # pragma: no cover - hängt von der API ab
                text = str(exc)
                vorlaeufig = isinstance(exc, ValueError) or any(
                    k in text for k in ("429", "RESOURCE_EXHAUSTED", "500", "503", "UNAVAILABLE", "DEADLINE"))
                if not vorlaeufig:
                    raise
                letzter = exc
                warten = min(60, 2 ** versuch)
                print(f"Gruppe ab {gruppe[0]['wort']}: {exc} – neuer Versuch in {warten} s", file=sys.stderr)
                time.sleep(warten)
        raise letzter

    return frage


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("csv", type=Path, help="BildWort-Export (CSV, Semikolon)")
    parser.add_argument("--ziel", type=Path, default=ROOT_DIR / "data" / "bildwort")
    parser.add_argument("--import-dir", type=Path, default=ROOT_DIR / "data" / "import_words")
    parser.add_argument("--ohne-gemini", action="store_true", help="nur Vorsortierung und Zwischenspeicher")
    parser.add_argument("--limit", type=int, default=None, help="höchstens so viele neue Wörter einschätzen")
    parser.add_argument("--gruppe", type=int, default=GRUPPE_GROESSE, help="Wörter je Anfrage")
    parser.add_argument("--model", default="gemini-2.5-flash")
    parser.add_argument("--credentials-file", default=None)
    parser.add_argument("--location", default="global")
    parser.add_argument("--max-retries", type=int, default=5)
    args = parser.parse_args(argv)

    frage = None if args.ohne_gemini else gemini_frage(args)
    zaehler = run(args.csv, existing_lemmas(args.import_dir), args.ziel, frage, args.gruppe, args.limit)
    for gruppe, anzahl in zaehler.most_common():
        print(f"{gruppe:16} {anzahl:6}")
    print(f"Ergebnis in {args.ziel}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
