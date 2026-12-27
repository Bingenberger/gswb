"""Welches Bild ein Wort bekommt: dieselbe SVG-Zeichnung wie in der Offline-Fassung, sonst ein WebP.

Die Zuordnung Lemma -> SVG steht in data/offline/symbols.json (Dorfstil oder BildWort), die
verkleinerten Zeichnungen liegen in data/offline/svg_min und werden unter /bild/<datei> ausgeliefert.
"""
import json
import time
from pathlib import Path

MEDIA_CACHE_SECONDS = 300


class WordImages:
    def __init__(self, symbols_file, svg_dir, image_dir):
        self.svg_dir = Path(svg_dir)
        self.image_dir = Path(image_dir)
        try:
            symbols = json.loads(Path(symbols_file).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            symbols = {}
        self._symbols = {lemma: s for lemma, s in symbols.items() if s and s.get("svg")}
        self._files = None
        self._files_loaded_at = 0.0

    # Vorhandene Dateien einmal einlesen und alle paar Minuten auffrischen (viele tausend Dateien)
    def _existing(self):
        now = time.monotonic()
        if self._files is None or now - self._files_loaded_at > MEDIA_CACHE_SECONDS:
            def names(directory):
                try:
                    return {p.name for p in directory.iterdir() if p.is_file()}
                except OSError:
                    return set()
            self._files = (names(self.svg_dir), names(self.image_dir))
            self._files_loaded_at = now
        return self._files

    def svg_name(self, lemma):
        symbol = self._symbols.get(lemma)
        if symbol and symbol["svg"] in self._existing()[0]:
            return symbol["svg"]
        return None

    def url(self, lemma, image_filename=None):
        """URL des Bildes oder None, wenn das Wort keines hat."""
        svg = self.svg_name(lemma)
        if svg:
            return f"/bild/{svg}"
        if image_filename and image_filename in self._existing()[1]:
            return f"/static/images/{image_filename}"
        return None

    def is_bildwort(self, lemma):
        """True, wenn das gezeigte Bild von BildWort stammt (Lizenz CC BY 4.0, Nachweis nötig)."""
        return self.svg_name(lemma) is not None and self._symbols[lemma].get("quelle") != "dorf"

    def is_svg_file(self, name):
        return name.endswith(".svg") and "/" not in name and name in self._existing()[0]
