# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Grundschul-Wörterbuch — a Flask-based children's dictionary prototype with text search, handwriting analysis, and SQLite as the primary data store. Content is generated via Gemini (Vertex AI) and imported as JSON.

## Commands

```bash
# Install dependencies
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the app (port 5005, set via .flaskenv)
flask --app app run --debug

# Check, clean and rebuild (in this order)
python3 scripts/audit_word_json.py           # technical + spelling-category audit (heuristic)
python3 scripts/clean_word_json.py           # remove homoglyphs, misspelling == lemma, self-relations
python3 scripts/import_words.py --rebuild    # rebuild SQLite; rejects invalid categories and duplicate lemmas

# Run tests
python3 -m pytest -q tests

# Generate word entries via Gemini (Vertex AI key.json or GEMINI_API_KEY)
python3 scripts/generate_words_with_gemini.py woerterliste.txt --skip-existing
python3 scripts/generate_words_with_gemini.py woerterliste.txt --dry-run  # JSON only, no DB import

# Review and fix word types in existing JSON files
python3 scripts/check_word_types_with_gemini.py --credentials-file key.json
python3 scripts/check_word_types_with_gemini.py --credentials-file key.json --apply
```

## Architecture

**App factory** (`grundschul_woerterbuch/__init__.py`): `create_app()` instantiates all services and stores them in `app.extensions` (not `g`). Routes access services via `current_app.extensions["service_name"]`.

**Service layer** (`grundschul_woerterbuch/services/`):
- `SearchService` — four-stage search: exact normalized match → misspelling match → prefix match → fuzzy (rapidfuzz). Normalization maps ä→ae, ö→oe, ü→ue, ß→ss, strips non-alphanumeric. The full word list for fuzzy search is lazy-loaded and cached in `_search_terms_cache`; call `invalidate_cache()` after a DB import.
- `build_handwriting_service()` — factory returning a `GeminiHandwritingService` (Vertex AI vision) or `MockHandwritingService`. Falls back to mock silently if credentials fail. `enrich_handwriting_analysis(raw, repository, search_service)` is a module-level function in the same file that resolves each detected error against the dictionary; the route layer adds `word_url` afterwards.
- `JsonReviewService` — manages the review queue of pending JSON files in `data/import_words/` before they are imported.

**Repository** (`grundschul_woerterbuch/repository.py`): `WordRepository` handles all SQLite queries. `get_word_details()` assembles the full word object including translations, relations, grammatical forms, and word-family boxes.

**Database** (`grundschul_woerterbuch/db.py`): Schema is applied via `init_db()` on every app start (idempotent). `ensure_column()` handles additive migrations without dropping data.

**Routes** (`grundschul_woerterbuch/routes.py`): A Flask `Blueprint("main", __name__)` named `bp` is registered in `create_app()`. All `url_for` calls use the `main.` prefix (e.g. `url_for('main.word_page', lemma=...)`). Key endpoints:
- `GET /` — home with search
- `GET /search?q=` — resolves query and redirects to word page or returns suggestions
- `GET /word/<lemma>` — word detail page
- `GET /api/autocomplete?q=` — JSON suggestions (CORS enabled)
- `GET /api/word/<lemma>` — full word data as JSON, public API with CORS (`Access-Control-Allow-Origin: *`); internal DB fields (`id`, `normalized_lemma`, etc.) are excluded via `_public_word_payload()`
- `GET|POST /writing-check` — handwriting image upload and analysis
- `GET /review`, `GET /review/<slug>` — JSON entry review queue

## Data flow for new words

1. Gemini generates a JSON file per word into `data/import_words/` (German field names: `wortart`, `begriffserklaerung`, etc.)
2. Optional review via `/review` route (`JsonReviewService`)
3. `scripts/import_words.py --rebuild` imports all approved JSON into SQLite
4. Missing relation targets are collected in `data/missing_relation_words.txt` and `data/missing_relation_words_next.txt` (prioritized for the next Gemini run)

## Configuration

All runtime config is via environment variables (see `grundschul_woerterbuch/__init__.py` for defaults):

| Variable | Default | Effect |
|---|---|---|
| `HANDWRITING_MODE` | `gemini` | `gemini` or `mock` |
| `GEMINI_CREDENTIALS_FILE` | `./key.json` | Vertex AI service account file |

Vertex AI credentials are auto-detected from `./key.json`, `./key3.json`, `./scripts/key.json`, or `./scripts/key3.json`.

