"""Wortlisten von Lehrkraeften: ohne Konto, mit geheimem Bearbeitungslink.

Eine Liste hat eine oeffentliche Kennung fuer Kinder (/liste/<public_id>) und einen
geheimen Bearbeitungsschluessel (/liste/bearbeiten/<token>). Gespeichert wird nur ein
Hash des Schluessels. Listen enthalten nur Woerter des Woerterbuchs und einen Titel,
also keine personenbezogenen Daten.
"""

import datetime
import hashlib
import re
import secrets

from ..db import get_connection

MAX_WORDS = 100
MAX_TITLE = 80


def _hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")


def split_word_input(text):
    """Zerlegt die Eingabe der Lehrkraft (eine Zeile, Komma oder Semikolon je Wort)."""
    parts = re.split(r"[\n,;]+", text or "")
    return [" ".join(part.split()) for part in parts if part.strip()]


def clean_title(title):
    title = " ".join((title or "").split())[:MAX_TITLE]
    return title or "Meine Wortliste"


class WordListStore:
    def __init__(self, database_path):
        self.database_path = database_path

    def _connect(self):
        return get_connection(self.database_path)

    def create(self, title, lemmas):
        public_id = secrets.token_urlsafe(6)
        edit_token = secrets.token_urlsafe(24)
        now = _now()
        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO word_lists (public_id, edit_token_hash, title, created_at, updated_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (public_id, _hash(edit_token), clean_title(title), now, now),
            )
            self._write_items(connection, cursor.lastrowid, lemmas)
        return public_id, edit_token

    def update(self, edit_token, title, lemmas):
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id FROM word_lists WHERE edit_token_hash = ?", (_hash(edit_token),)
            ).fetchone()
            if not row:
                return False
            connection.execute(
                "UPDATE word_lists SET title = ?, updated_at = ? WHERE id = ?", (clean_title(title), _now(), row["id"])
            )
            connection.execute("DELETE FROM word_list_items WHERE list_id = ?", (row["id"],))
            self._write_items(connection, row["id"], lemmas)
        return True

    def delete(self, edit_token):
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM word_lists WHERE edit_token_hash = ?", (_hash(edit_token),))
        return cursor.rowcount > 0

    def get_by_public_id(self, public_id):
        return self._load("public_id = ?", public_id)

    def get_by_edit_token(self, edit_token):
        return self._load("edit_token_hash = ?", _hash(edit_token))

    def _load(self, condition, value):
        with self._connect() as connection:
            row = connection.execute(
                f"SELECT id, public_id, title, created_at, updated_at FROM word_lists WHERE {condition}", (value,)
            ).fetchone()
            if not row:
                return None
            items = connection.execute(
                "SELECT lemma FROM word_list_items WHERE list_id = ? ORDER BY position", (row["id"],)
            ).fetchall()
        result = dict(row)
        result["lemmas"] = [item["lemma"] for item in items]
        return result

    @staticmethod
    def _write_items(connection, list_id, lemmas):
        for position, lemma in enumerate(lemmas[:MAX_WORDS]):
            connection.execute(
                "INSERT INTO word_list_items (list_id, position, lemma) VALUES (?, ?, ?)", (list_id, position, lemma)
            )
