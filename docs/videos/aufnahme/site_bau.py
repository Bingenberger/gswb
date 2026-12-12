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

    def log_message(self, *args) -> None:
        pass


@contextlib.contextmanager
def server(pfad: Path) -> Iterator[str]:
    """http-Server auf einem freien Port; liefert die Basis-URL mit Schrägstrich am Ende."""
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Stumm, directory=str(pfad)))
    faden = threading.Thread(target=httpd.serve_forever, daemon=True)
    faden.start()
    try:
        yield f"http://127.0.0.1:{httpd.server_address[1]}/"
    finally:
        httpd.shutdown()
        httpd.server_close()
