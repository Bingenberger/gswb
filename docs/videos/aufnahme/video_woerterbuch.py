"""Erklärvideo: Das Grundschul-Wörterbuch – alle Funktionen der Pages-Fassung und Installation als App.

    uv run --project docs/videos python docs/videos/aufnahme/video_woerterbuch.py

Szenen-IDs mit Kapitelpräfix (k1-…); die Texte stehen in sprecher/grundschul-woerterbuch.json.
Die Installationsschritte auf PC, iPad und Android zeigt Remotion als Grafik (keine Aufnahme).
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from werkzeug import Aufnahme  # noqa: E402

NAME = "grundschul-woerterbuch"
SUCHE = "#search-input"
VORSCHLAEGE = ".search-panel .suggestions"
# Beispielwörter (im Bestand geprüft)
FEHLSCHREIBUNG = "Fahrad"   # → meintest du? Fahrrad
WORT = "Fahrrad"            # Bild, Silben, Klasse 1/2, Grundwortschatz, Übersetzungen, drei Strategien, Wortfamilie
GEBEUGT = "lief"            # → Grundform laufen
VERB = "laufen"             # Wortfeld (gehen, rennen) und Konjugation


def startseite(a: Aufnahme) -> None:
    a.klick("a.brand", nachher=0.8)


def suchfeld_leeren(a: Aufnahme) -> None:
    a.seite.fill(SUCHE, "")
    a.pause(0.3)


def main() -> None:
    with Aufnahme(NAME) as a:
        s = a.seite
        a.start()

        # ---------------------------------------------------------------- 1 Einstieg
        a.szene("k1-start")
        a.pause(1.0)
        a.zoom_auf(".search-panel", rand=30)
        a.pause(2.5)
        a.bewegen(*a.mitte("a:has-text('Rechtschreibstrategien')"))
        a.pause(0.8)
        a.bewegen(*a.mitte("a:has-text('Grundwortschatz NRW')"))
        a.pause(0.8)
        a.bewegen(*a.mitte("a:has-text('Wörter von A bis Z')"))
        a.pause(0.8)
        a.zoom_aus()
        a.pause(1.0)

        a.szene("k1-wort-des-tages")
        a.zoom_auf(".wotd-card", rand=20)
        a.bewegen(*a.mitte(".wotd-card .wotd-link"))
        a.pause(3.0)
        a.zoom_aus()
        a.pause(0.8)

        # ---------------------------------------------------------------- 2 Suchen
        a.szene("k2-start")
        a.zoom_auf(".search-panel", rand=30, unten=160)
        a.tippen(SUCHE, "Hun", tempo=180)
        a.pause(1.5)
        a.schreiben("d", tempo=180)
        a.pause(1.5)
        a.zoom_aus()
        a.pause(0.5)

        a.szene("k2-meintest")
        suchfeld_leeren(a)
        a.zoom_auf(".search-panel", rand=30, unten=120)
        a.schreiben(FEHLSCHREIBUNG, tempo=160)
        s.locator(VORSCHLAEGE, has_text="meintest du?").wait_for()
        a.pause(2.5)
        a.zoom_aus()
        a.pause(0.5)

        a.szene("k2-grundform")
        suchfeld_leeren(a)
        a.zoom_auf(".search-panel", rand=30, unten=160)
        a.schreiben(GEBEUGT, tempo=180)
        s.locator(VORSCHLAEGE, has_text="Grundform").wait_for()
        a.pause(2.0)
        a.klick(s.locator(f"{VORSCHLAEGE} li", has_text=VERB).first, nachher=1.2)
        a.zoom_aus()
        a.pause(0.5)

        a.szene("k2-kopfzeile")
        a.zoom_auf("#header-search", rand=40, unten=120)
        a.tippen("#header-search-input", WORT, tempo=150)
        s.locator(".header-suggestions li", has_text=WORT).first.wait_for()
        a.pause(1.0)
        a.zoom_aus()
        a.pause(0.5)
        a.klick(s.locator(".header-suggestions li", has_text=WORT).first, nachher=1.2)

        # ---------------------------------------------------------------- 3 Wortseite
        s.get_by_role("heading", name=WORT, exact=True).wait_for()
        a.szene("k3-start")
        a.zoom_auf(".word-hero-copy", rand=24)
        a.bewegen(*a.mitte(".syllable-row"))
        a.pause(2.5)
        a.bewegen(*a.mitte(".word-meta-row"))
        a.pause(3.0)
        a.zoom_aus()
        a.pause(0.5)

        a.szene("k3-hoeren")
        a.zoom_auf(".word-hero-media", rand=24)
        a.klick(".speak-buttons button:has-text('Wort')", nachher=1.5)
        a.klick(".speak-buttons button:has-text('Silben')", nachher=2.0)
        a.zoom_aus()
        a.pause(0.5)

        a.szene("k3-verstehen")
        a.scrollen_zu(a.karte("Das Wort verstehen"))
        a.zoom_auf(".detail-copy", rand=20)
        a.klick(".example-box .speak-inline", nachher=3.0)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k3-uebersetzungen")
        a.zoom_auf(".translations-panel", rand=20)
        a.klick(s.locator(".translation-chip").nth(1).locator(".speak-inline"), nachher=1.2)
        a.bewegen(*a.mitte(s.locator(".translation-chip").nth(3)))
        a.pause(2.0)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k3-rechtschreibung")
        a.scrollen_zu(a.karte("Rechtschreibung"))
        a.pause(1.5)
        a.zoom_auf(".strategy-box", rand=20)
        a.pause(5.0)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k3-fehler")
        a.scrollen_zu(a.karte("Häufige Fehler"), oben=200)
        a.zoom_auf(a.karte("Häufige Fehler"), rand=16)
        a.pause(3.0)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k3-wortfamilie")
        a.scrollen_zu(a.karte("Wortfamilie und sinnverwandte Wörter"))
        a.pause(1.5)
        a.bewegen(*a.mitte(a.karte("Wortfamilie und sinnverwandte Wörter").get_by_role("link", name="fahren", exact=True)))
        a.pause(1.5)
        a.bewegen(*a.mitte(a.karte("Wortfamilie und sinnverwandte Wörter").get_by_role("link", name="Fahrer", exact=True)))
        a.pause(1.5)

        a.szene("k3-wortfeld")
        s.evaluate(f"location.hash = '#/wort/{VERB}'")
        s.get_by_role("heading", name=VERB, exact=True).wait_for()
        a.pause(0.8)
        a.scrollen_zu(a.karte("Wortfelder"), oben=160)
        a.zoom_auf(a.karte("Wortfelder"), rand=16)
        a.pause(3.0)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k3-formen")
        a.scrollen_zu(a.karte("Formen des Wortes"))
        a.pause(2.0)
        a.scrollen_zu(a.karte("Formen des Wortes").locator("h3").nth(1), oben=120, dauer=1.6)
        a.pause(2.5)

        # ---------------------------------------------------------------- 4 Rechtschreibstrategien
        a.szene("k4-start")
        s.evaluate("scrollTo(0, 0)")
        startseite(a)
        a.klick("a:has-text('Rechtschreibstrategien')", nachher=1.0)
        a.zoom_auf(".categories-index-list", rand=24)
        a.pause(3.5)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k4-strategie")
        a.klick(".categories-index-link:has-text('Verlängern')", nachher=1.0)
        a.zoom_auf(".strategy-intro", rand=20)
        a.pause(2.5)
        a.zoom_aus()
        a.klick(".level-filter a:has-text('Klasse 1/2')", nachher=1.5)
        a.scrollen_zu(".category-words-list", oben=200, dauer=1.2)
        a.pause(2.0)

        # ---------------------------------------------------------------- 5 Grundwortschatz und ABC
        a.szene("k5-gws")
        startseite(a)
        a.klick("a:has-text('Grundwortschatz NRW')", nachher=1.0)
        a.pause(1.5)
        a.klick(".level-filter a:has-text('Klasse 3/4')", nachher=1.5)
        a.scrollen_zu(".category-words-list", oben=250, dauer=1.2)
        a.pause(2.0)

        a.szene("k5-abc")
        startseite(a)
        a.klick("a:has-text('Wörter von A bis Z')", nachher=1.0)
        a.zoom_auf(".letter-nav", rand=20)
        a.klick(".letter-nav a:text-is('M')", nachher=1.5)
        a.zoom_aus()
        a.scrollen_zu(".category-words-list", oben=250, dauer=1.2)
        a.pause(1.5)

        # ---------------------------------------------------------------- 6 Im Unterricht
        a.szene("k6-sprachausgabe")
        startseite(a)
        a.klick("a:has-text('Hinweise zur Sprachausgabe')", nachher=1.0)
        a.scrollen_zu("h3:text-is('Sprachausgabe')", oben=120)
        a.zoom_auf(s.locator("h3:text-is('Sprachausgabe') ~ p").first.locator("xpath=following-sibling::p[1]"), rand=20,
                   unten=70)
        a.pause(2.5)
        a.klick(".speak-buttons button:has-text('Test')", nachher=2.0)
        a.zoom_aus()
        a.pause(0.4)

        a.szene("k6-datei")
        a.scrollen_zu("h3:text-is('Als Datei')", oben=200)
        a.zoom_auf("h3:text-is('Als Datei'), h3:text-is('Als Datei') + p, a.download-button", rand=20)
        a.pause(2.5)
        a.herunterladen(lambda: a.klick("a.download-button", nachher=1.5))
        a.pause(2.0)
        a.zoom_aus()
        a.pause(0.4)

        # ---------------------------------------------------------------- 7 Als App installieren
        a.szene("k7-hinweise")
        a.scrollen_zu("h3:text-is('Als App installieren')", oben=160)
        a.zoom_auf("h3:text-is('Als App installieren'), ul.install-steps, ul.install-steps + p", rand=20)
        a.bewegen(*a.mitte("ul.install-steps li:nth-child(1)"))
        a.pause(1.5)
        a.bewegen(*a.mitte("ul.install-steps li:nth-child(2)"))
        a.pause(1.5)
        a.bewegen(*a.mitte("ul.install-steps li:nth-child(3)"))
        a.pause(2.0)
        a.zoom_aus()
        a.pause(0.6)


if __name__ == "__main__":
    main()
