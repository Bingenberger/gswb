"""Prueft die Wort-JSON-Dateien in data/import_words/ technisch und heuristisch.

Aufruf:
    python3 scripts/audit_word_json.py                 # Zusammenfassung
    python3 scripts/audit_word_json.py --json report.json
    python3 scripts/audit_word_json.py --check kat_kuerze_fehlt --list

Die Pruefungen zu den Rechtschreibkategorien sind Heuristiken: Ein Treffer
heisst "bitte ansehen", nicht automatisch "falsch".
"""

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
IMPORT_DIR = ROOT_DIR / "data" / "import_words"

VALID_POS = {
    "Nomen", "Verb", "Adjektiv", "Adverb", "Pronomen", "Präposition",
    "Konjunktion", "Interjektion", "Numerale", "Artikel", "Partikel",
}
VALID_CATEGORIES = {
    "Wort mit Kürzezeichen", "Verlängerungswort", "Ableitungswort",
    "Mitsprechwort", "Bausteinwort", "Merkwort mit Dehnungs-h",
    "Merkwort mit ß", "Merkwort mit ie", "Merkwort mit V", "Merkwort mit X",
    "Merkwort mit Qu", "Merkwort mit doppeltem Vokal", "Merkwort mit ä",
}
LANGS = {"en", "fr", "tr", "ar"}
PERSONS = ["ich", "du", "er_sie_es", "wir", "ihr", "sie"]
CASES = ["nominativ", "genitiv", "dativ", "akkusativ"]
VOWELS = "aeiouäöüy"

