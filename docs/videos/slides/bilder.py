"""Bildschirmfotos für die Instagram-Slides (scharf, doppelte Pixeldichte) nach remotion/public/slides/.

    uv run --project docs/videos python docs/videos/slides/bilder.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

VIDEOS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VIDEOS / "aufnahme"))
import site_bau  # noqa: E402

ZIEL = VIDEOS / "remotion" / "public" / "slides"


def main() -> None:
    ZIEL.mkdir(parents=True, exist_ok=True)
    site = site_bau.bauen()
    with site_bau.server(site) as basis, sync_playwright() as pw:
        browser = pw.chromium.launch()
        s = browser.new_page(viewport={"width": 1100, "height": 900}, device_scale_factor=2, locale="de-DE")

        s.goto(basis)
        s.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
        s.fill("#search-input", "Fahrad")
        s.locator(".search-panel .suggestions li", has_text="meintest du?").wait_for()
        s.locator(".search-panel").screenshot(path=ZIEL / "suche.png")

        s.goto(basis + "#/wort/Fahrrad")
        s.get_by_role("heading", name="Fahrrad", exact=True).wait_for()
        s.wait_for_timeout(500)
        s.locator(".word-hero-card").screenshot(path=ZIEL / "wort.png")
        s.locator(".translations-panel").screenshot(path=ZIEL / "uebersetzungen.png")
        # Schmales Fenster: der Strategie-Kasten bricht um und wird gut lesbar
        schmal = browser.new_page(viewport={"width": 560, "height": 900}, device_scale_factor=2, locale="de-DE")
        schmal.goto(basis + "#/wort/Fahrrad")
        schmal.get_by_role("heading", name="Fahrrad", exact=True).wait_for()
        schmal.wait_for_timeout(500)
        schmal.locator(".strategy-box").screenshot(path=ZIEL / "strategien.png")

        s.goto(basis + "#/gws?stufe=1%2F2")
        s.get_by_role("heading", name="Grundwortschatz NRW", exact=True).wait_for()
        s.wait_for_timeout(800)
        karte = s.locator("section.card").first
        box = karte.bounding_box()
        s.screenshot(path=ZIEL / "gws.png", clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": 620})

        # Satz „neu“: neue Wörter mit Bild, Wortfelder für den Aufsatz, Wörter wie …, gleiche Schreibung
        hoch = browser.new_page(viewport={"width": 648, "height": 900}, device_scale_factor=2, locale="de-DE")
        for wort, datei in (("Schnabeltier", "neu-schnabeltier.png"), ("Leuchtturm", "neu-leuchtturm.png")):
            hoch.goto(basis + "#/wort/" + wort)
            hoch.get_by_role("heading", name=wort, exact=True).wait_for()
            hoch.wait_for_timeout(500)
            hoch.locator(".word-hero-card").screenshot(path=ZIEL / datei)
        s.goto(basis + "#/wortfeld/sagen")
        s.get_by_role("heading", name="Statt „sagen“").wait_for()
        s.wait_for_timeout(500)
        karte = s.locator("section.card").first
        box = karte.bounding_box()
        s.screenshot(path=ZIEL / "neu-wortfeld.png", clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": 640})
        hoch.goto(basis + "#/wort/gehen")
        hoch.get_by_role("heading", name="gehen", exact=True).wait_for()
        hoch.wait_for_timeout(500)
        felder = hoch.locator("section.card").filter(
            has=hoch.get_by_role("heading", name="Wortfelder", exact=True)).first
        felder.evaluate("el => window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - 16)")
        hoch.wait_for_timeout(300)
        box = felder.bounding_box()
        hoch.screenshot(path=ZIEL / "neu-woerter-wie.png",
                        clip={"x": box["x"], "y": box["y"], "width": box["width"], "height": min(box["height"], 600)})
        s.goto(basis + "#/suche/arm")
        s.locator(".search-feedback", has_text="gibt es zweimal").wait_for()
        s.wait_for_timeout(400)
        s.locator(".search-panel").screenshot(path=ZIEL / "neu-arm.png")
        browser.close()
    print("Bilder in", ZIEL)


if __name__ == "__main__":
    main()
