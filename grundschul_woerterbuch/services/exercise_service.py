"""Uebungen zu den Rechtschreibstrategien (FRESCH mit den Regeln der Schule).

Drei Uebungsarten, alle ohne Anmeldung und ohne gespeicherte Ergebnisse:
- luecke: Die schwierige Stelle des Wortes fehlt (Hun_, Ba__), das Kind waehlt zwischen
  richtiger und typisch falscher Schreibung. Der Hinweis nennt die passende Strategie.
- merken: Wort anschauen, abdecken, aus dem Gedaechtnis schreiben, vergleichen.
- silben: Silben zaehlen (Schwingen), danach werden die Silbenboegen gezeigt.
Falsche Schreibungen werden nur als Auswahl in der Luecke gezeigt, nie als ganzes Wort.
"""

import random
import re

from ..db import get_connection

MAX_ITEMS = 20

# Reihenfolge = Vorrang, wenn ein Wort mehrere Kategorien hat
GAP_RULES = [
    "Verlängerungswort",
    "Wort mit Kürzezeichen",
    "Ableitungswort",
    "Merkwort mit ä",
    "Merkwort mit ie",
    "Merkwort mit Dehnungs-h",
    "Merkwort mit ß",
    "Merkwort mit doppeltem Vokal",
    "Merkwort mit V",
    "Merkwort mit X",
    "Merkwort mit Qu",
]

HARD_SOFT = {"b": "p", "d": "t", "g": "k"}
DOUBLE = re.compile(r"(ck|tz|bb|dd|ff|gg|ll|mm|nn|pp|rr|ss|tt|kk|zz)")
STRATEGY_NAMES = {
    "Verlängerungswort": "Verlängern",
    "Wort mit Kürzezeichen": "Kurz oder lang?",
    "Ableitungswort": "Ableiten",
}


def _strip_article(text):
    words = (text or "").split()
    if len(words) > 1 and words[0].lower() in {"der", "die", "das"}:
        words = words[1:]
    return " ".join(words)


def _gap(lemma, start, end, correct, wrong):
    options = [correct, wrong]
    random.shuffle(options)
    return {"before": lemma[:start], "after": lemma[end:], "answer": correct, "options": options}


PREFIXES = {"ab", "an", "auf", "aus", "um", "ver", "zer", "er", "ent", "be", "ge", "in", "mit", "un", "vor", "weg", "her", "hin"}


def is_boundary(low, start, known):
    """True, wenn der Doppelbuchstabe an einer Bausteingrenze steht (Fahr|rad, ab|biegen)."""
    left, right = low[: start + 1], low[start + 1:]
    if not known:
        return left in PREFIXES
    left_ok = left in PREFIXES or left in known
    right_ok = any(right.startswith(w) for w in known if len(w) >= 3 and right[:1] == w[:1])
    return left_ok and right_ok


def _hardening_position(low):
    """Position eines b/d/g, das man erst durch Verlaengern hoert: am Wortende (Hund) oder am
    Ende eines Bausteins vor einem Konsonanten (Armband|uhr, Berg|werk, lebt). Nicht bei -ng
    und nicht bei den Vorsilben ab-/ob-."""
    if low and low[-1] in HARD_SOFT and not low.endswith("ng"):
        return len(low) - 1
    for i in range(1, len(low) - 1):
        if low[i] not in HARD_SOFT or low[i + 1] in "aeiouäöüy" or low[i + 1] == low[i]:
            continue
        if low[i] == "g" and low[i - 1] == "n":
            continue
        if i == 1 and low[:2] in ("ab", "ob"):
            continue
        return i
    return None


def build_gap(word, known=None, prefer=None):
    """Liefert die Lueckenaufgabe fuer ein Wort oder None, wenn keine Strategie-Stelle passt.

    known: Menge bekannter Woerter/Stämme in Kleinschreibung fuer die Bausteingrenzen-Pruefung."""
    lemma = word["lemma"]
    low = lemma.lower()
    categories = word.get("categories") or []
    order = ([prefer] if prefer in GAP_RULES else []) + [c for c in GAP_RULES if c != prefer]
    for category in order:
        if category not in categories:
            continue
        gap = None
        hint = None
        if category == "Verlängerungswort":
            pos = _hardening_position(low)
            if pos is not None:
                gap = _gap(lemma, pos, pos + 1, lemma[pos], HARD_SOFT[low[pos]])
                extension = word.get("extension") if pos == len(lemma) - 1 else None
                hint = f"Verlängere: {extension}" if extension else "Verlängere das Wort oder den Wortbaustein, dann hörst du es."
        elif category == "Wort mit Kürzezeichen":
            match = next((m for m in DOUBLE.finditer(low) if not is_boundary(low, m.start(), known)), None)
            if match:
                group = match.group(1)
                single = {"ck": "k", "tz": "z"}.get(group, group[0])
                gap = _gap(lemma, match.start(), match.end(), lemma[match.start():match.end()], single)
                hint = "Sprich das Wort deutlich: Ist der Laut davor kurz oder lang?"
        elif category in ("Ableitungswort", "Merkwort mit ä"):
            match = re.search(r"äu|ä", low)
            if match:
                text = lemma[match.start():match.end()]
                wrong = "eu" if text.lower() == "äu" else "e"
                gap = _gap(lemma, match.start(), match.end(), text, wrong if text.islower() else wrong.capitalize())
                hint = "Gibt es ein verwandtes Wort mit a oder au?" if category == "Ableitungswort" else "Das musst du dir merken."
        elif category == "Merkwort mit ie":
            match = re.search(r"ie", low)
            if match:
                gap = _gap(lemma, match.start(), match.end(), lemma[match.start():match.end()], lemma[match.start()])
                hint = "Langes i – das musst du dir merken."
        elif category == "Merkwort mit Dehnungs-h":
            match = re.search(r"[aeiouäöü]h(?=[lmnrt]|$)", low)
            if match:
                text = lemma[match.start():match.end()]
                gap = _gap(lemma, match.start(), match.end(), text, text[0])
                hint = "Hörst du das h? Nein – das musst du dir merken."
        elif category == "Merkwort mit ß":
            pos = low.find("ß")
            if pos >= 0:
                gap = _gap(lemma, pos, pos + 1, "ß", "ss")
                hint = "Nach einem langen Laut schreibt man ß."
        elif category == "Merkwort mit doppeltem Vokal":
            match = re.search(r"aa|ee|oo", low)
            if match:
                text = lemma[match.start():match.end()]
                gap = _gap(lemma, match.start(), match.end(), text, text[0])
                hint = "Das musst du dir merken."
        elif category == "Merkwort mit V":
            pos = low.find("v")
            if pos >= 0:
                gap = _gap(lemma, pos, pos + 1, lemma[pos], "F" if lemma[pos].isupper() else "f")
                hint = "Das musst du dir merken."
        elif category == "Merkwort mit X":
            match = re.search(r"chs|x", low)
            if match:
                text = lemma[match.start():match.end()]
                gap = _gap(lemma, match.start(), match.end(), text, "ks")
                hint = "Das musst du dir merken."
        elif category == "Merkwort mit Qu":
            pos = low.find("qu")
            if pos >= 0:
                text = lemma[pos:pos + 2]
                gap = _gap(lemma, pos, pos + 2, text, "Kw" if text[0].isupper() else "kw")
                hint = "Das musst du dir merken."
        if gap:
            gap["category"] = category
            gap["hint"] = hint
            return gap
    return None