CHECK_DESCRIPTIONS = {
    # technisch
    "datei_lemma_abweichung": "Dateiname passt nicht zum Lemma (weder exakt noch als Slug)",
    "word_field_wortart": "Wortfeld-Ziel hat eine andere Wortart (Wortfeld = gleiche Wortart, aehnliche Bedeutung)",
    "synonym_wortart": "Synonym hat eine andere Wortart",
    "akkusativ_maskulin": "Maskulines Nomen: Akkusativ Singular nicht mit 'den'",
    "wortfeld_und_familie": "Ziel steht zugleich in Wortfeld und Wortfamilie",
    "basis_nicht_klein": "Wortfamilien-Basis nicht kleingeschrieben (Konvention: Wortstamm klein)",
    "fremdzeichen": "Kyrillische/griechische Doppelgaenger, weiche Trennstriche oder unsichtbare Zeichen",
    "strategie_behauptet_h": "Strategie spricht von (stummem/Dehnungs-)h, das Wort hat aber kein Vokal+h",
    "strategie_behauptet_doppelvokal": "Strategie spricht von doppeltem Vokal, das Wort hat aber kein aa/ee/oo",
    "lemma_doppelt": "Lemma kommt (ohne Gross-/Kleinschreibung) mehrfach vor",
    "pflichtfeld_leer": "Pflichtfeld fehlt oder ist leer",
    "wortart_ungueltig": "Ungueltige Wortart",
    "kategorie_ungueltig": "Ungueltige Rechtschreibkategorie",
    "kategorie_fehlt": "Keine Rechtschreibkategorie",
    "kategorie_doppelt": "Kategorie doppelt eingetragen",
    "strategie_leer": "Rechtschreibstrategie leer",
    "medien_dateiname": "bild_datei/audio_datei passt nicht zum Lemma",
    "uebersetzung_sprachen": "Uebersetzungen nicht genau en/fr/tr/ar",
    "silben_passen_nicht": "Silben ergeben zusammengesetzt nicht das Lemma",
    "silben_pf": "Silbe beginnt nach einem Konsonanten mit pf (dämp-fen, nicht däm-pfen)",
    "nomen_formen_ohne_artikel": "Nomen: singular/plural ohne Artikel (Konvention: 'die Klappe', 'die Klappen')",
    "grammatik_unvollstaendig": "Grammatische Formen unvollstaendig fuer die Wortart",
    "artikel_ungueltig": "Artikel ist nicht der/die/das",
    "deklination_artikel": "Artikel in der Deklination passt nicht zum Genus",
    "beziehung_selbst": "Beziehung zeigt auf das Wort selbst",
    "beziehung_doppelt": "Beziehung doppelt",
    "beziehung_typ": "Ungueltiger Beziehungstyp",
    "fehlschreibung_gleich_lemma": "Fehlschreibung ist identisch mit dem Lemma",
    "fehlschreibung_leer": "Keine Fehlschreibungen",
    "fehlschreibung_ist_anderes_wort": "Fehlschreibung ist ein anderes korrektes Wort im Woerterbuch",
    "fehlschreibung_nur_umschrift": "Fehlschreibung unterscheidet sich nur in Gross-/Kleinschreibung bzw. ae/ss-Umschrift (Suche normalisiert sie weg)",
    "umschrift_statt_umlaut": "Text enthaelt ae/oe/ue/ss-Umschrift eines Wortes mit Umlaut/ß",
    # Kategorien (Heuristik)
    "kat_kuerze_fehlt": "Doppelkonsonant/ck/tz im Wort, aber kein 'Wort mit Kürzezeichen'",
    "kat_kuerze_nur_bausteingrenze": "'Wort mit Kürzezeichen', aber der Doppelkonsonant entsteht nur an einer Vorsilbengrenze (ab|biegen) → Bausteinwort",
    "kat_kuerze_ohne_grund": "'Wort mit Kürzezeichen' ohne Doppelkonsonant/ck/tz",
    "kat_ie_fehlt": "ie im Wort, aber kein 'Merkwort mit ie'",
    "kat_ie_ohne_grund": "'Merkwort mit ie' ohne ie",
    "kat_ss_fehlt": "ß im Wort, aber kein 'Merkwort mit ß'",
    "kat_ss_ohne_grund": "'Merkwort mit ß' ohne ß",
    "kat_v_fehlt": "v im Wort, aber kein 'Merkwort mit V'",
    "kat_v_ohne_grund": "'Merkwort mit V' ohne v",
    "kat_x_fehlt": "x im Wort, aber kein 'Merkwort mit X' (chs wird nicht verlangt, da nicht immer ks)",
    "kat_x_ohne_grund": "'Merkwort mit X' ohne x oder chs",
    "kat_qu_fehlt": "qu im Wort, aber kein 'Merkwort mit Qu'",
    "kat_qu_ohne_grund": "'Merkwort mit Qu' ohne qu",
    "kat_doppelvokal_fehlt": "aa/ee/oo im Wort, aber kein 'Merkwort mit doppeltem Vokal'",
    "kat_doppelvokal_ohne_grund": "'Merkwort mit doppeltem Vokal' ohne aa/ee/oo",
    "kat_dehnungs_h_fehlt": "Vokal+h vor l/m/n/r, aber kein 'Merkwort mit Dehnungs-h'",
    "kat_dehnungs_h_ohne_grund": "'Merkwort mit Dehnungs-h' ohne Vokal+h",
    "kat_umlaut_ableitung_fehlt": "ä/äu im Wort, aber weder 'Ableitungswort' noch 'Merkwort mit ä'",
    "kat_ae_ohne_grund": "'Merkwort mit ä' ohne ä",
    "kat_ae_und_ableitung": "'Merkwort mit ä' und 'Ableitungswort' bei nur einem ä (bitte pruefen)",
    "kat_verlaengerung_ng": "'Verlängerungswort' bei Wort auf -ng (g wird nicht durch Verlängern hörbar)",
    "kat_verlaengerung_ohne_auslaut": "'Verlängerungswort', aber kein Wortteil endet auf b/d/g/p/t/k",
    "kat_verlaengerung_nur_ptk": "'Verlängerungswort' bei Auslaut p/t/k (laut Schulvorgabe nur b/d/g)",
    "kat_verlaengerung_fehlt": "Wort endet auf b/d/g (nicht -ng), aber kein 'Verlängerungswort'",
    "kat_mitsprech_kombiniert": "'Mitsprechwort' zusammen mit anderer Kategorie",
    "kat_mitsprech_mit_phaenomen": "'Mitsprechwort', obwohl ein Merk-/Kürzephänomen im Wort steckt",
    "strategie_ohne_kategorie": "Strategietext nennt ein Phaenomen, das nicht als Kategorie gesetzt ist",
    "kategorie_ohne_strategie": "Kategorie gesetzt, aber der Strategietext erwaehnt sie nicht",
    "strategie_zitiert_lemma_falsch": "Strategie zitiert das Lemma in falscher Schreibung",
}