## Media files

Word pages expect `static/images/<WORT>.webp` and `static/audio/<WORT>.mp3`. Same spelling, different words (arm/Arm): allowed only when the lemma differs in case AND the part of speech differs; the later entry uses `<slug>-<wortart>.json` and media `<lemma>-<Wortart>.webp/.mp3`, search shows a choice page, word pages link the other entry. Missing files are handled gracefully with placeholders. Uploaded handwriting images land in `static/uploads/`.

## Word types and normalization

Spelling categories follow FRESCH with school-specific rules (see `docs/pruefung/PRUEFBERICHT.md`, section "Prüfgrundlage"): "Wort mit Kürzezeichen" only inside a morpheme (not Fahr|rad), "Verlängerungswort" only for final b/d/g, "Merkwort mit ä" for non-derivable ä, every v is "Merkwort mit V", and the prefixes ver-/vor- (also inside compounds) are always "Merkwort mit V" plus "Bausteinwort", "Merkwort mit X" includes chs, silbentrennendes h counts as Mitsprechwort. The full rule set is in the Gemini/Claude generator prompts; `import_words.py` enforces the letter-based rules.

Relations (see `docs/pruefung/PRUEFBERICHT.md`, section "Wortfamilien und Wortfelder"): `word_field` = same part of speech and similar meaning (no thematic lists or hypernyms); `word_family` = same stem, and a family target is never repeated as word_field/synonym. `wortfamilie_basen` = lowercase stem: verb stem for verb families (`fahr`), the base word for denominal verbs (`farbe`, `ecke`), no separable particles (vorlesen → `les`), and homographs are split (`reis`/`reise`).

Only `Nomen`, `Verb`, and `Adjektiv` are fully supported. Relation types are constrained to `word_family`, `word_field`, and `synonym` at the database level. Umlaut normalization is used for search indexing but German text (with Umlaute and ß) is preserved in all visible output.


Optional word fields: `klassenstufe` ("1/2" or "3/4", an estimate by this project, not an official NRW assignment) and `grundwortschatz_nrw` (list of spellings from the official NRW Grundwortschatz this entry covers, e.g. `sein` → ["bin", "bist", "ist", "sein", "sind"]). Stored in `words.grade_level` / `words.basic_vocabulary`. NRW words not yet in the dictionary are listed in `data/grundwortschatz_nrw_fehlend.txt`.

Teacher word lists: tables `word_lists`/`word_list_items` (not touched by `clear_tables`), service `services/word_list_store.py`, routes `/liste/neu`, `/liste/bearbeiten/<token>` (only a SHA-256 hash of the token is stored), `/liste/<public_id>`, `/api/liste/<public_id>`. Forms use the shared CSRF helpers from `editor_auth.py`. QR codes via `segno`.

Exercises: `services/exercise_service.py` builds gap tasks per spelling category (`build_gap`, order `GAP_RULES`, skips double consonants at morpheme boundaries via known words/stems), route `/ueben?liste=…|kategorie=…&stufe=…&modus=luecke|merken|silben`, front end `static/js/ueben.js` (textContent only, nothing stored).

Printable material: route `/liste/<public_id>/material/<kind>` (`MATERIAL_TYPES`: wortkarten, silben, luecken, sortieren, diktat), template `templates/material.html` (standalone page, own `static/css/material.css` with `@page A4`), items from `ExerciseService.build_items(..., limit=None)`.

Error reports: table `word_reports` (lemma, kind, message, created_at, done); public form `/word/<lemma>/melden` (CSRF via `check_csrf`, honeypot field `website`, `MAX_REPORTS_PER_SESSION`), review list `/review/meldungen` behind the editor login (`?alle=1` shows closed ones).

## Neuigkeiten für Lehrkräfte

Wenn eine Änderung für Lehrkräfte oder Kinder sichtbar und nützlich ist, ergänze am Ende
der Arbeit oben in `NEUIGKEITEN.md` einen Eintrag (Format: `## JJJJ-MM-TT – Titel`,
dann 1–3 Sätze in Du-Form, danach optional `- Für:`, `- Link:`, `- Bild:`, `- Bildtext:`).
Kein Eintrag für Umbauten am Code, Tests, Abhängigkeiten, Tippfehler und Dokumentation.
Beschreibe nur, was wirklich veröffentlicht ist. Im Zweifel: frag nach.
