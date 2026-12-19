"""Aufnahme für das Reel „Neu im Wörterbuch“ (ohne Sprecher): mehr Wörter mit Bild, Wortfelder für den
Aufsatz, „Wörter wie …“ auf der Wortseite, gleiche Schreibung (arm/Arm).

    uv run --project docs/videos python docs/videos/aufnahme/video_neu.py

Ergebnis: ausgabe/neu-im-woerterbuch/ (aufnahme.mp4, szenen.json) für reels/plaene/4-neu-im-woerterbuch.json.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from werkzeug import Aufnahme  # noqa: E402

NAME = "neu-im-woerterbuch"
SUCHE = "#search-input"
KOPF = "#header-search-input"
BILDWOERTER = ["Schnabeltier", "Leuchtturm", "Seepferdchen"]   # neu mit Bild (BildWort)


def startseite(a: Aufnahme) -> None:
    a.klick("a.brand", nachher=0.8)


def wort_oeffnen(a: Aufnahme, wort: str) -> None:
    a.tippen(KOPF, wort, tempo=110)
    a.seite.keyboard.press("Enter")
    a.seite.get_by_role("heading", name=wort, exact=True).wait_for()
    a.pause(0.3)


def main() -> None:
    with Aufnahme(NAME, geraet="hochkant") as a:
        s = a.seite
        a.start()
        s.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)

        # Mehr Wörter, fast alle mit Bild
        a.szene("n-bilder")
        a.tippen(SUCHE, BILDWOERTER[0], tempo=110)
        s.keyboard.press("Enter")
        s.get_by_role("heading", name=BILDWOERTER[0], exact=True).wait_for()
        a.zoom_auf(".word-hero-card", rand=20)
        a.pause(1.6)
        for wort in BILDWOERTER[1:]:
            wort_oeffnen(a, wort)
            a.pause(1.4)
        a.zoom_aus()
        a.pause(0.4)

        # Wortfelder für den Aufsatz
        a.szene("n-wortfelder")
        startseite(a)
        a.klick("a:has-text('Wortfelder für den Aufsatz')", nachher=0.8)
        s.get_by_role("heading", name="Wortfelder für den Aufsatz").wait_for()
        a.zoom_auf(".essay-field-list", rand=30)
        a.pause(1.8)
        a.zoom_aus()
        a.klick("a.essay-field-link:has-text('sagen')", nachher=0.8)
        s.get_by_role("heading", name="Statt „sagen“").wait_for()
        a.pause(1.2)
        a.scrollen_zu(".word-field-grid", oben=140, dauer=1.4)
        a.pause(2.2)
        a.scrollen_zu(".word-field-box >> nth=4", oben=140, dauer=1.4)
        a.pause(2.0)

        # Wortseite: Wörter wie „gehen“
        a.szene("n-woerter-wie")
        wort_oeffnen(a, "gehen")
        a.scrollen_zu(a.karte("Wortfelder"), oben=120)
        a.zoom_auf(a.karte("Wortfelder"), rand=20)
        a.pause(2.8)
        a.zoom_aus()
        a.pause(0.4)

        # Gleiche Schreibung: arm oder Arm?
        a.szene("n-arm")
        startseite(a)
        a.tippen(SUCHE, "arm", tempo=160)
        a.pause(0.8)
        s.keyboard.press("Enter")
        s.locator(".search-feedback", has_text="gibt es zweimal").wait_for()
        a.zoom_auf(".search-panel", rand=30)
        a.pause(2.4)
        a.klick("a:has-text('der Arm')", nachher=1.0)
        s.get_by_role("heading", name="Arm", exact=True).wait_for()
        a.zoom_auf(".word-hero-card", rand=20)
        a.pause(2.2)
        a.zoom_aus()
        a.pause(0.5)


if __name__ == "__main__":
    main()