class ExerciseService:
    def __init__(self, database_path, image_dir, audio_dir, icons=None, images=None):
        from pathlib import Path

        self.database_path = database_path
        self.image_dir = Path(image_dir)
        self.audio_dir = Path(audio_dir)
        self.icons = icons or {}
        self.images = images
        self._known = None

    def known_words(self):
        """Woerter und Verbstaemme fuer die Bausteingrenzen-Pruefung (einmal geladen)."""
        if self._known is None:
            with get_connection(self.database_path) as connection:
                lemmas = [r[0].lower() for r in connection.execute("SELECT lemma FROM words WHERE lemma NOT LIKE '% %'")]
            known = set(lemmas)
            for lemma in lemmas:
                for ending in ("en", "n"):
                    if lemma.endswith(ending) and len(lemma) - len(ending) >= 3:
                        known.add(lemma[: -len(ending)])
                        break
            self._known = known
        return self._known

    def _query(self, where, params, limit=None, shuffle=False):
        query = f"""
            SELECT w.id, w.lemma, w.syllables, w.part_of_speech, w.spelling_strategy,
                   w.image_filename, w.audio_filename, w.grade_level,
                   w.example_sentence, n.article, n.plural_form, a.comparative_form,
                   (SELECT GROUP_CONCAT(category, '|') FROM spelling_categories sc WHERE sc.word_id = w.id) AS categories
            FROM words w
            LEFT JOIN noun_forms n ON n.word_id = w.id
            LEFT JOIN adjective_forms a ON a.word_id = w.id
            WHERE {where}
        """
        with get_connection(self.database_path) as connection:
            rows = [dict(row) for row in connection.execute(query, params).fetchall()]
        if shuffle:
            random.shuffle(rows)
        return rows[:limit] if limit else rows

    def words_for_lemmas(self, lemmas):
        if not lemmas:
            return []
        rows = self._query(f"w.lemma IN ({','.join('?' for _ in lemmas)})", list(lemmas))
        order = {lemma: i for i, lemma in enumerate(lemmas)}
        return sorted(rows, key=lambda r: order.get(r["lemma"], 0))

    def random_words(self, category=None, grade_level=None, limit=10):
        conditions, params = ["w.lemma NOT LIKE '% %'"], []
        if category:
            conditions.append("EXISTS (SELECT 1 FROM spelling_categories sc WHERE sc.word_id = w.id AND sc.category = ?)")
            params.append(category)
        if grade_level:
            conditions.append("w.grade_level = ?")
            params.append(grade_level)
        return self._query(" AND ".join(conditions), params, limit=limit, shuffle=True)

    def build_items(self, rows, prefer=None, limit=MAX_ITEMS):
        items = []
        for row in rows[:limit]:
            categories = row["categories"].split("|") if row["categories"] else []
            extension = _strip_article(row.get("plural_form")) or row.get("comparative_form")
            word = {"lemma": row["lemma"], "categories": categories, "extension": extension}
            syllables = [s.strip() for s in (row["syllables"] or row["lemma"]).split("-") if s.strip()]
            if self.images is not None:
                image = self.images.url(row["lemma"], row["image_filename"])
            elif row["image_filename"] and (self.image_dir / row["image_filename"]).exists():
                image = f"/static/images/{row['image_filename']}"
            else:
                image = None
            audio = row["audio_filename"] if row["audio_filename"] and (self.audio_dir / row["audio_filename"]).exists() else None
            gap = build_gap(word, self.known_words(), prefer=prefer)
            items.append({
                "lemma": row["lemma"],
                "syllables": syllables,
                "part_of_speech": row["part_of_speech"],
                "categories": categories,
                "strategy": row["spelling_strategy"],
                "sentence": row.get("example_sentence"),
                "article": row.get("article") if row["part_of_speech"] == "Nomen" else None,
                "image": image,
                "audio": f"/static/audio/{audio}" if audio else None,
                "gap": gap,
                "icon": f"/static/{self.icons[gap['category']]}" if gap and gap["category"] in self.icons else None,
            })
        return items