GERMAN_TEXT_FIELDS = [
    "lemma", "silben", "beispielsatz", "begriffserklaerung", "rechtschreibstrategie",
    "fehlschreibungen", "beziehungen", "grammatische_formen", "wortfamilie_basen",
]
# Kyrillische/griechische Doppelgaenger, weiche Trennstriche, Nullbreitezeichen usw.
FOREIGN_CHARS = re.compile(r"[\u0370-\u03ff\u0400-\u04ff\u00ad\u200b-\u200f\u2060\ufeff\u0250-\u02af]")


def slugify(lemma):
    s = lemma.lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss")
    s = re.sub(r"[^a-z0-9]+", "-", s)
    return s.strip("-")


DOUBLE_CONS = re.compile(r"(bb|dd|ff|gg|kk|ll|mm|nn|pp|rr|ss|tt|zz|ck|tz)")


def split_compound_parts(payload):
    """Grobe Annaeherung an die Wortbausteine ueber die Silben."""
    silben = str(payload.get("silben", ""))
    return [s for s in re.split(r"[-·|\s]+", silben) if s]


# Vorsilben, an deren Grenze ein doppelter Buchstabe nur durch Zusammensetzung entsteht
# (ab|biegen, an|nehmen, ver|raten, mit|teilen). Das ist kein Kuerzezeichen.
BOUNDARY_PREFIXES = ["ab", "an", "auf", "aus", "um", "mit", "ver", "er", "zer", "her", "vor", "ent", "un", "in", "dar", "über", "unter"]


def kuerze_candidates(word):
    """Doppelkonsonanten/ck/tz, die nicht nur an einer Vorsilbengrenze entstehen.

    Zusammensetzungen wie Fahr|rad erkennt diese Heuristik nicht sicher; sie
    werden in der inhaltlichen Pruefung behandelt.
    """
    found = []
    for m in DOUBLE_CONS.finditer(word):
        seq, pos = m.group(0), m.start()
        left, right = word[: pos + 1], word[pos + 1 :]
        if seq == "ck":
            found.append(seq)
            continue
        prefix_boundary = left in BOUNDARY_PREFIXES and any(
            right.startswith(w) for w in KNOWN_WORDS if len(w) >= 3 and right[:3] == w[:3]
        )
        boundary = prefix_boundary or is_compound_boundary(left, right)
        if not boundary:
            found.append(seq)
    return found


KNOWN_WORDS = set()


def is_compound_boundary(left, right):
    """True, wenn links ein bekanntes Wort/Stamm endet und rechts ein bekanntes Wort beginnt (Fahr|rad)."""
    if len(left) < 3 or len(right) < 3:
        return False
    left_known = left in KNOWN_WORDS or (left + "en") in KNOWN_WORDS or (left + "n") in KNOWN_WORDS
    right_known = any(right.startswith(w) for w in KNOWN_WORDS if len(w) >= 3 and right[:3] == w[:3])
    return left_known and right_known


def has_dehnungs_h(word):
    return re.search(rf"[{VOWELS}]h[lmnr]", word) is not None


def has_any_vowel_h(word):
    return re.search(rf"[{VOWELS}]h", word) is not None


def ends_with_bdg(word):
    w = word.lower()
    return bool(re.search(r"[bdg]$", w)) and not w.endswith("ng")


