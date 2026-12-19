import re
from difflib import SequenceMatcher

try:
    from rapidfuzz import fuzz, process
except ImportError:  # pragma: no cover - Fallback fuer sehr kleine lokale Setups.
    fuzz = None
    process = None


class SearchService:
    def __init__(self, repository):
        self.repository = repository
        self._search_terms_cache = None
        self._form_index_cache = None

    def invalidate_cache(self):
        self._search_terms_cache = None
        self._form_index_cache = None

    def _get_search_terms(self):
        if self._search_terms_cache is None:
            self._search_terms_cache = self.repository.get_search_terms()
        return self._search_terms_cache

    # Woerter, die vor einer Beugungsform stehen ("ich", "die", "am" ...), werden entfernt:
    # "ist gewesen" -> "gewesen", "die Räder" -> "Räder", "am größten" -> "größten".
    FORM_PREFIXES = {
        "der", "die", "das", "des", "dem", "den", "am", "ich", "du", "er", "es", "wir", "ihr", "sie",
        "bin", "bist", "ist", "sind", "seid", "habe", "hast", "hat", "haben", "habt",
    }

    def _get_form_index(self):
        """Ordnet Beugungsformen (Räder, ist, versteckt, größer) ihrer Grundform zu."""
        if self._form_index_cache is None:
            index = {}
            for item in self._get_search_terms().get("forms", []):
                # " / " trennt Varianten ("der Schüler / die Schülerin"), "ist/hat" ist ein Hilfsverb-Paar.
                for part in re.split(r"\s+/\s+", item["form"]):
                    key = self.normalize(self.strip_form_prefixes(part))
                    if key:
                        index.setdefault(key, {"lemma": item["lemma"], "part_of_speech": item["part_of_speech"]})
            self._form_index_cache = index
        return self._form_index_cache

    def strip_form_prefixes(self, text):
        words = (text or "").split()
        while len(words) > 1 and all(w in self.FORM_PREFIXES for w in words[0].lower().split("/")):
            words = words[1:]
        return " ".join(words)

    def get_word_by_form(self, query):
        """Sucht die Grundform zu einer Beugungsform; "am größten" findet wie "größten" das Wort groß."""
        index = self._get_form_index()
        return index.get(self.normalize(query)) or index.get(self.normalize(self.strip_form_prefixes(query)))

    @staticmethod
    def normalize(text):
        if not text:
            return ""
        normalized = text.strip().lower()
        replacements = {
            "ä": "ae",
            "ö": "oe",
            "ü": "ue",
            "ß": "ss",
        }
        for old, new in replacements.items():
            normalized = normalized.replace(old, new)
        normalized = re.sub(r"[^a-z0-9]+", "", normalized)
        return normalized

    def resolve_exact(self, query):
        """Wie resolve_query()["match"], loest aber gleiche Schreibung ueber die exakte Schreibweise auf
        (Arm -> Nomen, arm -> Adjektiv). Ohne passende Schreibweise: None."""
        resolved = self.resolve_query(query)
        if resolved.get("match"):
            return resolved["match"]
        query = (query or "").strip()
        return next((choice for choice in resolved.get("choices") or [] if choice["lemma"] == query), None)

    def resolve_query(self, query):
        normalized = self.normalize(query)
        if not normalized:
            return {"match": None, "suggestions": [], "choices": []}

        direct_matches = self.repository.get_words_by_normalized_lemma(normalized)
        if len(direct_matches) > 1:
            # Gleiche Schreibung, verschiedene Woerter (arm/Arm): das Kind waehlt selbst.
            return {"match": None, "suggestions": [], "choices": direct_matches}
        if direct_matches:
            return {"match": direct_matches[0], "suggestions": [], "choices": []}

        misspelling_match = self.repository.get_word_by_misspelling(normalized)
        if misspelling_match:
            return {"match": misspelling_match, "suggestions": [], "choices": []}

        form_match = self.get_word_by_form(query)
        if form_match:
            return {"match": {"lemma": form_match["lemma"]}, "suggestions": [], "choices": []}

        suggestions = self.autocomplete(query)
        exact_suggestion = next((item for item in suggestions if item["lemma_normalized"] == normalized), None)
        if exact_suggestion:
            return {"match": {"lemma": exact_suggestion["lemma"]}, "suggestions": suggestions, "choices": []}

        return {"match": None, "suggestions": suggestions, "choices": []}

    def autocomplete(self, query, limit=8):
        normalized = self.normalize(query)
        if not normalized:
            return []

        suggestions = []
        seen = set()

        for direct_match in self.repository.get_words_by_normalized_lemma(normalized):
            self._add_suggestion(
                suggestions,
                seen,
                direct_match["lemma"],
                direct_match["part_of_speech"],
                "exact",
            )

        form_match = self.get_word_by_form(query)
        if form_match:
            self._add_suggestion(suggestions, seen, form_match["lemma"], form_match["part_of_speech"], "form")

        prefix_matches = self.repository.get_prefix_matches(normalized, limit=limit)
        for item in prefix_matches:
            match_type = "exact" if self.normalize(item["lemma"]) == normalized else "prefix"
            self._add_suggestion(suggestions, seen, item["lemma"], item["part_of_speech"], match_type)

        misspelling_matches = self.repository.get_misspelling_prefix_matches(normalized, limit=limit)
        for item in misspelling_matches:
            self._add_suggestion(suggestions, seen, item["lemma"], item["part_of_speech"], "fehlschreibung")

        fuzzy_matches = self._fuzzy_candidates(normalized, limit=limit)
        for item in fuzzy_matches:
            self._add_suggestion(
                suggestions,
                seen,
                item["lemma"],
                item["part_of_speech"],
                "meintest-du",
                score=item["score"],
            )

        return suggestions[:limit]

    def _add_suggestion(self, suggestions, seen, lemma, part_of_speech, match_type, score=None):
        if lemma in seen:
            return
        seen.add(lemma)
        suggestions.append(
            {
                "lemma": lemma,
                "lemma_normalized": self.normalize(lemma),
                "part_of_speech": part_of_speech,
                "match_type": match_type,
                "score": score,
            }
        )

    def _fuzzy_candidates(self, normalized_query, limit=8):
        search_terms = self._get_search_terms()
        choices = {}

        # Je Normalform eine Liste, damit gleich geschriebene Woerter (arm/Arm) beide bleiben.
        for word in search_terms["words"]:
            choices.setdefault(word["normalized_lemma"], []).append({
                "lemma": word["lemma"],
                "part_of_speech": word["part_of_speech"],
            })

        for variant in search_terms["misspellings"]:
            choices.setdefault(
                variant["variant"],
                [{"lemma": variant["lemma"], "part_of_speech": variant["part_of_speech"]}],
            )

        if process and fuzz:
            matches = process.extract(
                normalized_query,
                choices.keys(),
                scorer=fuzz.WRatio,
                limit=limit,
                score_cutoff=70,
            )
        else:
            scored = []
            for key in choices:
                score = int(SequenceMatcher(None, normalized_query, key).ratio() * 100)
                if score >= 70:
                    scored.append((key, score, None))
            matches = sorted(scored, key=lambda item: item[1], reverse=True)[:limit]

        fuzzy_results = []
        added = set()
        for key, score, _ in matches:
            for item in choices[key]:
                if item["lemma"] in added:
                    continue
                fuzzy_results.append(
                    {
                        "lemma": item["lemma"],
                        "part_of_speech": item["part_of_speech"],
                        "score": score,
                    }
                )
                added.add(item["lemma"])
        return fuzzy_results
