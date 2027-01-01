import mimetypes
import os
from pathlib import Path

# The slim Python image has no /etc/mime.types; without this, .webp pictures are served as
# application/octet-stream and clients that check the type (e.g. the Grundschultafel) reject them.
mimetypes.add_type("image/webp", ".webp")
mimetypes.add_type("audio/mpeg", ".mp3")


def secret(name):
    filename = os.environ.get(name + "_FILE")
    return Path(filename).read_text().strip() if filename else os.environ.get(name)


def create_app(test_config=None):
    from flask import Flask

    from .db import init_db
    from .repository import WordRepository
    from .services.word_images import WordImages
    from .routes import bp
    from .services.handwriting_service import build_handwriting_service
    from .services.json_review_service import JsonReviewService
    from .services.search_service import SearchService
    from .services.word_list_service import WordListService
    from .services.word_list_store import WordListStore

    package_dir = Path(__file__).resolve().parent
    base_dir = package_dir.parent
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=str(base_dir / "templates"),
        static_folder=str(base_dir / "static"),
        static_url_path="/static",
    )

    app.config.from_mapping(
        SECRET_KEY=secret("SECRET_KEY"),
        EDITOR_USERNAME=os.environ.get("EDITOR_USERNAME", ""),
        EDITOR_PASSWORD_HASH=secret("EDITOR_PASSWORD_HASH") or "",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "1") != "0",
        DATABASE=os.environ.get("DATABASE", str(base_dir / "data" / "grundschul_woerterbuch.sqlite3")),
        IMPORT_DIR=os.environ.get("IMPORT_DIR", str(base_dir / "data" / "import_words")),
        ESSAY_FIELDS_FILE=os.environ.get("ESSAY_FIELDS_FILE", str(base_dir / "data" / "wortfelder_aufsatz.json")),
        AUTO_INIT_DB=False,
        MEDIA_IMAGE_DIR=str(base_dir / "static" / "images"),
        MEDIA_AUDIO_DIR=str(base_dir / "static" / "audio"),
        # Bilder wie in der Offline-Fassung: Zuordnung Lemma -> SVG und die verkleinerten Zeichnungen
        SYMBOLS_FILE=os.environ.get("SYMBOLS_FILE", str(base_dir / "data" / "offline" / "symbols.json")),
        SYMBOL_DIR=os.environ.get("SYMBOL_DIR", str(base_dir / "data" / "offline" / "svg_min")),
        HANDWRITING_UPLOAD_DIR=str(base_dir / "static" / "uploads"),
        HANDWRITING_MODE=os.environ.get("HANDWRITING_MODE", "gemini"),
        HANDWRITING_GEMINI_MODEL=os.environ.get("HANDWRITING_GEMINI_MODEL", "gemini-2.5-flash"),
        GEMINI_CREDENTIALS_FILE=os.environ.get("GEMINI_CREDENTIALS_FILE", str(base_dir / "key.json")),
        GEMINI_LOCATION=os.environ.get("GEMINI_LOCATION", "global"),
        # Feste Adresse fuer Teilen-Links und QR-Codes, z. B. https://woerterbuch.schule.de
        PUBLIC_BASE_URL=os.environ.get("PUBLIC_BASE_URL", ""),
    )

    if test_config:
        app.config.update(test_config)

    if not app.config.get("SECRET_KEY") or len(app.config["SECRET_KEY"]) < 32:
        raise RuntimeError("SECRET_KEY must be configured with at least 32 random characters")

    from .editor_auth import install_editor_auth
    install_editor_auth(app)

    Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
    Path(app.config["IMPORT_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["MEDIA_IMAGE_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["MEDIA_AUDIO_DIR"]).mkdir(parents=True, exist_ok=True)
    Path(app.config["HANDWRITING_UPLOAD_DIR"]).mkdir(parents=True, exist_ok=True)

    if app.config["AUTO_INIT_DB"]:
        init_db(app.config["DATABASE"])

    word_images = WordImages(app.config["SYMBOLS_FILE"], app.config["SYMBOL_DIR"], app.config["MEDIA_IMAGE_DIR"])
    repository = WordRepository(app.config["DATABASE"], images=word_images)
    search_service = SearchService(repository)
    handwriting_service = build_handwriting_service(app.config)
    json_review_service = JsonReviewService(app.config["IMPORT_DIR"])

    app.extensions["word_repository"] = repository
    app.extensions["word_images"] = word_images
    app.extensions["search_service"] = search_service
    app.extensions["word_list_service"] = WordListService(
        app.config["DATABASE"], app.config["MEDIA_IMAGE_DIR"], app.config["MEDIA_AUDIO_DIR"], images=word_images
    )
    app.extensions["word_list_store"] = WordListStore(app.config["DATABASE"])
    from .routes import SPELLING_CATEGORY_ICONS
    from .services.exercise_service import ExerciseService
    app.extensions["exercise_service"] = ExerciseService(
        app.config["DATABASE"], app.config["MEDIA_IMAGE_DIR"], app.config["MEDIA_AUDIO_DIR"], icons=SPELLING_CATEGORY_ICONS,
        images=word_images
    )
    from .services.essay_fields import EssayFieldService
    app.extensions["essay_fields"] = EssayFieldService(app.config["ESSAY_FIELDS_FILE"], repository)
    app.extensions["handwriting_service"] = handwriting_service
    app.extensions["json_review_service"] = json_review_service

    app.register_blueprint(bp)
    from .health import install_health
    install_health(app)
    return app