def audit_file(path, payload):
    findings = []

    def add(check, detail=""):
        findings.append((check, detail))

    lemma = str(payload.get("lemma", "")).strip()
    low = lemma.lower()
    pos = payload.get("wortart")
    cats = payload.get("rechtschreibkategorien") or []
    catset = set(cats)
    strategy = str(payload.get("rechtschreibstrategie") or "")
    s_low = strategy.lower()

    # --- technisch ---
    # Zweiter Eintrag gleicher Schreibung (arm/Arm): <slug>-<wortart>.json
    homograph_stem = f"{slugify(lemma)}-{str(pos).lower()}"
    if path.stem not in {lemma, slugify(lemma), homograph_stem}:
        add("datei_lemma_abweichung", f"{path.name} vs. '{lemma}' (erwartet {slugify(lemma)}.json)")
    for field in GERMAN_TEXT_FIELDS:
        value = json.dumps(payload.get(field, ""), ensure_ascii=False)
        odd = sorted(set(FOREIGN_CHARS.findall(value)))
        if odd:
            add("fremdzeichen", f"{field}: {' '.join(repr(c) for c in odd)}")
    for field in ["lemma", "wortart", "silben", "beispielsatz", "begriffserklaerung"]:
        if not payload.get(field):
            add("pflichtfeld_leer", field)
    if pos not in VALID_POS:
        add("wortart_ungueltig", str(pos))
    for c in cats:
        if c not in VALID_CATEGORIES:
            add("kategorie_ungueltig", c)
    if not cats:
        add("kategorie_fehlt")
    if len(cats) != len(catset):
        add("kategorie_doppelt", ", ".join(cats))
    if not strategy.strip():
        add("strategie_leer")
    media_ok = any(
        payload.get("bild_datei") == f"{stem}.webp" and payload.get("audio_datei") == f"{stem}.mp3"
        for stem in (lemma, f"{lemma}-{pos}")
    )
    if not media_ok:
        add("medien_dateiname", f"{payload.get('bild_datei')} / {payload.get('audio_datei')}")
    langs = [t.get("language_code") for t in payload.get("uebersetzungen") or []]
    if set(langs) != LANGS or len(langs) != len(LANGS) or any(
        not str(t.get("translation", "")).strip() for t in payload.get("uebersetzungen") or []
    ):
        add("uebersetzung_sprachen", ", ".join(map(str, langs)))
    silben = str(payload.get("silben", ""))
    if silben and re.sub(r"[-·|\s]", "", silben).lower() != re.sub(r"[-\s]", "", low):
        add("silben_passen_nicht", silben)
    if re.search(r"[bcdfghjklmnpqrstvwxzß]-pf(e|en|er|ern|el|eln|end|te|ten|ung|ungen)(-|$)", silben.lower()):
        add("silben_pf", silben)

    grammar = payload.get("grammatische_formen") or {}
    if pos == "Nomen":
        art = grammar.get("artikel")
        if not art or not grammar.get("singular") or not grammar.get("plural"):
            add("grammatik_unvollstaendig", "artikel/singular/plural")
        if art and art not in {"der", "die", "das"}:
            add("artikel_ungueltig", str(art))
        dek = grammar.get("deklination") or {}
        for num in ["singular", "plural"]:
            for case in CASES:
                if not (dek.get(num) or {}).get(case):
                    add("grammatik_unvollstaendig", f"deklination {num} {case}")
        if art in {"der", "die", "das"} and any(
            grammar.get(k) and grammar[k] != "–" and not str(grammar[k]).split(" ")[0] in {"der", "die", "das"}
            for k in ["singular", "plural"]
        ):
            add("nomen_formen_ohne_artikel", f"{grammar.get('singular')} / {grammar.get('plural')}")
        akk = str((dek.get("singular") or {}).get("akkusativ", ""))
        if art == "der" and akk.startswith("der "):
            add("akkusativ_maskulin", akk)
        nom = str((dek.get("singular") or {}).get("nominativ", ""))
        if art in {"der", "die", "das"} and nom and not nom.lower().startswith(art + " "):
            add("deklination_artikel", f"artikel '{art}', Nominativ '{nom}'")
    elif pos == "Verb":
        if not grammar.get("infinitiv"):
            add("grammatik_unvollstaendig", "infinitiv")
        for tense in ["praesens", "perfekt", "praeteritum"]:
            table = grammar.get(tense) or {}
            for p in PERSONS:
                if not table.get(p):
                    add("grammatik_unvollstaendig", f"{tense} {p}")
    elif pos == "Adjektiv":
        for k in ["positiv", "komparativ", "superlativ"]:
            if not grammar.get(k):
                add("grammatik_unvollstaendig", k)

    seen_rel = set()
    for rel in payload.get("beziehungen") or []:
        rt, tl = rel.get("relation_type"), str(rel.get("target_lemma", "")).strip()
        if rt not in {"word_family", "word_field", "synonym"}:
            add("beziehung_typ", str(rt))
        if tl.lower() == low:
            add("beziehung_selbst", f"{rt}: {tl}")
        key = (rt, tl.lower())
        if key in seen_rel:
            add("beziehung_doppelt", f"{rt}: {tl}")
        seen_rel.add(key)

    misspellings = payload.get("fehlschreibungen") or []
    if not misspellings:
        add("fehlschreibung_leer")
    for m in misspellings:
        if str(m).strip() == lemma:
            add("fehlschreibung_gleich_lemma", str(m))

    if re.search(r"[äöüß]", low):
        translit = (low.replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))
        texts = " ".join(
            str(payload.get(k, "")) for k in ["beispielsatz", "begriffserklaerung", "rechtschreibstrategie"]
        ).lower()
        if translit in texts:
            add("umschrift_statt_umlaut", translit)

    # --- Kategorien (Heuristik) ---
    word = low.replace(" ", "")
    internal_doubles = kuerze_candidates(word)
    if internal_doubles and "Wort mit Kürzezeichen" not in catset:
        add("kat_kuerze_fehlt", ", ".join(internal_doubles))
    if "Wort mit Kürzezeichen" in catset and not internal_doubles:
        if DOUBLE_CONS.search(word):
            add("kat_kuerze_nur_bausteingrenze", DOUBLE_CONS.search(word).group(0))
        else:
            add("kat_kuerze_ohne_grund")

    simple = [
        ("ie", "ie", "Merkwort mit ie", "kat_ie"),
        ("ß", "ß", "Merkwort mit ß", "kat_ss"),
        ("v", "v", "Merkwort mit V", "kat_v"),
        ("qu", "qu", "Merkwort mit Qu", "kat_qu"),
    ]
    for needle, _, cat, key in simple:
        if needle in word and cat not in catset:
            add(f"{key}_fehlt")
        if cat in catset and needle not in word:
            add(f"{key}_ohne_grund")
    has_x = "x" in word or "chs" in word
    if "x" in word and "Merkwort mit X" not in catset:
        add("kat_x_fehlt")
    if "Merkwort mit X" in catset and not has_x:
        add("kat_x_ohne_grund")
    if "Merkwort mit ä" in catset and "ä" not in word:
        add("kat_ae_ohne_grund")
    if "Merkwort mit ä" in catset and "Ableitungswort" in catset and word.count("ä") == 1:
        add("kat_ae_und_ableitung", "ä ist entweder ableitbar oder ein Merkwort")
    if re.search(r"(aa|ee|oo)", word) and "Merkwort mit doppeltem Vokal" not in catset:
        add("kat_doppelvokal_fehlt", re.search(r"(aa|ee|oo)", word).group(0))
    if "Merkwort mit doppeltem Vokal" in catset and not re.search(r"(aa|ee|oo)", word):
        add("kat_doppelvokal_ohne_grund")
    if has_dehnungs_h(word) and "Merkwort mit Dehnungs-h" not in catset:
        add("kat_dehnungs_h_fehlt", re.search(rf"[{VOWELS}]h[lmnr]", word).group(0))
    if "Merkwort mit Dehnungs-h" in catset and not has_any_vowel_h(word):
        add("kat_dehnungs_h_ohne_grund")
    if re.search(r"ä", word) and not catset & {"Ableitungswort", "Merkwort mit ä"}:
        add("kat_umlaut_ableitung_fehlt")

    if "Verlängerungswort" in catset:
        if word.endswith("ng"):
            add("kat_verlaengerung_ng")
        else:
            parts = split_compound_parts(payload)
            # Wortteile/Silben oder Woerter im Strategietext, die auf b/d/g enden
            if not ends_with_bdg(word) and not any(ends_with_bdg(p) for p in parts) and not re.search(
                r"[bdg]\b", word
            ):
                if re.search(r"[ptk]$", word) or any(re.search(r"[ptk]$", p) for p in parts):
                    add("kat_verlaengerung_nur_ptk", word[-1])
                else:
                    add("kat_verlaengerung_ohne_auslaut")
    elif ends_with_bdg(word) and pos in {"Nomen", "Adjektiv", "Verb", "Adverb"}:
        add("kat_verlaengerung_fehlt")

    if "Mitsprechwort" in catset and len(catset) > 1:
        add("kat_mitsprech_kombiniert", ", ".join(cats))
    if "Mitsprechwort" in catset and (
        DOUBLE_CONS.search(word) or re.search(r"(ie|ß|v|x|chs|qu|aa|ee|oo)", word) or has_dehnungs_h(word)
    ):
        add("kat_mitsprech_mit_phaenomen")

    strategy_markers = {
        "Verlängerungswort": r"(verlänger|mehrzahl|plural|wir-form|\bwir\b|steiger|die \w+e\b|zwei)",
        "Ableitungswort": r"(ableit|leite .*ab|verwandt|abstamm|kommt von)",
        "Wort mit Kürzezeichen": r"(kurz|doppel(te[nr]?)? ?konsonant|\bck\b|\btz\b|mitlaut)",
        "Merkwort mit ie": r"\bie\b|'ie'|„ie“",
        "Bausteinwort": r"(baustein|zusammengesetzt|besteht aus|steckt|vorsilbe|nachsilbe|endung)",
    }
    for cat, pattern in strategy_markers.items():
        mentioned = re.search(pattern, s_low) is not None
        strict = re.search(r"verlänger", s_low) is not None
        if cat in {"Verlängerungswort"} and strict and cat not in catset:
            add("strategie_ohne_kategorie", cat)
        if cat in catset and strategy.strip() and not mentioned and cat in {"Verlängerungswort", "Ableitungswort"}:
            add("kategorie_ohne_strategie", cat)

    if re.search(r"(stumme[sn]? ?.?h|dehnungs-?h|mit h\b|einem h\b|ein h\b)", s_low) and not has_any_vowel_h(word):
        add("strategie_behauptet_h", strategy[:120])
    if re.search(r"(doppelte[nr]? vokal|zwei (a|e|o)\b|doppel-?(a|e|o)\b)", s_low) and not re.search(r"(aa|ee|oo)", word):
        add("strategie_behauptet_doppelvokal", strategy[:120])

    return findings


