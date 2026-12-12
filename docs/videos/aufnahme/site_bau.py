"""Baut die Pages-Fassung des Wörterbuchs lokal und liefert sie über http aus.

Über http (nicht file://) greifen Manifest, Service Worker und der Download-Knopf – so wie auf
GitHub Pages. Der Modulname ist nicht „site“, weil Python ein gleichnamiges Modul mitbringt.
"""

from __future__ import annotations

import contextlib
import functools
import http.server
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]
SITE = Path(__file__).resolve().parent.parent / "ausgabe" / "_site"


def bauen(ziel: Path = SITE) -> Path:
    """Site mit build_offline.py --site bauen (wie der Pages-Workflow) und den Ordner zurückgeben."""
    subprocess.run([sys.executable, str(REPO / "scripts/offline/build_offline.py"), "--svg-dir",
                    str(REPO / "data/offline/svg_min"), "--ohne-svgo", "--site", str(ziel)],
                   check=True, stdout=subprocess.DEVNULL)
    return ziel


class _Stumm(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".webmanifest": "application/manifest+json", ".js": "text/javascript"}
    zustand: dict = {}

    def log_message(self, *args) -> None:
        pass

    def end_headers(self) -> None:
        # Wie GitHub Pages: alles 10 Minuten im HTTP-Cache des Browsers (außer sw.js, das der Browser selbst prüft)
        if self.zustand.get("wie_pages"):
            self.send_header("Cache-Control", "max-age=600")
        super().end_headers()

    def do_GET(self) -> None:
        # „Hängendes WLAN“: Seitenaufrufe antworten erst nach langer Zeit
        if self.zustand.get("haengen") and self.path.split("?")[0] in ("/", "/index.html"):
            time.sleep(self.zustand["haengen"])
        super().do_GET()


@contextlib.contextmanager
def server(pfad: Path, zustand: dict | None = None) -> Iterator[str]:
    """http-Server auf einem freien Port; liefert die Basis-URL mit Schrägstrich am Ende.
    zustand (veränderbar, während der Server läuft): {"wie_pages": True} sendet Cache-Control wie
    GitHub Pages, {"haengen": 20} lässt Seitenaufrufe 20 s hängen."""
    handler = type("_Handler", (_Stumm,), {"zustand": zustand if zustand is not None else {}})
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(handler, directory=str(pfad)))
    faden = threading.Thread(target=httpd.serve_forever, daemon=True)
    faden.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}/"
    finally:
        httpd.shutdown()
        httpd.server_close()
