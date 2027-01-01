FROM python:3.12.12-slim-bookworm@sha256:593bd06efe90efa80dc4eee3948be7c0fde4134606dd40d8dd8dbcade98e669c
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock
RUN groupadd --gid 10001 dictionary && useradd --uid 10001 --gid 10001 --no-create-home dictionary
COPY grundschul_woerterbuch ./grundschul_woerterbuch
COPY templates ./templates
COPY static ./static
COPY app.py ./
# Aussprache der Wörter (audio/, im Repo); kein Volume darüber, die App schreibt dort nie
COPY audio ./static/audio
# Wortdaten als Vorlage: ./install.sh gswb-rebuild bzw. scripts/import_words.py --rebuild
COPY scripts/import_words.py ./scripts/import_words.py
COPY data/import_words ./seed/import_words
# Bilder wie in der Offline-Fassung (Dorfstil und BildWort-SVGs); nicht unter /app/data,
# denn dort liegt ein Volume, das neue Zeichnungen aus dem Image verdecken würde
COPY data/offline/symbols.json ./symbole/symbols.json
COPY data/offline/svg_min ./symbole/svg_min
ENV SYMBOLS_FILE=/app/symbole/symbols.json SYMBOL_DIR=/app/symbole/svg_min
# Wortfelder für den Aufsatz: ebenfalls nicht unter /app/data (Volume)
COPY data/wortfelder_aufsatz.json ./seed/wortfelder_aufsatz.json
ENV ESSAY_FIELDS_FILE=/app/seed/wortfelder_aufsatz.json
RUN mkdir -p /app/data/import_words /app/static/images /app/static/uploads \
    && chown -R 10001:10001 /app/data /app/static/images /app/static/uploads
USER 10001:10001
EXPOSE 8000
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "2", "--worker-tmp-dir", "/tmp", "app:app"]
