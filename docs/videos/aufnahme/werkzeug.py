"""Bausteine für die Aufnahme des Erklärvideos (Pages-Fassung des Grundschul-Wörterbuchs).

Nimmt die Seite per Chrome-Screencast (CDP) in Full HD auf, blendet einen gut sichtbaren
Mauszeiger mit Klick-Welle ein und schreibt Szenenmarken mit. Ergebnis je Video:

    ausgabe/<name>/aufnahme.mp4   – 30 fps, 1920×1080
    ausgabe/<name>/szenen.json    – [{id, start, ende, zoom?, bild?, schnitt?}] in Sekunden

Übernommen aus den Erklärvideos von abgen; statt einer Datei wird die lokal gebaute Pages-Fassung
über http aufgenommen (site_bau.py), damit Manifest, Service Worker und Download greifen.
"""

from __future__ import annotations

import base64
import json
import math
import shutil
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

import site_bau

FPS = 30
GERAETE = {
    "desktop": {"viewport": (1440, 810), "video": (1920, 1080), "touch": False},
    # Hochformat 4:5 für Reels: die Seite ordnet Wort und Bild untereinander an
    "hochkant": {"viewport": (648, 810), "video": (864, 1080), "touch": False},
}
AUSGABE = Path(__file__).resolve().parent.parent / "ausgabe"

# Mauszeiger und Klick-Welle – nur für die Aufnahme, die App selbst bleibt unverändert.
ZEIGER_JS = r"""
(() => {
  const an = () => {
    if (document.getElementById("__zeiger")) return;
    const z = document.createElement("div");
    z.id = "__zeiger";
    z.innerHTML = '<svg width="28" height="28" viewBox="0 0 28 28"><path d="M5 3 L5 23 L10.5 17.8 L14.2 26 L18 24.3 L14.4 16.3 L22 16 Z" fill="#111" stroke="#fff" stroke-width="2" stroke-linejoin="round"/></svg>';
    const pos = JSON.parse(sessionStorage.getItem("__zeiger") || "[720,405]");
    Object.assign(z.style, {position: "fixed", left: pos[0] + "px", top: pos[1] + "px", width: "28px", height: "28px",
      margin: "-3px 0 0 -5px", pointerEvents: "none", zIndex: 2147483647, filter: "drop-shadow(0 2px 3px rgba(0,0,0,.35))"});
    document.documentElement.appendChild(z);
    // Der Zeiger gehört nur ins Video, nie aufs gedruckte Blatt
    const druck = document.createElement("style");
    druck.textContent = "@media print { #__zeiger { display: none !important; } }";
    document.documentElement.appendChild(druck);
    addEventListener("mousemove", e => {
      z.style.left = e.clientX + "px"; z.style.top = e.clientY + "px";
      sessionStorage.setItem("__zeiger", JSON.stringify([e.clientX, e.clientY]));
    }, true);
    addEventListener("mousedown", e => {
      const w = document.createElement("div");
      Object.assign(w.style, {position: "fixed", left: e.clientX - 22 + "px", top: e.clientY - 22 + "px", width: "44px",
        height: "44px", borderRadius: "50%", border: "4px solid #f5a623", background: "rgba(245,166,35,.25)",
        pointerEvents: "none", zIndex: 2147483646, transition: "transform .5s ease-out, opacity .5s ease-out"});
      document.documentElement.appendChild(w);
      requestAnimationFrame(() => { w.style.transform = "scale(1.8)"; w.style.opacity = "0"; });
      setTimeout(() => w.remove(), 600);
    }, true);
  };
  if (document.readyState === "loading") addEventListener("DOMContentLoaded", an); else an();
})();
"""



def _verlauf(dauer: float, takt: float = 1 / 60):
    """Fortschritt 0…1 (ease-in-out) nach Uhrzeit; der letzte Wert ist immer 1."""
    t0 = time.time()
    while True:
        t = (time.time() - t0) / dauer
        if t >= 1:
            yield 1.0
            return
        yield 0.5 - 0.5 * math.cos(math.pi * t)
        time.sleep(takt)


