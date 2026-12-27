import base64
import json
from pathlib import Path

from flask import Blueprint, abort, current_app, flash, jsonify, redirect, render_template, request, send_from_directory, url_for

from .editor_auth import check_csrf
from .services.handwriting_service import enrich_handwriting_analysis
from .services.word_list_store import MAX_WORDS, split_word_input

bp = Blueprint("main", __name__)



@bp.get("/bild/<name>")
def word_symbol(name):
    """SVG-Zeichnung zu einem Wort (Dorfstil oder BildWort), wie in der Offline-Fassung."""
    images = current_app.extensions["word_images"]
    if not images.is_svg_file(name):
        abort(404)
    response = send_from_directory(images.svg_dir, name, mimetype="image/svg+xml", max_age=7 * 24 * 3600)
    response.headers["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response

@bp.after_request
def add_api_cors_headers(response):
    if request.endpoint in ("main.api_autocomplete", "main.api_word", "main.api_words", "main.api_word_filters", "main.api_word_list") and request.method in ("GET", "HEAD", "OPTIONS"):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Methods"] = "GET"
    return response


@bp.context_processor
def inject_helpers():
    return {
        "relation_labels": RELATION_LABELS,
        "translation_meta": TRANSLATION_META,
        "part_of_speech_meta": PART_OF_SPEECH_META,
        "suggestion_match_labels": SUGGESTION_MATCH_LABELS,
        "spelling_category_icons": SPELLING_CATEGORY_ICONS,
    }


@bp.route("/")
def home():
    repository = current_app.extensions["word_repository"]
    word_of_day_stub = repository.get_word_of_the_day()
    word_of_day = None
    if word_of_day_stub:
        word_of_day = repository.get_word_details(word_of_day_stub["lemma"])
        if word_of_day:
            word_of_day["syllable_parts"] = split_syllables(word_of_day.get("syllables"))
    return render_template("home.html", word_of_day=word_of_day)


@bp.route("/categories")
def categories():
    repository = current_app.extensions["word_repository"]
    all_categories = repository.get_all_spelling_categories()
    return render_template("categories.html", categories=all_categories)


GRADE_LEVELS = ("1/2", "3/4")


def _grade_arg():
    value = request.args.get("stufe", "").strip()
    return value if value in GRADE_LEVELS else None


@bp.route("/category/<category>")
def category_words(category):
    repository = current_app.extensions["word_repository"]
    grade_level = _grade_arg()
    words = repository.get_words_by_spelling_category(category, grade_level=grade_level)
    return render_template(
        "category_words.html", category=category, words=words, grade_level=grade_level, grade_levels=GRADE_LEVELS,
        exercise_categories=_exercise_categories(),
    )


def _exercise_categories():
    from .services.exercise_service import GAP_RULES
    return GAP_RULES


@bp.route("/grundwortschatz")
def basic_vocabulary():
    repository = current_app.extensions["word_repository"]
    grade_level = _grade_arg()
    entries = repository.get_basic_vocabulary_words()
    if grade_level:
        entries = [e for e in entries if e["grade_level"] == grade_level]
    return render_template(
        "basic_vocabulary.html", entries=entries, grade_level=grade_level, grade_levels=GRADE_LEVELS
    )


# --- Wortlisten fuer Lehrkraefte -------------------------------------------------------

def _resolve_words(raw_text):
    """Ordnet jede Eingabe einem Woerterbucheintrag zu (Kinder -> Kind, ist -> sein)."""
    search_service = current_app.extensions["search_service"]
    lemmas, unknown, seen = [], [], set()
    for entry in split_word_input(raw_text):
        match = search_service.resolve_exact(entry)
        if not match:
            unknown.append(entry)
            continue
        if match["lemma"] not in seen:
            seen.add(match["lemma"])
            lemmas.append(match["lemma"])
    return lemmas, unknown


def _public_url(endpoint, **values):
    base = current_app.config.get("PUBLIC_BASE_URL") or request.url_root
    if current_app.config.get("SESSION_COOKIE_SECURE") and base.startswith("http://"):
        base = "https://" + base[len("http://"):]
    return base.rstrip("/") + url_for(endpoint, **values)


def _qr_svg(url):
    try:
        import segno
    except ImportError:  # pragma: no cover - QR-Code ist optional
        return None
    return segno.make(url, error="m").svg_inline(scale=6, dark="#1f2937", border=2)


@bp.route("/liste/neu", methods=["GET", "POST"])
def word_list_new():
    title, words_text, unknown = "", "", []
    if request.method == "POST":
        check_csrf()
        title = request.form.get("title", "")
        words_text = request.form.get("words", "")
        lemmas, unknown = _resolve_words(words_text)
        if lemmas:
            store = current_app.extensions["word_list_store"]
            _, edit_token = store.create(title, lemmas)
            if unknown:
                flash("Nicht im Wörterbuch gefunden: " + ", ".join(unknown))
            return redirect(url_for("main.word_list_edit", token=edit_token))
        flash("Kein Wort der Eingabe steht im Wörterbuch.")
    return render_template("word_list_new.html", title=title, words_text=words_text, max_words=MAX_WORDS)


@bp.route("/liste/bearbeiten/<token>", methods=["GET", "POST"])
def word_list_edit(token):
    store = current_app.extensions["word_list_store"]
    word_list = store.get_by_edit_token(token)
    if not word_list:
        return render_template("404.html", lemma="Wortliste"), 404
    if request.method == "POST":
        check_csrf()
        if request.form.get("action") == "delete":
            store.delete(token)
            flash("Die Wortliste wurde gelöscht.")
            return redirect(url_for("main.word_list_new"))
        lemmas, unknown = _resolve_words(request.form.get("words", ""))
        store.update(token, request.form.get("title", ""), lemmas)
        flash("Gespeichert." + (" Nicht im Wörterbuch gefunden: " + ", ".join(unknown) if unknown else ""))
        return redirect(url_for("main.word_list_edit", token=token))
    share_url = _public_url("main.word_list_view", public_id=word_list["public_id"])
    return render_template(
        "word_list_edit.html",
        word_list=word_list,
        cards=current_app.extensions["word_repository"].get_word_cards(word_list["lemmas"]),
        share_url=share_url,
        edit_url=_public_url("main.word_list_edit", token=token),
        qr_svg=_qr_svg(share_url),
        material_types=MATERIAL_TYPES,
        max_words=MAX_WORDS,
    )


@bp.route("/liste/<public_id>")
def word_list_view(public_id):
    word_list = current_app.extensions["word_list_store"].get_by_public_id(public_id)
    if not word_list:
        return render_template("404.html", lemma="Wortliste"), 404
    cards = current_app.extensions["word_repository"].get_word_cards(word_list["lemmas"])
    for card in cards:
        card["syllable_parts"] = split_syllables(card.get("syllables")) if not card["missing"] else []
    return render_template("word_list_view.html", word_list=word_list, cards=[c for c in cards if not c["missing"]])


@bp.route("/api/liste/<public_id>")
def api_word_list(public_id):
    word_list = current_app.extensions["word_list_store"].get_by_public_id(public_id)
    if not word_list:
        return jsonify({"error": "not_found"}), 404
    cards = current_app.extensions["word_repository"].get_word_cards(word_list["lemmas"])
    return jsonify({
        "title": word_list["title"],
        "words": [
            {
                "lemma": c["lemma"],
                "syllables": split_syllables(c.get("syllables")),
                "part_of_speech": c["part_of_speech"],
                "image": c["image_url"],
                "audio": url_for("static", filename="audio/" + c["audio_filename"]) if c["audio_exists"] else None,
            }
            for c in cards if not c["missing"]
        ],
    })


# --- Material fuer Lehrkraefte ------------------------------------------------------

MATERIAL_TYPES = {
    "wortkarten": "Wortkarten",
    "silben": "Silbenbögen zeichnen",
    "luecken": "Lückenwörter mit Lösung",
    "sortieren": "Nach Strategien sortieren",
    "diktat": "Diktat (Beispielsätze)",
}


@bp.route("/liste/<public_id>/material/<kind>")
def word_list_material(public_id, kind):
    if kind not in MATERIAL_TYPES:
        return render_template("404.html", lemma=kind), 404
    word_list = current_app.extensions["word_list_store"].get_by_public_id(public_id)
    if not word_list:
        return render_template("404.html", lemma="Wortliste"), 404
    service = current_app.extensions["exercise_service"]
    items = service.build_items(service.words_for_lemmas(word_list["lemmas"]), limit=None)
    for item in items:
        gap = item["gap"]
        item["main_category"] = gap["category"] if gap else (item["categories"][0] if item["categories"] else "Mitsprechwort")
    columns = []
    for item in items:
        if item["main_category"] not in columns:
            columns.append(item["main_category"])
    return render_template(
        "material.html",
        word_list=word_list,
        items=items,
        kind=kind,
        kind_label=MATERIAL_TYPES[kind],
        columns=columns,
        icons=SPELLING_CATEGORY_ICONS,
    )


# --- Fehler melden ---------------------------------------------------------------------

REPORT_KINDS = {
    "schreibung": "Schreibung oder Silben",
    "erklaerung": "Erklärung oder Beispielsatz",
    "strategie": "Rechtschreibstrategie",
    "wortfamilie": "Wortfamilie oder Wortfeld",
    "grammatik": "Grammatische Formen",
    "uebersetzung": "Übersetzung",
    "bild": "Bild oder Ton",
    "sonstiges": "Sonstiges",
}
MAX_REPORTS_PER_SESSION = 10


@bp.route("/word/<lemma>/melden", methods=["GET", "POST"])
def word_report(lemma):
    from flask import session

    from .db import get_connection

    repository = current_app.extensions["word_repository"]
    word = repository.get_word_by_lemma(lemma)
    if not word:
        return render_template("404.html", lemma=lemma), 404
    sent = False
    if request.method == "POST":
        check_csrf()
        kind = request.form.get("kind", "")
        message = " ".join(request.form.get("message", "").split())[:500]
        # Honeypot-Feld: Menschen lassen es leer, einfache Bots fuellen es aus.
        if request.form.get("website"):
            sent = True
        elif kind in REPORT_KINDS and message and session.get("reports_sent", 0) < MAX_REPORTS_PER_SESSION:
            import datetime

            with get_connection(current_app.config["DATABASE"]) as connection:
                connection.execute(
                    "INSERT INTO word_reports (lemma, kind, message, created_at) VALUES (?, ?, ?, ?)",
                    (word["lemma"], kind, message, datetime.datetime.now().isoformat(timespec="minutes")),
                )
            session["reports_sent"] = session.get("reports_sent", 0) + 1
            sent = True
        else:
            flash("Bitte wähle aus, was nicht stimmt, und beschreibe es kurz.")
    return render_template("word_report.html", word=word, kinds=REPORT_KINDS, sent=sent)


@bp.route("/review/meldungen", methods=["GET", "POST"])
def review_reports():
    from .db import get_connection

    with get_connection(current_app.config["DATABASE"]) as connection:
        if request.method == "POST":
            report_id = request.form.get("id", type=int)
            if request.form.get("action") == "delete":
                connection.execute("DELETE FROM word_reports WHERE id = ?", (report_id,))
            else:
                connection.execute("UPDATE word_reports SET done = 1 - done WHERE id = ?", (report_id,))
            return redirect(url_for("main.review_reports", alle=request.args.get("alle")))
        query = "SELECT * FROM word_reports" + ("" if request.args.get("alle") else " WHERE done = 0")
        reports = [dict(r) for r in connection.execute(query + " ORDER BY created_at DESC").fetchall()]
    return render_template("review_reports.html", reports=reports, kinds=REPORT_KINDS, show_all=bool(request.args.get("alle")))


# --- Uebungen -------------------------------------------------------------------------

EXERCISE_MODES = {
    "luecke": "Strategie-Lücke",
    "merken": "Merken und schreiben",
    "silben": "Silben zählen",
}


@bp.route("/ueben")
def exercises():
    from .services.exercise_service import GAP_RULES

    service = current_app.extensions["exercise_service"]
    mode = request.args.get("modus", "luecke")
    mode = mode if mode in EXERCISE_MODES else "luecke"
    list_id = request.args.get("liste", "").strip()
    category = request.args.get("kategorie", "").strip()
    category = category if category in GAP_RULES else None
    grade_level = _grade_arg()
    title, items = None, []
    if list_id:
        word_list = current_app.extensions["word_list_store"].get_by_public_id(list_id)
        if not word_list:
            return render_template("404.html", lemma="Wortliste"), 404
        title = word_list["title"]
        items = service.build_items(service.words_for_lemmas(word_list["lemmas"]))
    elif category or grade_level:
        title = " · ".join(filter(None, [category, f"Klasse {grade_level}" if grade_level else None]))
        rows = service.random_words(category=category, grade_level=grade_level, limit=60)
        items = service.build_items(rows, prefer=category)
        if category and mode == "luecke":
            items = [item for item in items if item["gap"] and item["gap"]["category"] == category]
        items = items[:10]
    if mode == "luecke":
        items = [item for item in items if item["gap"]]
    return render_template(
        "exercises.html",
        title=title,
        items=items,
        mode=mode,
        modes=EXERCISE_MODES,
        source_args={k: v for k, v in {"liste": list_id, "kategorie": category, "stufe": grade_level}.items() if v},
        categories=GAP_RULES,
        grade_levels=GRADE_LEVELS,
        icons=SPELLING_CATEGORY_ICONS,
    )


@bp.route("/writing-check", methods=["GET", "POST"])
def writing_check():
    analysis = None
    image_data_url = None
    error_message = None
    handwriting_service = current_app.extensions["handwriting_service"]

    if request.method == "POST":
        upload = request.files.get("image")
        if not upload or not upload.filename:
            error_message = "Bitte wähle zuerst ein Bild aus."
        else:
            try:
                image_bytes = upload.read(MAX_WRITING_SAMPLE_BYTES + 1)
                if not image_bytes:
                    raise ValueError("Das Bild ist leer.")
                if len(image_bytes) > MAX_WRITING_SAMPLE_BYTES:
                    raise ValueError("Das Bild ist zu groß (höchstens 8 MB).")
                mime_type = image_mime_type(image_bytes)
                repository = current_app.extensions["word_repository"]
                search_service = current_app.extensions["search_service"]
                raw_analysis = handwriting_service.analyze(image_bytes, mime_type)
                analysis = enrich_handwriting_analysis(raw_analysis, repository, search_service)
                for error in analysis["errors"]:
                    lemma = error.pop("word_lemma", None)
                    error["word_url"] = url_for("main.word_page", lemma=lemma) if lemma else None
                # Schreibproben von Kindern werden nur angezeigt, nie gespeichert.
                image_data_url = f"data:{mime_type};base64,{base64.b64encode(image_bytes).decode('ascii')}"
            except Exception as exc:
                error_message = str(exc)

    return render_template(
        "writing_check.html",
        analysis=analysis,
        image_data_url=image_data_url,
        analysis_json=json.dumps(analysis or {}, ensure_ascii=False),
        error_message=error_message,
        handwriting_mode=current_app.config.get("HANDWRITING_MODE", "mock"),
        handwriting_startup_warning=getattr(handwriting_service, "startup_warning", None),
        handwriting_requested_mode=getattr(
            handwriting_service, "requested_mode", current_app.config.get("HANDWRITING_MODE", "mock")
        ),
    )


@bp.route("/review")
def review_home():
    review_service = current_app.extensions["json_review_service"]
    next_slug = review_service.next_pending_slug()
    if not next_slug:
        return render_template("review_empty.html")
    return redirect(url_for("main.review_entry", slug=next_slug))


@bp.route("/review/<slug>")
def review_entry(slug):
    review_service = current_app.extensions["json_review_service"]
    entry = review_service.get_entry(slug)
    if not entry:
        return render_template("404.html", lemma=slug), 404
    return render_template("review_entry.html", entry=entry)


@bp.post("/review/<slug>/approve")
def review_approve(slug):
    review_service = current_app.extensions["json_review_service"]
    review_service.update_flags(slug, approved=True, needs_regeneration=False)
    next_slug = request.form.get("next_slug")
    return redirect(url_for("main.review_entry", slug=next_slug or slug))


@bp.post("/review/<slug>/toggle-regeneration")
def review_toggle_regeneration(slug):
    review_service = current_app.extensions["json_review_service"]
    entry = review_service.get_entry(slug)
    if not entry:
        return render_template("404.html", lemma=slug), 404
    review_service.update_flags(slug, needs_regeneration=not entry["review"]["needs_regeneration"])
    return redirect(url_for("main.review_entry", slug=slug))


@bp.post("/review/<slug>/save")
def review_save(slug):
    review_service = current_app.extensions["json_review_service"]
    raw_json = request.form.get("raw_json", "")
    try:
        review_service.save_payload(slug, raw_json)
    except ValueError as exc:
        entry = review_service.get_entry(slug)
        return render_template("review_entry.html", entry=entry, editor_error=str(exc), editor_text=raw_json), 400
    flash("Datensatz gespeichert.", "success")
    return redirect(url_for("main.review_entry", slug=slug))


@bp.route("/search")
def search():
    query = request.args.get("q", "").strip()
    if not query:
        return redirect(url_for("main.home"))

    search_service = current_app.extensions["search_service"]
    result = search_service.resolve_query(query)
    if result["match"]:
        return redirect(url_for("main.word_page", lemma=result["match"]["lemma"]))
    if result.get("choices"):
        return render_template("home.html", search_query=query, homograph_choices=result["choices"])

    suggestions = search_service.autocomplete(query)
    return render_template("home.html", search_query=query, suggestions=suggestions, search_error=True)


@bp.route("/word/<lemma>")
def word_page(lemma):
    repository = current_app.extensions["word_repository"]
    word = repository.get_word_details(lemma)
    if not word:
        return render_template("404.html", lemma=lemma), 404

    word["syllable_parts"] = split_syllables(word.get("syllables"))
    word["relations_grouped"] = group_relations(word["relations"])
    has_essay_field = current_app.extensions["essay_fields"].has(word["lemma"])
    return render_template("word.html", word=word, has_essay_field=has_essay_field)


@bp.route("/wortfelder")
def essay_fields():
    return render_template("essay_fields.html", fields=current_app.extensions["essay_fields"].all())


@bp.route("/wortfeld/<lemma>")
def essay_field(lemma):
    field = current_app.extensions["essay_fields"].get(lemma)
    if not field:
        return render_template("404.html", lemma=lemma), 404
    return render_template("essay_field.html", field=field)


@bp.route("/api/autocomplete")
def api_autocomplete():
    query = request.args.get("q", "").strip()
    if not query:
        return jsonify({"query": query, "suggestions": []})

    search_service = current_app.extensions["search_service"]
    suggestions = search_service.autocomplete(query)
    return jsonify({"query": query, "suggestions": suggestions})


@bp.route("/api/word/<lemma>")
def api_word(lemma):
    repository = current_app.extensions["word_repository"]
    word = repository.get_word_details(lemma)
    if not word:
        return jsonify({"error": "not_found"}), 404

    return jsonify(_public_word_payload(word))


def _int_arg(name, minimum, maximum):
    value = request.args.get(name, "").strip()
    if not value:
        return None
    try:
        number = int(value)
    except ValueError:
        return None
    return max(minimum, min(maximum, number))


def _flag(name):
    return request.args.get(name, "").strip().lower() in ("1", "true", "ja", "yes")


@bp.route("/api/words")
def api_words():
    """Word lists for reading tools, e.g. /api/words?kategorie=Mitsprechwort&silben=2&mit_bild=1&klassenstufe=1/2&grundwortschatz=1"""
    syllables = _int_arg("silben", 1, 12)
    result = current_app.extensions["word_list_service"].find(
        categories=[c.strip() for value in request.args.getlist("kategorie") for c in value.split(",") if c.strip()],
        part_of_speech=request.args.get("wortart", "").strip() or None,
        syllables_min=syllables if syllables is not None else _int_arg("silben_min", 1, 12),
        syllables_max=syllables if syllables is not None else _int_arg("silben_max", 1, 12),
        letters=request.args.get("buchstaben", "").strip()[:60] or None,
        contains=request.args.get("enthaelt", "").strip()[:20] or None,
        max_length=_int_arg("max_laenge", 1, 40),
        with_image=_flag("mit_bild"),
        with_audio=_flag("mit_ton"),
        grade_level=request.args.get("klassenstufe", "").strip() or None,
        basic_vocabulary=_flag("grundwortschatz"),
        limit=_int_arg("anzahl", 1, 200) or 20,
        shuffle=_flag("zufall"),
    )
    return jsonify(result)


@bp.route("/api/word-filters")
def api_word_filters():
    """Available spelling categories and parts of speech (for filter menus)."""
    service = current_app.extensions["word_list_service"]
    return jsonify({"categories": service.categories(), "parts_of_speech": service.parts_of_speech()})


SPELLING_CATEGORY_ICONS = {
    "Bausteinwort":               "rs_icons/Symbol Baustein.svg",
    "Mitsprechwort":              "rs_icons/Symbol Mitsprechwort.svg",
    "Wort mit Kürzezeichen":      "rs_icons/Symbol Kürzezeichen.svg",
    "Ableitungswort":             "rs_icons/Symbol Ableitung.svg",
    "Verlängerungswort":          "rs_icons/Symbol Verlängern.svg",
    "Merkwort mit ie":            "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit Dehnungs-h":    "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit doppeltem Vokal": "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit V":             "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit ß":             "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit X":             "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit Qu":            "rs_icons/Symbol Merkwort.svg",
    "Merkwort mit ä":             "rs_icons/Symbol Merkwort.svg",
    "Großschreibung":             "rs_icons/Symbol Großschreibung.svg",
}

RELATION_LABELS = {
    "word_family": "Wortfamilie",
    "word_field": "Wortfeld",
    "synonym": "Sinnverwandte Wörter",
}

TRANSLATION_META = {
    "en": {"label": "Englisch", "flag": "🇬🇧"},
    "fr": {"label": "Französisch", "flag": "🇫🇷"},
    "tr": {"label": "Türkisch", "flag": "🇹🇷"},
    "ar": {"label": "Arabisch", "flag": "🇸🇦"},
}

PART_OF_SPEECH_META = {
    "Nomen": {"label": "Nomen", "class_name": "is-noun"},
    "Verb": {"label": "Verb", "class_name": "is-verb"},
    "Adjektiv": {"label": "Adjektiv", "class_name": "is-adjective"},
    "Adverb": {"label": "Adverb", "class_name": "is-adverb"},
    "Pronomen": {"label": "Pronomen", "class_name": "is-pronoun"},
    "Präposition": {"label": "Präposition", "class_name": "is-preposition"},
    "Konjunktion": {"label": "Konjunktion", "class_name": "is-conjunction"},
    "Interjektion": {"label": "Interjektion", "class_name": "is-interjection"},
    "Numerale": {"label": "Numerale", "class_name": "is-numeral"},
    "Artikel": {"label": "Artikel", "class_name": "is-article"},
    "Partikel": {"label": "Partikel", "class_name": "is-particle"},
}

SUGGESTION_MATCH_LABELS = {
    "exact": "genau",
    "prefix": "beginnt so",
    "fehlschreibung": "fast richtig",
    "form": "Grundform",
    "meintest-du": "meintest du?",
}


def split_syllables(syllables):
    if not syllables:
        return []
    return [part.strip() for part in syllables.split("-") if part.strip()]


def group_relations(relations):
    grouped = {key: [] for key in RELATION_LABELS}
    for relation in relations:
        grouped.setdefault(relation["relation_type"], []).append(relation["lemma"])
    return grouped


def _strip_internal(forms):
    if not forms:
        return None
    return {k: v for k, v in forms.items() if k != "word_id"}


def _public_word_payload(word):
    return {
        "lemma": word["lemma"],
        "part_of_speech": word["part_of_speech"],
        "syllables": word.get("syllables"),
        "syllable_parts": split_syllables(word.get("syllables")),
        "definition": word.get("definition"),
        "example_sentence": word.get("example_sentence"),
        "spelling_strategy": word.get("spelling_strategy"),
        "spelling_categories": word.get("spelling_categories", []),
        "grade_level": word.get("grade_level"),
        "basic_vocabulary_forms": word.get("basic_vocabulary_forms", []),
        "translations": word.get("translations", []),
        "relations": word.get("relations", []),
        "relations_grouped": group_relations(word.get("relations", [])),
        "noun_forms": _strip_internal(word.get("noun_forms")),
        "verb_forms": _strip_internal(word.get("verb_forms")),
        "adjective_forms": _strip_internal(word.get("adjective_forms")),
        "word_family_boxes": word.get("word_family_boxes", []),
        "word_field_boxes": word.get("word_field_boxes", []),
        "homographs": word.get("homographs", []),
    }


MAX_WRITING_SAMPLE_BYTES = 8 * 1024 * 1024
_IMAGE_SIGNATURES = ((b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "image/png"))


def image_mime_type(image_bytes):
    """Bildtyp aus dem Inhalt, nicht aus Dateiname oder Browserangabe."""
    for signature, mime_type in _IMAGE_SIGNATURES:
        if image_bytes.startswith(signature):
            return mime_type
    if image_bytes[:4] == b"RIFF" and image_bytes[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("Die Datei ist kein Bild (erlaubt sind JPEG, PNG und WebP).")
