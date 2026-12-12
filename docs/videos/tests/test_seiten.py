"""Listen-Seiten der Pages-Fassung im Browser: Wörter erscheinen als Links, keine Skriptfehler."""

import pytest
from playwright.sync_api import sync_playwright

import site_bau


@pytest.fixture(scope="module")
def seite():
    site = site_bau.bauen()
    with site_bau.server(site) as basis, sync_playwright() as pw:
        browser = pw.chromium.launch()
        pg = browser.new_page()
        pg.fehler = []
        pg.on("pageerror", lambda e: pg.fehler.append(str(e)))
        pg.goto(basis)
        pg.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
        yield pg
        browser.close()


@pytest.mark.parametrize("route, ueberschrift", [
    ("#/gws", "Grundwortschatz NRW"),
    ("#/gws?stufe=1%2F2", "Grundwortschatz NRW"),
    ("#/abc/B", "Wörter von A bis Z"),
    ("#/strategie/Verl%C3%A4ngern", "Verlängern"),
    ("#/strategie/Verl%C3%A4ngern?stufe=3%2F4", "Verlängern"),
])
def test_listenseite_zeigt_woerter(seite, route, ueberschrift):
    seite.fehler.clear()
    seite.evaluate(f"location.hash = {route!r}")
    seite.get_by_role("heading", name=ueberschrift, exact=True).wait_for(timeout=5000)
    assert seite.fehler == []
    assert "[object Object]" not in seite.inner_text("main")
    assert seite.locator("a.category-words-link").count() > 10
