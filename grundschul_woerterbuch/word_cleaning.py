"""Technische Bereinigung von Wort-Eintraegen (JSON-Payloads).

Wird von scripts/clean_word_json.py (Dateien bereinigen), scripts/import_words.py
(beim Import) und den Generatorskripten (vor dem Speichern) genutzt, damit
dieselben Fehler nicht wieder in die Daten gelangen:

- kyrillische Buchstaben, die Sprachmodelle in deutsche Woerter mischen
  ("Abbiегung"), werden in lateinische umgeschrieben;
- weiche Trennstriche und unsichtbare Zeichen werden entfernt;
- Fehlschreibungen, die das Wort selbst oder ein anderes Wort des
  Woerterbuchs sind, sowie doppelte Fehlschreibungen werden entfernt;
- Beziehungen auf das Wort selbst, doppelte Beziehungen und Wortfeld-/Synonym-Ziele,
  die schon in der Wortfamilie stehen, werden entfernt;
- Wortfamilien-Basen werden kleingeschrieben (Konvention: Wortstamm, z. B. fahr).
"""

import re

# Lautliche Umschrift; deckt die beobachteten Faelle ab (е, н, г, о, р, а, м, т, ф, с ...).
CYRILLIC_TO_LATIN = {
    "а": "a", "б": "b", "в": "w", "г": "g", "д": "d", "е": "e", "ё": "e", "ж": "sch",
    "з": "s", "и": "i", "й": "j", "к": "k", "л": "l", "м": "m", "н": "n", "о": "o",
    "п": "p", "р": "r", "с": "s", "т": "t", "у": "u", "ф": "f", "х": "ch", "ц": "z",
    "ч": "tsch", "ш": "sch", "щ": "schtsch", "ъ": "", "ы": "y", "ь": "", "э": "e",
    "ю": "ju", "я": "ja",
}
INVISIBLE = re.compile(r"[­​-‏⁠﻿]")
CYRILLIC = re.compile(r"[Ѐ-ӿ]")
OTHER_FOREIGN = re.compile(r"[Ͱ-Ͽɐ-ʯ]")

TEXT_FIELDS = ["lemma", "silben", "beispielsatz", "begriffserklaerung", "rechtschreibstrategie"]


def normalize_for_compare(text):
    """Entspricht SearchService.normalize (ohne Import-Abhaengigkeit)."""
    text = str(text or "").strip().lower()
    for old, new in {"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"}.items():
        text = text.replace(old, new)
    return re.sub(r"[^a-z0-9]+", "", text)


def _transliterate_char(char):
    lower = char.lower()
    latin = CYRILLIC_TO_LATIN.get(lower, "")
    return latin.upper() if char != lower and latin else latin


def clean_text(value):
    if not isinstance(value, str):
        return value
    value = INVISIBLE.sub("", value)
    if CYRILLIC.search(value):
        value = CYRILLIC.sub(lambda m: _transliterate_char(m.group(0)), value)
    return value


def _clean_nested(value):
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, list):
        return [_clean_nested(item) for item in value]
    if isinstance(value, dict):
        return {key: _clean_nested(item) for key, item in value.items()}
    return value


def clean_payload(payload, known_lemmas=None, known_exact_lemmas=None):
    """Bereinigt einen Payload und gibt (payload, aenderungen) zurueck.

    known_lemmas: optional eine Menge normalisierter Lemmata des ganzen
    Woerterbuchs; Fehlschreibungen, die ein anderes echtes Wort sind, werden
    dann entfernt.
    """
    changes = []
    original = payload

    payload = dict(payload)
    for field in TEXT_FIELDS + ["wortfamilie_basen", "grammatische_formen", "beziehungen", "fehlschreibungen"]:
        if field in payload:
            cleaned = _clean_nested(payload[field])
            if cleaned != payload[field]:
                changes.append(f"Zeichen bereinigt in {field}")
            payload[field] = cleaned

    lemma = str(payload.get("lemma", "")).strip()
    own = normalize_for_compare(lemma)

    misspellings, seen = [], set()
    for variant in payload.get("fehlschreibungen") or []:
        variant = str(variant).strip()
        norm = normalize_for_compare(variant)
        if not variant or OTHER_FOREIGN.search(variant):
            reason = "leer/fremde Zeichen"
        elif norm == own:
            reason = "gleich dem Wort"
        elif known_lemmas is not None and norm in known_lemmas:
            reason = "anderes Wort des Woerterbuchs"
        elif norm in seen:
            reason = "doppelt"
        else:
            seen.add(norm)
            misspellings.append(variant)
            continue
        changes.append(f"Fehlschreibung '{variant}' entfernt ({reason})")
    if "fehlschreibungen" in payload:
        payload["fehlschreibungen"] = misspellings

    relations, seen_rel = [], set()
    for relation in payload.get("beziehungen") or []:
        target = str(relation.get("target_lemma", "")).strip()
        key = (relation.get("relation_type"), target.casefold())
        # Ein Ziel, das sich nur in Gross-/Kleinschreibung unterscheidet, ist ein eigenes Wort,
        # wenn es als Lemma existiert (gleiche Schreibung, verschiedene Woerter: Deutsch/deutsch).
        homograph = known_exact_lemmas is not None and target != lemma and target in known_exact_lemmas
        if not target or (target.casefold() == lemma.casefold() and not homograph):
            changes.append(f"Beziehung auf sich selbst entfernt ({relation.get('relation_type')}: {target})")
            continue
        if key in seen_rel:
            changes.append(f"doppelte Beziehung entfernt ({relation.get('relation_type')}: {target})")
            continue
        seen_rel.add(key)
        relations.append({**relation, "target_lemma": target})
    # Ein Wort der eigenen Wortfamilie gehoert nicht zusaetzlich ins Wortfeld/zu den Synonymen.
    family = {r["target_lemma"].casefold() for r in relations if r.get("relation_type") == "word_family"}
    kept = []
    for relation in relations:
        if relation.get("relation_type") in {"word_field", "synonym"} and relation["target_lemma"].casefold() in family:
            changes.append(f"Beziehung entfernt, Ziel steht schon in der Wortfamilie ({relation.get('relation_type')}: {relation['target_lemma']})")
            continue
        kept.append(relation)
    relations = kept
    if "beziehungen" in payload:
        payload["beziehungen"] = relations

    bases, seen_bases = [], set()
    for base in payload.get("wortfamilie_basen") or []:
        # Konvention: Wortstamm in Kleinschreibung (fahr, hand, gesund)
        base = re.sub(r"\s+", " ", str(base).strip()).lower()
        if base and base.casefold() not in seen_bases:
            seen_bases.add(base.casefold())
            bases.append(base)
    if "wortfamilie_basen" in payload and bases != payload.get("wortfamilie_basen"):
        changes.append("Wortfamilien-Basis vereinheitlicht (klein, ohne Dubletten)")
        payload["wortfamilie_basen"] = bases

    categories = list(dict.fromkeys(payload.get("rechtschreibkategorien") or []))
    if categories != (payload.get("rechtschreibkategorien") or []):
        changes.append("doppelte Rechtschreibkategorie entfernt")
        payload["rechtschreibkategorien"] = categories

    return payload, changes