def load_all(import_dir):
    entries = []
    for path in sorted(import_dir.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            entries.append((path, None, str(exc)))
            continue
        entries.append((path, payload, None))
    return entries


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--import-dir", default=str(IMPORT_DIR))
    parser.add_argument("--json", help="Kompletten Bericht als JSON schreiben")
    parser.add_argument("--check", action="append", help="Nur diese Pruefung(en) ausgeben")
    parser.add_argument("--list", action="store_true", help="Treffer einzeln auflisten")
    args = parser.parse_args()

    entries = load_all(Path(args.import_dir))
    for _, payload, error in entries:
        if not error:
            KNOWN_WORDS.add(str(payload.get("lemma", "")).lower().replace(" ", ""))
    # Exakte Lemmata (auch aus den Wortordnern), um Verweise auf gleich geschriebene Woerter zu erkennen
    exact_lemmas = {payload.get("lemma") for _, payload, error in entries if not error}
    root = Path(__file__).resolve().parent.parent
    for folder in (root / "data" / "import_words", root / "data" / "import_words_bildwort"):
        for other in folder.glob("*.json"):
            try:
                exact_lemmas.add(json.loads(other.read_text(encoding="utf-8")).get("lemma"))
            except (json.JSONDecodeError, OSError):
                pass
    results = defaultdict(list)
    lemma_index = defaultdict(list)
    for path, payload, error in entries:
        if error:
            results["json_ungueltig"].append({"datei": path.name, "detail": error})
            continue
        lemma_index[unicodedata.normalize("NFC", str(payload.get("lemma", ""))).lower()].append(
            (path.name, payload.get("lemma"), payload.get("wortart")))
        for check, detail in audit_file(path, payload):
            if check == "beziehung_selbst" and detail.split(": ", 1)[-1] in exact_lemmas \
                    and detail.split(": ", 1)[-1] != payload.get("lemma"):
                continue  # gleiche Schreibung, anderes Wort (Deutsch -> deutsch)
            results[check].append({"datei": path.name, "lemma": payload.get("lemma"), "detail": detail})
    norm = lambda t: re.sub(r"[^a-z0-9]", "", str(t).lower().replace("ä", "ae").replace("ö", "oe").replace("ü", "ue").replace("ß", "ss"))
    lemma_norms = {norm(l): l for l in lemma_index}
    for path, payload, error in entries:
        if error:
            continue
        own = norm(payload.get("lemma", ""))
        for m in payload.get("fehlschreibungen") or []:
            nm = norm(m)
            if nm and nm != own and nm in lemma_norms:
                results["fehlschreibung_ist_anderes_wort"].append(
                    {"datei": path.name, "lemma": payload.get("lemma"), "detail": f"{m} (= Eintrag '{lemma_norms[nm]}')"}
                )
            elif nm == own and str(m).strip() != str(payload.get("lemma", "")).strip():
                results["fehlschreibung_nur_umschrift"].append(
                    {"datei": path.name, "lemma": payload.get("lemma"), "detail": str(m)}
                )
    exact_pos = {payload.get("lemma"): payload.get("wortart") for _, payload, error in entries if not error}
    pos_index = {
        norm(payload.get("lemma", "")): payload.get("wortart")
        for _, payload, error in entries
        if not error
    }
    for path, payload, error in entries:
        if error:
            continue
        own_pos = payload.get("wortart")
        family_targets = set()
        for rel in payload.get("beziehungen") or []:
            target = rel.get("target_lemma", "")
            target_pos = exact_pos.get(target) or pos_index.get(norm(target))
            if rel.get("relation_type") == "word_family":
                family_targets.add(norm(target))
            if rel.get("relation_type") in {"word_field", "synonym"} and target_pos and target_pos != own_pos:
                results[f"{rel['relation_type']}_wortart"].append(
                    {"datei": path.name, "lemma": payload.get("lemma"), "detail": f"{target} ({target_pos} statt {own_pos})"}
                )
        for rel in payload.get("beziehungen") or []:
            if rel.get("relation_type") == "word_field" and norm(rel.get("target_lemma", "")) in family_targets:
                results["wortfeld_und_familie"].append(
                    {"datei": path.name, "lemma": payload.get("lemma"), "detail": rel.get("target_lemma")}
                )
        for base in payload.get("wortfamilie_basen") or []:
            if base != base.lower():
                results["basis_nicht_klein"].append({"datei": path.name, "lemma": payload.get("lemma"), "detail": base})
    for lemma, items in lemma_index.items():
        # Gleiche Schreibung ist erlaubt bei anderem Lemma (Gross-/Kleinschreibung) und anderer Wortart.
        clash = any(
            a[1] == b[1] or a[2] == b[2]
            for i, a in enumerate(items) for b in items[i + 1:]
        )
        if clash:
            results["lemma_doppelt"].append({"lemma": lemma, "detail": ", ".join(item[0] for item in items)})

    selected = args.check or sorted(results)
    print(f"Gepruefte Dateien: {len(entries)}")
    for check in selected:
        items = results.get(check, [])
        print(f"{len(items):6d}  {check:36s} {CHECK_DESCRIPTIONS.get(check, '')}")
        if args.list:
            for item in items:
                print(f"        - {item.get('lemma', item.get('datei'))}: {item.get('detail', '')}")
    if args.json:
        Path(args.json).write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