class Aufnahme:
    """``with Aufnahme("grundschul-woerterbuch") as a:`` – baut die Site, startet einen http-Server
    und öffnet die Startseite in einem frischen Browser (leerer Speicher)."""

    def __init__(self, name: str, geraet: str = "desktop"):
        self.name = name
        self.geraet = geraet
        g = GERAETE[geraet]
        self.breite, self.hoehe = g["viewport"]
        self.video_breite, self.video_hoehe = g["video"]
        self.skala = self.video_breite / self.breite
        self.ziel = AUSGABE / name
        self.bilder = self.ziel / "bilder"
        self.szenen: list[dict] = []
        self.rahmen: list[tuple[float, str]] = []
        self.maus = (self.breite / 2, self.hoehe / 2)
        self._cdp = None

    # ------------------------------------------------------------------ Ablauf

    def __enter__(self) -> "Aufnahme":
        site = site_bau.bauen()
        shutil.rmtree(self.ziel, ignore_errors=True)
        self.bilder.mkdir(parents=True)
        self._server = site_bau.server(site)
        self.basis = self._server.__enter__()
        self._pw = sync_playwright().start()
        self._browser = self._pw.chromium.launch(args=["--lang=de-DE", "--hide-scrollbars"])
        self._ctx = self._browser.new_context(
            viewport={"width": self.breite, "height": self.hoehe}, device_scale_factor=self.skala,
            locale="de-DE", timezone_id="Europe/Berlin", accept_downloads=True)
        self._ctx.add_init_script(ZEIGER_JS)
        self.seite: Page = self._ctx.new_page()
        self.seite.goto(self.basis)
        self.seite.get_by_role("heading", name="Finde ein Wort").wait_for(timeout=60000)
        return self

    def __exit__(self, *exc) -> None:
        self.stopp()
        self._browser.close()
        self._pw.stop()
        self._server.__exit__(None, None, None)
        if exc[0] is None:
            self._video_bauen()

    def start(self) -> None:
        self._screencast_an(self.seite)
        self.t0 = time.time()
        self.pause(0.6)

    def stopp(self) -> None:
        if self._cdp:
            self.pause(0.8)
            self.t_ende = time.time()
            self._screencast_aus()
            if self.szenen:
                self.szenen[-1]["ende"] = round(self.t_ende - self.t0, 3)

    def _screencast_an(self, seite: Page) -> None:
        self._cdp = self._ctx.new_cdp_session(seite)
        self._cdp.on("Page.screencastFrame", self._rahmen)
        self._cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": self.video_breite,
                                                "maxHeight": self.video_hoehe, "everyNthFrame": 1})

    def _screencast_aus(self) -> None:
        try:
            self._cdp.send("Page.stopScreencast")
        except Exception:
            pass  # Seite schon geschlossen
        self._cdp = None

    def szene(self, sid: str) -> None:
        """Neue Szene beginnt jetzt (je Szene ein Sprechertext)."""
        jetzt = round(time.time() - self.t0, 3)
        if self.szenen:
            self.szenen[-1]["ende"] = jetzt
        self.szenen.append({"id": sid, "start": jetzt, "ende": None})

    def zoom(self, x: float, y: float, b: float, h: float) -> None:
        """Ab jetzt in diesen Ausschnitt zoomen, bis die Szene endet (Viewport-Koordinaten)."""
        self.szenen[-1]["zoom"] = {k: round(v * self.skala) for k, v in dict(x=x, y=y, b=b, h=h).items()}
        self.szenen[-1]["zoom"]["ab"] = round(time.time() - self.t0, 3)

    def zoom_auf(self, selektor, rand: float = 24, unten: float = 0) -> None:
        """Ab jetzt auf ein Element (bzw. alle Treffer zusammen) zoomen. selektor: CSS oder Locator."""
        treffer = self.seite.locator(selektor) if isinstance(selektor, str) else selektor
        boxen = [b for b in (el.bounding_box() for el in treffer.all()) if b]
        if not boxen:
            raise RuntimeError(f"zoom_auf: nichts gefunden für {selektor!r}")
        x0 = max(0, min(b["x"] for b in boxen) - rand)
        y0 = max(0, min(b["y"] for b in boxen) - rand)
        x1 = min(self.breite, max(b["x"] + b["width"] for b in boxen) + rand)
        y1 = min(self.hoehe, max(b["y"] + b["height"] for b in boxen) + rand + unten)
        self.zoom(x0, y0, x1 - x0, y1 - y0)

    def zoom_aus(self) -> None:
        """Ab jetzt aus dem Zoom der laufenden Szene herausfahren (sonst erst am Szenenende)."""
        self.szenen[-1]["zoom"]["bis"] = round(time.time() - self.t0, 3)

    # ------------------------------------------------------------------ Tab, Download

    def neuer_tab(self, ausloeser: Callable[[], None]) -> Page:
        """Aktion, die einen neuen Tab öffnet (z. B. Tafelbild); die Aufnahme folgt ihm."""
        with self._ctx.expect_page() as info:
            ausloeser()
        neu = info.value
        neu.wait_for_load_state()
        self._screencast_aus()
        self.seite = neu
        self._screencast_an(neu)
        self.seite.mouse.move(*self.maus)
        return neu

    def herunterladen(self, ausloeser: Callable[[], None]) -> Path:
        """Aktion mit Download; die Datei landet unter ausgabe/<name>/."""
        with self.seite.expect_download() as info:
            ausloeser()
        d = info.value
        ziel = self.ziel / d.suggested_filename
        d.save_as(ziel)
        return ziel





    # ------------------------------------------------------------------ Bedienung

    def pause(self, sek: float) -> None:
        self.seite.wait_for_timeout(int(sek * 1000))

    def bewegen(self, x: float, y: float, dauer: float = 0.7) -> None:
        """Weiche Mausbewegung (ease-in-out). Zeitbasiert: dauert ``dauer`` Sekunden, auch wenn
        einzelne Schritte unter Last länger brauchen (dann eben mit weniger Zwischenbildern)."""
        x0, y0 = self.maus
        for k in _verlauf(dauer):
            self.seite.mouse.move(x0 + (x - x0) * k, y0 + (y - y0) * k)
        self.maus = (x, y)

    def karte(self, ueberschrift: str):
        """Karte (section.card) der Seite, die diese Überschrift trägt."""
        return self.seite.locator("section.card").filter(
            has=self.seite.get_by_role("heading", name=ueberschrift, exact=True)).first

    def scrollen_zu(self, ziel, oben: float = 90, dauer: float = 1.0) -> None:
        """Weich scrollen, bis das Ziel oben (Abstand ``oben``) steht – so weit die Seite reicht."""
        el = self.seite.locator(ziel).first if isinstance(ziel, str) else ziel.first
        el.wait_for()
        start = self.seite.evaluate("scrollY")
        ende = self.seite.evaluate("""([el, oben]) => Math.max(0, Math.min(scrollY + el.getBoundingClientRect().top - oben,
            document.documentElement.scrollHeight - innerHeight))""", [el.element_handle(), oben])
        for k in _verlauf(dauer):
            self.seite.evaluate("y => scrollTo(0, y)", start + (ende - start) * k)
        self.pause(0.3)

    def mitte(self, ziel) -> tuple[float, float]:
        el = self.seite.locator(ziel).first if isinstance(ziel, str) else ziel.first
        el.scroll_into_view_if_needed()
        bb = el.bounding_box()
        if not bb:
            raise RuntimeError(f"nicht sichtbar: {ziel}")
        return bb["x"] + bb["width"] / 2, bb["y"] + bb["height"] / 2

    def klick(self, ziel=None, xy: tuple[float, float] | None = None, nachher: float = 0.6,
              doppelt: bool = False) -> None:
        """Hinfahren und klicken. ziel: CSS-Selektor oder Playwright-Locator."""
        x, y = xy or self.mitte(ziel)
        self.bewegen(x, y)
        self.pause(0.25)
        self.seite.mouse.click(x, y, click_count=2 if doppelt else 1)
        self.pause(nachher)

    def tippen(self, ziel, text: str, tempo: int = 55) -> None:
        self.klick(ziel, nachher=0.2)
        self.schreiben(text, tempo)

    def schreiben(self, text: str, tempo: int = 55) -> None:
        """In das Feld mit dem Fokus tippen."""
        self.seite.keyboard.type(text, delay=tempo)
        self.pause(0.4)



    # ------------------------------------------------------------------ Video

    def _rahmen(self, ev: dict) -> None:
        datei = self.bilder / f"{len(self.rahmen):06d}.jpg"
        datei.write_bytes(base64.b64decode(ev["data"]))
        self.rahmen.append((ev["metadata"]["timestamp"], datei.name))
        try:
            self._cdp.send("Page.screencastFrameAck", {"sessionId": ev["sessionId"]})
        except Exception:
            pass

    def _video_bauen(self) -> None:
        """Rahmen mit variablem Abstand → gleichmäßige 30 fps (concat-Demuxer mit Dauern)."""
        r = sorted(self.rahmen)
        if not r:
            raise RuntimeError("keine Rahmen aufgenommen")
        liste = self.ziel / "rahmen.txt"
        zeilen = []
        # Bis zum ersten Rahmen das erste Bild zeigen, damit die Szenenzeiten (ab t0) stimmen.
        vorlauf = max(0.0, r[0][0] - self.t0)
        for i, (ts, datei) in enumerate(r):
            naechster = r[i + 1][0] if i + 1 < len(r) else self.t_ende
            dauer = max(0.001, naechster - ts) + (vorlauf if i == 0 else 0)
            zeilen += [f"file 'bilder/{datei}'", f"duration {dauer:.4f}"]
        zeilen.append(f"file 'bilder/{r[-1][1]}'")
        liste.write_text("\n".join(zeilen) + "\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(liste),
                        "-vf", f"fps={FPS},scale={self.video_breite}:{self.video_hoehe}:flags=lanczos,format=yuv420p",
                        "-c:v", "libx264", "-crf", "18", "-preset", "medium", str(self.ziel / "aufnahme.mp4")],
                       check=True)
        # Videozeit 0 = früherer von t0 und erstem Rahmen; Szenenzeiten darauf umrechnen.
        versatz = max(0.0, self.t0 - r[0][0])
        for sz in self.szenen:
            sz["start"] = round(sz["start"] + versatz, 3)
            sz["ende"] = round(sz["ende"] + versatz, 3)
            for schluessel in ("zoom", "bild", "schnitt"):
                if schluessel in sz:
                    sz[schluessel]["ab"] = round(sz[schluessel]["ab"] + versatz, 3)
            for schluessel in ("schnitt", "zoom"):
                if "bis" in sz.get(schluessel, {}):
                    sz[schluessel]["bis"] = round(sz[schluessel]["bis"] + versatz, 3)
        (self.ziel / "szenen.json").write_text(json.dumps(self.szenen, indent=2, ensure_ascii=False))
        (self.ziel / "geraet.json").write_text(json.dumps(
            {"geraet": self.geraet, "breite": self.video_breite, "hoehe": self.video_hoehe}))
        shutil.rmtree(self.bilder)
        liste.unlink()
        print(f"{self.ziel / 'aufnahme.mp4'}: {len(r)} Rahmen, {len(self.szenen)} Szenen")
