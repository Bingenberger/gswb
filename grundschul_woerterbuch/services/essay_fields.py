"""Wortfelder fuer den Aufsatz: Statt "sagen" lieber fluestern, rufen, antworten ...

Die Inhalte stehen in data/wortfelder_aufsatz.json:
[{"lemma": "sagen", "einleitung": "...", "gruppen": [{"name": "leise", "woerter": ["fluestern", ...]}]}]
Woerter, die (noch) nicht im Woerterbuch stehen, werden ohne Link angezeigt.
"""
import json
from pathlib import Path


class EssayFieldService:
    def __init__(self, path, repository):
        self.path = Path(path)
        self.repository = repository
        self._fields = None

    def _load(self):
        if self._fields is None:
            try:
                self._fields = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self._fields = []
        return self._fields

    def all(self):
        return [{"lemma": field["lemma"], "einleitung": field.get("einleitung", "")} for field in self._load()]

    def has(self, lemma):
        return any(field["lemma"] == lemma for field in self._load())

    def get(self, lemma):
        field = next((field for field in self._load() if field["lemma"] == lemma), None)
        if field is None:
            return None
        groups = [
            {
                "name": group["name"],
                "words": [
                    {"lemma": word, "known": self.repository.get_word_by_lemma(word) is not None}
                    for word in group["woerter"]
                ],
            }
            for group in field["gruppen"]
        ]
        return {"lemma": field["lemma"], "einleitung": field.get("einleitung", ""), "groups": groups}
