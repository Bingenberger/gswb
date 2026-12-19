# Gleiche Schreibung (arm/Arm): Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Zwei Einträge mit gleicher normalisierter Schreibung, aber anderem Lemma (Groß- und Kleinschreibung) und anderer Wortart erlauben, in der Serverfassung und offline.

**Architecture:** Die Identität bleibt das exakte Lemma. Nur die Datenbank-Einschränkung, die Import-Duplikatprüfung, die Suche, die Dateinamen und die Offline-Suche werden auf „mehrere Treffer je Schreibung“ umgestellt.

**Tech Stack:** Python 3, Flask, SQLite, unittest, Vanilla-JS-Template der Offline-Fassung.

**Spec:** `docs/superpowers/specs/2026-12-19-gleiche-schreibung-design.md`

## Global Constraints

- Homographen nur bei **anderem exaktem Lemma UND anderer Wortart**. Gleiche Wortart und gleiche Normalform bleiben ein Importfehler.
- Bestehende URLs `/word/<lemma>` zeigen weiter auf denselben Eintrag.
- Dateiname des zweiten Eintrags: `<slug>-<wortart klein>.json`. Mediendateien: `<lemma>-<Wortart>.webp` und `<lemma>-<Wortart>.mp3`.
- Testbefehl: `venv/bin/python -m unittest discover -s tests`. Erwartet: alles grün außer dem bekannten Fehler `test_word_lists…test_create_view_and_api` (segno fehlt).

## Review Focus

1. **Migration einer vorhandenen Datenbank mit Daten:** Die IDs bleiben, Beziehungen und Wortlisten zeigen danach auf dieselben Wörter, und das Ergebnis ist idempotent.
2. **Suche „Arm“ mit großem A:** Es kommt trotzdem die Auswahl, weil Kinder die Schreibung erst lernen.
3. **Autocomplete und `/api/autocomplete`:** Beide Einträge erscheinen, mit Wortart unterscheidbar.
4. **Fehlschreibung, die bei beiden Einträgen vorkommt:** Kein Absturz, ein Treffer.
5. **Offline-Fassung:** Ein Link `#/wort/arm` öffnet das Adjektiv, `#/wort/Arm` das Nomen.

---

### Task 1: Datenbank ohne `normalized_lemma UNIQUE`, mit Migration

**Files:** Modify `grundschul_woerterbuch/db.py`. Test: `tests/test_homographs.py` (neu).

- [ ] **Test** `test_init_db_allows_same_normalized_lemma`: Nach `init_db` lassen sich `("arm","arm","Adjektiv")` und `("Arm","arm","Nomen")` einfügen. Ein zweites `"Arm"` wirft `sqlite3.IntegrityError`.
- [ ] **Test** `test_migration_keeps_ids_and_relations`:
  - Lege eine DB mit dem alten Schema an (`normalized_lemma TEXT NOT NULL UNIQUE`, als Literal im Test). Füge zwei Wörter, eine Relation und ein `word_list_items` ein.
  - Rufe `init_db` zweimal auf.
  - Danach gelten:
    - Die IDs, die Relation und das Listen-Item sind unverändert.
    - Ein Homograph lässt sich einfügen.
    - `PRAGMA foreign_key_check` ist leer.
- [ ] Beide Tests laufen lassen. Erwartet: FAIL, weil die Einschränkung noch greift.
- [ ] **Umsetzung:**
  - Im `SCHEMA` `UNIQUE` bei `normalized_lemma` entfernen.
  - In `init_db` die Funktion `migrate_normalized_lemma_unique(connection)` aufrufen. Sie prüft `sqlite_master.sql` der Tabelle `words` auf `normalized_lemma TEXT NOT NULL UNIQUE`.
  - Trifft das zu, wird die Tabelle neu aufgebaut:
    1. `PRAGMA foreign_keys=OFF`
    2. `words_neu` mit allen aktuellen Spalten anlegen, einschließlich der per `ensure_column` ergänzten. Die Spaltenliste kommt aus `PRAGMA table_info`.
    3. `INSERT … SELECT`, danach `DROP`, `ALTER … RENAME` und den Index neu anlegen.
    4. `PRAGMA foreign_keys=ON`
  - Der Aufruf muss vor `ensure_column` liegen oder mit den ergänzten Spalten umgehen können.
