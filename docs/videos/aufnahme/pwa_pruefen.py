"""Prüft die installierbare Fassung im Browser: Service Worker, Offline-Start, neuer Stand, Download-Datei.

    uv run --project docs/videos python docs/videos/aufnahme/pwa_pruefen.py

Bricht beim ersten Fehler mit einer klaren Meldung ab; am Ende: „alles in Ordnung“.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_bau  # noqa: E402

UMLAUT_WORT = "Bär"


def pruefen(bedingung: bool, meldung: str) -> None:
    if not bedingung:
        raise SystemExit(f"FEHLER: {meldung}")
    print(f"ok  {meldung}")


def caches(seite) -> list[str]:
    return seite.evaluate("caches.keys().then(k => k.filter(n => n.startsWith('gswb-')))")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        site = site_bau.bauen(Path(tmp) / "site")
        zustand = {"wie_pages": True}
        with site_bau.server(site, zustand) as basis, sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(locale="de-DE")
            seite = ctx.new_page()
            seite.goto(basis)
            seite.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
            scope = seite.evaluate("navigator.serviceWorker.ready.then(r => r.scope)")
            pruefen(scope == basis, f"Service Worker aktiv für {scope}")
            name = seite.evaluate("fetch('manifest.webmanifest').then(r => r.json()).then(m => m.name)")
            pruefen(name == "Grundschul-Wörterbuch", "Manifest erreichbar")
            cdp = ctx.new_cdp_session(seite)
            maengel = cdp.send("Page.getInstallabilityErrors")["installabilityErrors"]
            pruefen(not maengel, f"Chrome hält die Seite für installierbar {maengel}")
            erster = caches(seite)
            pruefen(len(erster) == 1, f"ein Cache angelegt ({erster})")

            # Wer das Manifest in einem Tab öffnet, darf damit nicht die gespeicherte Startseite ersetzen
            tab = ctx.new_page()
            tab.goto(basis + "manifest.webmanifest")
            tab.close()

            zustand["haengen"] = 25
            import time
            t = time.time()
            seite.goto(basis)
            seite.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
            pruefen(time.time() - t < 10, f"hängendes WLAN: Start aus dem Speicher nach {time.time() - t:.1f} s")
            zustand["haengen"] = 0

            ctx.set_offline(True)
            seite.reload()
            seite.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
            pruefen(True, "Offline-Start zeigt die Startseite")
            seite.goto(basis + "#/wort/" + UMLAUT_WORT)
            seite.get_by_role("heading", name=UMLAUT_WORT, exact=True).wait_for()
            pruefen(True, f"Offline: Wortseite „{UMLAUT_WORT}“")
            neu = ctx.new_page()
            neu.goto(basis)
            neu.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
            pruefen(True, "Offline: neuer Tab startet aus dem Cache")
            neu.close()

            ctx.set_offline(False)
            index = site / "index.html"
            index.write_text(index.read_text(encoding="utf-8") + "\n<!-- neuer-stand -->\n", encoding="utf-8")
            site_bau_sw = (site / "sw.js").read_text(encoding="utf-8").replace(erster[0], "gswb-neuerstand")
            (site / "sw.js").write_text(site_bau_sw, encoding="utf-8")
            for _ in range(2):
                seite.goto(basis)
                seite.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
                seite.wait_for_timeout(1500)
            html = seite.evaluate("fetch('index.html').then(r => r.text())")
            pruefen("neuer-stand" in html, "neuer Stand kommt an")
            seite.wait_for_function("caches.keys().then(k => k.includes('gswb-neuerstand'))", timeout=30000)
            pruefen(caches(seite) == ["gswb-neuerstand"], f"alter Cache gelöscht ({caches(seite)})")
            gespeichert = seite.evaluate("caches.open('gswb-neuerstand').then(c => c.match('index.html')).then(r => r.text())")
            pruefen("neuer-stand" in gespeichert, "neuer Cache enthält den neuen Stand (trotz HTTP-Cache)")

            datei = ctx.new_page()
            fehler: list[str] = []
            datei.on("pageerror", lambda e: fehler.append(str(e)))
            datei.goto(f"file://{site}/woerterbuch.html#/info")
            datei.get_by_role("heading", name="Hinweise").wait_for(timeout=60000)
            pruefen(datei.get_by_text("Wörterbuch als Datei herunterladen").count() == 0, "Datei: kein Download-Knopf")
            pruefen(datei.get_by_text("Als App installieren").count() == 0, "Datei: keine Installationsanleitung")
            pruefen(not fehler, f"Datei: keine Skriptfehler {fehler}")
            browser.close()
    print("alles in Ordnung")


if __name__ == "__main__":
    main()
