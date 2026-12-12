"""Aufnahme-Werkzeug: Site bauen, ausliefern und eine kurze Aufnahme machen (braucht Chromium)."""

import json
import subprocess
import urllib.request

import pytest

import site_bau
import werkzeug


def ffprobe(datei, feld):
    return subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", f"stream={feld}",
                           "-of", "csv=p=0", str(datei)], capture_output=True, text=True, check=True).stdout.strip()


@pytest.fixture(scope="session")
def site():
    return site_bau.bauen()


def test_site_enthaelt_app_dateien(site):
    for name in ["index.html", "woerterbuch.html", "manifest.webmanifest", "sw.js", "icons/icon-512.png"]:
        assert (site / name).exists(), name


def test_server_liefert_manifest(site):
    with site_bau.server(site) as basis:
        assert basis.startswith("http://127.0.0.1:")
        with urllib.request.urlopen(basis + "manifest.webmanifest") as antwort:
            assert json.load(antwort)["short_name"] == "Wörterbuch"


@pytest.fixture
def ausgabe(tmp_path, monkeypatch, site):
    monkeypatch.setattr(werkzeug, "AUSGABE", tmp_path)
    return tmp_path


def test_mini_aufnahme(ausgabe):
    with werkzeug.Aufnahme("test-mini") as a:
        a.start()
        a.szene("a")
        a.tippen("#search-input", "Hund")
        a.szene("b")
        a.zoom_auf("h1")
        a.pause(0.5)
        a.zoom_aus()
        a.pause(0.3)
    ziel = ausgabe / "test-mini"
    assert ffprobe(ziel / "aufnahme.mp4", "width,height") == "1920,1080"
    szenen = json.loads((ziel / "szenen.json").read_text())
    assert [s["id"] for s in szenen] == ["a", "b"]
    assert szenen[1]["zoom"]["ab"] < szenen[1]["zoom"]["bis"] < szenen[1]["ende"]


def test_herunterladen_woerterbuch(ausgabe):
    with werkzeug.Aufnahme("test-download") as a:
        a.seite.goto(a.basis + "#/info")
        a.start()
        a.szene("a")
        datei = a.herunterladen(lambda: a.klick("text=Wörterbuch als Datei herunterladen"))
    assert datei.name == "woerterbuch.html"
    assert datei.stat().st_size > 1_000_000


def test_scrollen_zu(ausgabe):
    with werkzeug.Aufnahme("test-scroll") as a:
        a.seite.goto(a.basis + "#/wort/Fahrrad")
        a.seite.get_by_role("heading", name="Fahrrad", exact=True).wait_for()
        a.start()
        a.szene("a")
        a.scrollen_zu(a.karte("Wortfamilie und sinnverwandte Wörter"), oben=100)
        oben = a.karte("Wortfamilie und sinnverwandte Wörter").bounding_box()["y"]
    assert abs(oben - 100) < 4


def test_bewegungen_dauern_so_lange_wie_angegeben(ausgabe, monkeypatch):
    """Auch wenn jeder Einzelschritt langsam ist (volle CPU), endet die Bewegung pünktlich."""
    import time
    with werkzeug.Aufnahme("test-zeit") as a:
        a.seite.goto(a.basis + "#/wort/Fahrrad")
        a.seite.get_by_role("heading", name="Fahrrad", exact=True).wait_for()
        a.start()
        a.szene("a")
        langsam = a.seite.mouse.move
        monkeypatch.setattr(a.seite.mouse, "move", lambda *args, **kw: (time.sleep(0.05), langsam(*args, **kw)))
        t = time.time()
        a.bewegen(900, 600, dauer=0.8)
        bewegen = time.time() - t
        t = time.time()
        a.scrollen_zu(a.karte("Häufige Fehler"), dauer=0.8)
        scrollen = time.time() - t
    assert bewegen < 1.6  # vorher: Schrittzahl × Verzögerung, hier über 3 s
    assert scrollen < 2.2