- [ ] Tests grün, ganze Suite grün. Commit: „DB: gleiche normalisierte Schreibung erlauben (Migration)“.

### Task 2: Import erlaubt Homographen

**Files:** Modify `scripts/import_words.py`. Test: `tests/test_homographs.py`.

**Interfaces:** `insert_word(connection, payload)` sucht über das exakte `lemma`. Die Duplikatprüfung vor dem Import gibt einen Fehler bei gleichem Lemma oder bei gleicher Normalform mit gleicher Wortart.

- [ ] **Test** `test_import_accepts_homographs_with_other_pos`: `arm.json` mit dem Nomen `Arm` und `arm-adjektiv.json` mit dem Adjektiv `arm` in einem temporären Import-Ordner. `import_words.py --rebuild` mit `--database` in einem temporären Ordner ergibt 2 Wörter und Exit 0.
- [ ] **Test** `test_import_rejects_same_pos_homograph`: `Bank` und `bank`, beide Nomen. Exit ≠ 0, und die Meldung nennt beide Dateien.
- [ ] Tests laufen lassen. Erwartet: FAIL, mit der Meldung „gibt es schon in …“.
- [ ] **Umsetzung:**
  - Die Duplikatprüfung arbeitet mit dem Schlüssel `(normalize(lemma), wortart)` und zusätzlich mit dem exakten Lemma. Die vorhandene Meldung über die Groß- und Kleinschreibung wird darauf angepasst.
  - `insert_word` fragt `WHERE lemma = ?` ab.
  - Die Liste fehlender Beziehungsziele (Zeilen 429–434) bleibt unverändert, weil sie die Normalform nur als Vorfilter nutzt.
- [ ] Tests und Suite grün. Commit.

### Task 3: Repository und Suche liefern mehrere Treffer

**Files:** Modify `grundschul_woerterbuch/repository.py`, `grundschul_woerterbuch/services/search_service.py`, `grundschul_woerterbuch/routes.py`, `templates/home.html`. Test: `tests/test_homographs.py`, `tests/test_search_forms.py`.

**Interfaces:**
- `WordRepository.get_words_by_normalized_lemma(normalized) -> list[dict]`, sortiert nach Wortart (Nomen zuletzt) und Lemma.
- `get_word_by_normalized_lemma` bleibt für Aufrufer mit einem Treffer erhalten (erster Eintrag oder `None`).
- `SearchService.resolve_query(query) -> {"match", "suggestions", "choices"}`. `choices` ist eine Liste mit mindestens zwei Einträgen, sonst leer.

- [ ] **Test** `test_resolve_query_returns_choices_for_homographs`: Ein `FakeRepository` mit `arm` und `Arm`. Für `"arm"` und für `"Arm"` gilt: `match is None`, `len(choices) == 2`.
- [ ] **Test** `test_search_route_shows_choice_page`: Eine App mit temporärer DB. `GET /search?q=arm` antwortet mit 200, und die Seite enthält Links zu `/word/arm` und `/word/Arm`.
- [ ] **Test** `test_autocomplete_lists_both`: `/api/autocomplete?q=arm` enthält beide Lemmata.
- [ ] **Test:** Die vorhandenen Tests in `test_search_forms.py` bleiben grün, der `FakeRepository` bekommt `get_words_by_normalized_lemma`.
- [ ] Tests laufen lassen. Erwartet: FAIL.
- [ ] **Umsetzung:**
  - `resolve_query` und `autocomplete` nutzen die Listenvariante. `/search` rendert bei `choices` die Startseite mit einer Auswahlbox. Sie zeigt das Lemma mit Artikel bei Nomen, die Wortart und die ersten 80 Zeichen der Erklärung.
  - Bei Fehlschreibungen und Formen bleibt es bei einem Treffer.
- [ ] Tests und Suite grün. Commit.

### Task 4: Hinweis „Gleiche Schreibung“ auf der Wortseite

**Files:** Modify `grundschul_woerterbuch/repository.py` (`get_word_details`), `templates/word.html`, `grundschul_woerterbuch/routes.py` (`_public_word_payload`). Test: `tests/test_homographs.py`.

- [ ] **Test** `test_word_page_links_homograph`: `/word/arm` enthält einen Link zu `/word/Arm` und den Text „Gleiche Schreibung“. `/api/word/arm` liefert `homographs == [{"lemma": "Arm", "part_of_speech": "Nomen"}]`.
- [ ] Laufen lassen. Erwartet: FAIL.
- [ ] **Umsetzung:** `get_word_details` ergänzt `word["homographs"]` mit den anderen Einträgen derselben Normalform. Das Template zeigt eine kleine Box unter dem Lemma.
- [ ] Grün. Commit.

### Task 5: Audit, Dateinamen und Medien für Homographen

**Files:** Modify `scripts/audit_word_json.py`. Test: `tests/test_audit_word_json.py`.

- [ ] **Test** `test_media_name_accepts_homograph_suffix`: Ein Eintrag `arm` (Adjektiv) mit `bild_datei` gleich `arm-Adjektiv.webp` erzeugt keinen `medien_dateiname`-Befund. `arm-Nomen.webp` beim Adjektiv erzeugt einen.
- [ ] Laufen lassen. Erwartet: FAIL.
- [ ] **Umsetzung:** Der Medien-Check akzeptiert `<lemma>.ext` oder `<lemma>-<wortart>.ext`. In `CLAUDE.md` den Abschnitt „Media files“ und die Regel für Homographen ergänzen.
- [ ] Grün. Commit.

### Task 6: Offline-/PWA-Fassung

**Files:** Modify `scripts/offline/template.html`, gegebenenfalls `scripts/offline/build_offline.py`. Test: `tests/test_offline_build.py`.

- [ ] **Test** `test_build_keeps_homographs`: Ein Build mit `arm` und `Arm` enthält beide Einträge in den eingebetteten Daten. Das Template enthält die Homograph-Behandlung, geprüft über einen Marker-String wie `homographs(` in `search`/`wordPage`.
- [ ] Laufen lassen. Erwartet: FAIL.
- [ ] **Umsetzung:**
  - In `search()` wird bei mehr als einem Treffer vom Typ `exact` auf `#/suche/<q>` geleitet statt auf `wordLink`.
  - Die Wortseite zeigt den Hinweis „Gleiche Schreibung“ mit Link.
  - `wordLink` und die Hash-Auflösung unterscheiden Groß- und Kleinschreibung exakt.
- [ ] Grün. Den Build lokal mit `ohne_bilder` erzeugen und mit `run` prüfen, dass `#/wort/arm` und `#/wort/Arm` verschiedene Seiten zeigen. Commit.

### Task 7: Inhalte

**Files:** Neue JSONs in `data/import_words_bildwort/` mit Dateinamen nach Task 5. Außerdem ein Eintrag für „weg“ in `data/import_words/`. „weg“ ist ein Adverb. Das Wörterbuch unterstützt nur Nomen, Verb und Adjektiv voll. Deshalb wird „weg“ als Adjektiv-Gebrauch („weg sein“) geschrieben, nach Rückfrage beim Nutzer. Dazu kommt `data/grundwortschatz_nrw_fehlend.txt`.

- [ ] Die Gruppe-B-Wörter mit den BildWort-Bedeutungen und IDs aus `data/bildwort/BildWort_Grundschulwoerterbuch_bereinigt.csv` schreiben:
  - arm, laden, Laut, Lokal, Morgen, Orange, Oval, Paar, Perfekt, Schaden, Kosten, gold, silber, Fossil, Deutsch, Verfahren, Vergehen, Verhalten und Einer
  - Die Regeln stehen in `data/bildwort/regeln.txt`.
  - Ausgelassen werden Wörter, die nicht grundschulgeeignet sind, nach Begründung (etwa Verfahren, Vergehen).
- [ ] Danach den Audit, `tranche_pruefen.py`-artige Checks, den Import mit temporärer DB und die Suite laufen lassen. Commit.

## Self-Review

- Jede Festlegung der Spec hat einen Task: DB (1), Import (2), Suche (3), Hinweis (4), Dateinamen und Medien (5), Offline (6), Inhalte (7).
- Die Signaturen sind konsistent: `get_words_by_normalized_lemma` (3, 4), `choices` (3).
- Offener Punkt für den Nutzer in Task 7: Wie „weg“ als Adverb eingeordnet wird.
