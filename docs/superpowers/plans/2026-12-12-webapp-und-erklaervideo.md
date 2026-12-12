# Installierbare Webapp und Erklärvideo – Umsetzungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Die Pages-Fassung des Wörterbuchs wird als App installierbar und offline startfähig; danach entsteht ein Erklärvideo (8–10 min) für Lehrkräfte.

**Architecture:** `build_offline.py` bekommt einen Modus `--site DIR`, der neben `index.html` und `woerterbuch.html` Manifest, Service Worker und Symbole schreibt; das Template verlinkt sie und registriert den Worker nur unter http(s). Das Video entsteht in `docs/videos/` mit den aus abgen kopierten und angepassten Werkzeugen: Playwright nimmt die lokal gebaute Site auf, VoiceStudio vertont, Remotion schneidet und ergänzt Kapitelkarten und nachgestellte Installationsgrafiken.

**Tech Stack:** Python 3.12 (stdlib, unittest/pytest), Vanilla-JS im Template, Service Worker, GitHub Actions; Playwright (Python, via uv), VoiceStudio-CLI, Remotion 4.0.549 / React 19 / TypeScript.

**Spec:** `docs/superpowers/specs/2026-12-12-webapp-und-erklaervideo-design.md`

**Vorlage für Teil B:** `/home/emrichschule/abgen/docs/videos/` (README.md dort lesen).

## Global Constraints

- Keine Änderung an der Flask-Fassung (`grundschul_woerterbuch/`, `templates/`).
- `woerterbuch.html` bleibt eigenständig: unter `file://` keine Service-Worker-Registrierung, kein Download-Knopf, nichts, was ohne Nachbardateien bricht.
- Pages-Workflow nutzt nur Python aus dem Runner – keine neuen Abhängigkeiten dort (PNG-Symbole werden eingecheckt).
- Manifest: `name` „Grundschul-Wörterbuch“, `short_name` „Wörterbuch“, `start_url`/`scope` `./`, `display` `standalone`, `lang` `de`.
- Sichtbarer Text auf Deutsch mit Umlauten und ß; im Video Anrede „du“.
- Kontakt im Video (Abschluss): florian@foerster.rocks – gesprochen und eingeblendet, sonst nirgends neu einfügen.
- Videos, Tonspuren, `.vtt`, Zwischenstände nie ins Repository (`docs/videos/.gitignore` wie abgen).
- Stimme: VoiceStudio „Erklaerstimme abgen“ (existiert bereits in der App).

## Review Focus

1. Neue Veröffentlichung nach Installation → App zeigt nach spätestens zweitem Start den neuen Stand (Cache-Name enthält Build-Kennung, alte Caches werden gelöscht). Test in Task 1 (Kennung ändert sich mit dem Inhalt) und Task 4 (Playwright: zweiter Build wird übernommen).
2. Heruntergeladene `woerterbuch.html` per `file://` geöffnet → lädt normal, keine Konsolenfehler außer dem fehlenden Manifest, kein Download-Knopf. Test in Task 2 und Task 4.
3. Offline-Start nach erstem Besuch → Startseite „Finde ein Wort“ erscheint. Test in Task 4.
4. Wortseite offline mit Umlaut-Lemma (`#/wort/Bär`) → lädt aus dem Cache, weil nur die Hash-Route wechselt. Test in Task 4.
5. Lizenzlinks (fremde Adressen) offline → werden vom Worker nicht abgefangen (Browserfehler statt kaputter Antwort). Test in Task 1 (Worker-Quelltext prüft `origin`).

---

### Task 1: Site-Build mit Manifest, Service Worker und Symbolen

**Files:**
- Create: `scripts/offline/pwa/icon.svg` (eigenes Motiv: „Aa“ in Fredoka Bold, Hintergrund `--ink` #243042, Schrift weiß, abgerundet)
- Create: `scripts/offline/pwa/icon-192.png`, `icon-512.png`, `icon-maskable-512.png` (Motiv in den inneren 80 %), `apple-touch-icon.png` (180×180, ohne Transparenz) – einmalig lokal aus dem SVG erzeugt (z. B. `rsvg-convert` oder Inkscape), eingecheckt
- Create: `scripts/offline/pwa/sw.js` (Vorlage mit Platzhalter `__BUILD__` und `__FILES__`)
- Modify: `scripts/offline/build_offline.py`
- Test: `tests/test_offline_build.py`

**Interfaces:**
- Produces: `write_site(html: str, site: Path) -> str` – schreibt `index.html`, `woerterbuch.html` (identischer Inhalt), `manifest.webmanifest`, `sw.js`, `icons/*.png`; gibt die Build-Kennung zurück (erste 12 Zeichen SHA-256 über `html`).
- Produces: CLI `--site DIR` (schließt `--out` aus); `SITE_FILES: list[str]` = `["./", "index.html", "manifest.webmanifest", "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png"]` – das ist die Vorlade-Liste im Worker (`woerterbuch.html` nicht vorladen).

- [ ] **Step 1: Tests schreiben**

```python
def test_site_contains_pwa_files(self):  # build mit --site in tmp (wie test_build_writes_single_file)
    for name in ["index.html", "woerterbuch.html", "manifest.webmanifest", "sw.js",
                 "icons/icon-192.png", "icons/icon-512.png", "icons/icon-maskable-512.png", "icons/apple-touch-icon.png"]:
        self.assertTrue((site / name).exists(), name)
    m = json.loads((site / "manifest.webmanifest").read_text(encoding="utf-8"))
    self.assertEqual((m["name"], m["short_name"], m["start_url"], m["scope"], m["display"], m["lang"]),
                     ("Grundschul-Wörterbuch", "Wörterbuch", "./", "./", "standalone", "de"))
    self.assertIn("maskable", [i.get("purpose") for i in m["icons"]])
    self.assertEqual((site / "index.html").read_bytes(), (site / "woerterbuch.html").read_bytes())

def test_service_worker_has_build_id(self):
    build_id = b.write_site("<html>a</html>", site)
    sw = (site / "sw.js").read_text(encoding="utf-8")
    self.assertIn(f"gswb-{build_id}", sw)
    self.assertNotIn("__BUILD__", sw); self.assertNotIn("__FILES__", sw)
    self.assertIn("self.location.origin", sw)          # fremde Adressen nicht abfangen
    self.assertNotEqual(build_id, b.write_site("<html>b</html>", site2))
```

- [ ] **Step 2:** `python3 -m pytest -q tests/test_offline_build.py` → FAIL (`write_site` fehlt).
- [ ] **Step 3: Implementieren.** `build()` schreibt bei `args.site` über `write_site`, sonst wie bisher nach `--out` (Test-Args-Objekt bekommt `site=None`). `sw.js`: `install` → `caches.open("gswb-"+BUILD).addAll(FILES)` + `skipWaiting()`; `activate` → alle Caches `gswb-*` außer dem aktuellen löschen + `clients.claim()`; `fetch` → nur GET und gleicher Origin; `request.mode === "navigate"`: erst Netz (Antwort in Cache legen), bei Fehler `caches.match("index.html")`; sonst Cache zuerst, dann Netz. Manifest mit `background_color` `#f0efeb`, `theme_color` `#243042`.
- [ ] **Step 4:** Tests → PASS; `python3 scripts/offline/build_offline.py --svg-dir data/offline/svg_min --ohne-svgo --site /tmp/claude-1003/s/877343164056/scratchpad/site` läuft durch.
- [ ] **Step 5: Commit** „Offline-Fassung: Manifest, Service Worker und App-Symbole“.

### Task 2: Template – Einbindung, Installationsanleitung, Download-Knopf

**Files:**
- Modify: `scripts/offline/template.html` (Kopf; `infoPage()`; Start-IIFE)
- Test: `tests/test_offline_build.py`

**Interfaces:**
- Consumes: Dateinamen aus Task 1 (`manifest.webmanifest`, `sw.js`, `icons/apple-touch-icon.png`, `woerterbuch.html`).
- Produces: `const IS_WEB = /^https?:$/.test(location.protocol);` im Skript; Hinweise-Seite mit `h3` „Als App installieren“ und Link `a.primary-button[download][href="woerterbuch.html"]` mit Text „Wörterbuch als Datei herunterladen“ (Task 5 klickt danach).

- [ ] **Step 1: Test schreiben**

```python
def test_template_pwa_hooks(self):
    html = built_html()  # Hilfsfunktion: Build in tmp, Inhalt zurück
    self.assertIn('<link rel="manifest" href="manifest.webmanifest">', html)
    self.assertIn('<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">', html)
    self.assertIn('<meta name="theme-color" content="#243042">', html)
    self.assertIn("IS_WEB && \"serviceWorker\" in navigator", html)
    self.assertIn("Als App installieren", html)
    self.assertIn("Wörterbuch als Datei herunterladen", html)
```

- [ ] **Step 2:** Test → FAIL.
- [ ] **Step 3: Implementieren.** Registrierung nach `route()`: `if (IS_WEB && "serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});`. In `infoPage()` vor „Sprachausgabe“: Abschnitt „Als App installieren“ mit drei kurzen Absätzen – iPad: Safari → Teilen → „Zum Home-Bildschirm“; Android: Chrome → Menü ⋮ → „App installieren“; PC/Chromebook: Chrome oder Edge → Installieren-Symbol in der Adressleiste. Satz: „Nach dem ersten Öffnen funktioniert die App auch ohne Internet.“ Nur wenn `IS_WEB`: Abschnitt „Als Datei“ mit Satz „Für Moodle, eine Lernplattform oder ein Gerät ohne Internet: eine einzige Datei, die du überall öffnen kannst.“ und dem Download-Link.
- [ ] **Step 4:** Tests → PASS; Seite lokal mit `python3 -m http.server -d /tmp/claude-1003/s/877343164056/scratchpad/site 8765` ansehen (`#/info`), dieselbe Datei per `file://` öffnen: kein Download-Abschnitt.
- [ ] **Step 5: Commit** „Offline-Fassung: als App installieren und Datei herunterladen“.

### Task 3: Pages-Workflow

**Files:**
- Modify: `.github/workflows/pages.yml`

- [ ] **Step 1:** Bauschritt ersetzen durch `python scripts/offline/build_offline.py --svg-dir data/offline/svg_min --ohne-svgo --site _site` + `touch _site/.nojekyll` (kein `cp` mehr). `paths` ergänzen: `scripts/offline/**` deckt `pwa/` schon ab – prüfen.
- [ ] **Step 2:** YAML prüfen: `python3 -c "import yaml,sys; yaml.safe_load(open('.github/workflows/pages.yml'))"` (oder ohne PyYAML: Sichtprüfung).
- [ ] **Step 3: Commit** „Pages: Site mit Manifest und Service Worker bauen“. **Nicht pushen** – Push/PR erst nach Freigabe durch den Nutzer.

### Task 4: Video-Werkzeuge übernehmen und Offline-Fähigkeit prüfen

**Files:**
- Create (aus abgen kopiert, angepasst): `docs/videos/{README.md, pyproject.toml, .gitignore, fertigstellen.sh}`, `docs/videos/sprecher/{sprechen.py, tonhoehe.py}`, `docs/videos/remotion/{package.json, package-lock.json, remotion.config.ts, tsconfig.json, rendern.mjs, vorbereiten.mjs, untertitel.mjs, untertitel.test.mjs, src/index.ts, src/Root.tsx, src/Erklaervideo.tsx, src/plaene/alle.ts}`, `docs/videos/tests/{conftest.py, test_tonhoehe.py, test_sprechen.py, test_aufnahme.py}` (nur die, die nach dem Anpassen sinnvoll sind)
- Create: `docs/videos/aufnahme/werkzeug.py` (aus abgen, ohne `demo`, ohne Druck/Blatt/Bilder-Funktionen), `docs/videos/aufnahme/site.py`, `docs/videos/aufnahme/pwa_pruefen.py`
- Nicht übernehmen: Reels, `stimme.py`, `demo.py`, `server.py`, abgen-Pläne.

**Interfaces:**
- Produces: `site.bauen() -> Path` (baut `ausgabe/_site` per `build_offline.py --site`), `site.server(pfad: Path) -> ContextManager[str]` (http.server auf freiem Port, liefert Basis-URL).
- Produces: `Aufnahme(name: str, geraet: str = "desktop")` – baut Site, startet Server, öffnet Basis-URL, wartet auf `heading "Finde ein Wort"`; Methoden wie abgen: `start, stopp, szene, zoom_auf, zoom_aus, klick, tippen, schreiben, pause, bewegen, mitte, herunterladen`. Geräte: `desktop` (1920×1080 Viewport 1280×720) und `tablet` (iPad quer, wie abgen `GERAETE`).
- Produces: Ausgabe wie abgen: `ausgabe/<name>/{aufnahme.mp4, szenen.json, geraet.json}`.

- [ ] **Step 1:** Dateien kopieren, Namen anpassen (`abgen-erklaervideos` → `gswb-erklaervideo`, Texte in README auf das Wörterbuch), `uv sync --project docs/videos`, `uv run --project docs/videos playwright install chromium`, `(cd docs/videos/remotion && npm install)`.
- [ ] **Step 2:** `uv run --project docs/videos pytest -q` und `node --test docs/videos/remotion/untertitel.test.mjs` → PASS.
- [ ] **Step 3: `pwa_pruefen.py` schreiben** (Skript, kein pytest – braucht Browser): baut Site, startet Server, Chromium-Kontext; prüft nacheinander und bricht mit klarer Meldung ab:
  1. `navigator.serviceWorker.ready` wird erreicht; `fetch("manifest.webmanifest")` liefert `name`.
  2. `context.set_offline(True)`, Reload → `heading "Finde ein Wort"` sichtbar; `goto(base+"#/wort/Bär")` → `h1` „Bär“ (oder anderes Umlaut-Lemma aus dem Bestand).
  3. Online, Site mit geändertem Inhalt neu bauen (Marker in `index.html` anhängen), zweimal neu laden → Marker im DOM-Quelltext, nur ein Cache `gswb-*`.
  4. `file://…/woerterbuch.html` öffnen → „Finde ein Wort“, `#/info` ohne „Wörterbuch als Datei herunterladen“.
- [ ] **Step 4:** `uv run --project docs/videos python docs/videos/aufnahme/pwa_pruefen.py` → „alles in Ordnung“. Zusätzlich manuell im echten Chrome: Installieren-Symbol in der Adressleiste erscheint (`http://localhost`).
- [ ] **Step 5: Commit** „Erklärvideo: Werkzeuge aus abgen, Prüfung der Offline-App“.

### Task 5: Aufnahme und Sprechertext

**Files:**
- Create: `docs/videos/aufnahme/video_woerterbuch.py`
- Create: `docs/videos/sprecher/grundschul-woerterbuch.json`

**Interfaces:**
- Consumes: `Aufnahme` aus Task 4; Download-Link aus Task 2.
- Produces: Szenen-IDs mit Kapitelpräfix `k<N>-<thema>` (z. B. `k2-vorschlaege`); Sprecher-JSON wie abgen (`nummer`, `titel`, `intro`, `szenen`, `outro`) plus
  `"kapitel": [{"titel": "Suchen", "ab": "k2-start"}, …]` und `"grafiken": {"k7-ipad": "…Text…", "k7-android": "…Text…"}` (Szenen ohne Aufnahme, Task 6).

- [ ] **Step 1: Beispielwörter prüfen** im Bestand (`data/import_words/`): ein Verlängerungswort mit Bild (Vorschlag „Hund“), eine Fehlschreibung mit Treffer (Vorschlag „Fahrad“ → „Fahrrad“), eine gebeugte Form (Vorschlag „lief“ → „laufen“), ein Wort mit Wortfamilie und Wortfeld, ein Wort mit Übersetzungen. Gewählte Wörter oben im Skript als Konstanten.
- [ ] **Step 2: Aufnahmeskript** nach Kapiteln der Spec (1–7; Kapitel 7 nur der PC-Teil als Aufnahme: Hinweise-Seite „Als App installieren“ zeigen; den Chrome-Installationsdialog kann Playwright nicht zeigen → als Grafik in Task 6). Kapitel 6 zeigt den Download-Knopf (`a.herunterladen`). Szenen je 5–20 s, Zoom auf das jeweilige Element.
- [ ] **Step 3: Sprechertext**: je Szene 1–3 kurze Sätze, „du“, keine Fachbegriffe ohne Erklärung; Intro nennt die Adresse; Outro: Adresse und „Fragen oder einen Fehler gefunden? Schreib an florian@foerster.rocks.“ Gesamtlänge Ziel 8–10 min (ca. 1100–1400 Wörter).
- [ ] **Step 4:** Aufnahme laufen lassen: `uv run --project docs/videos python docs/videos/aufnahme/video_woerterbuch.py` → `ausgabe/grundschul-woerterbuch/aufnahme.mp4`; `node vorbereiten.mjs grundschul-woerterbuch` meldet keine fehlenden Texte.
- [ ] **Step 5: Commit** „Erklärvideo: Aufnahme und Sprechertext“.

### Task 6: Remotion – Kapitel, Installationsgrafiken, Kapitelmarken

**Files:**
- Modify: `docs/videos/remotion/vorbereiten.mjs`, `docs/videos/remotion/src/Erklaervideo.tsx`
- Create: `docs/videos/remotion/src/Installation.tsx`
- Modify: `docs/videos/remotion/untertitel.test.mjs` (oder neuer Test `kapitel.test.mjs`)

**Interfaces:**
- Consumes: `kapitel`, `grafiken` aus dem Sprecher-JSON (Task 5).
- Produces: Plan-Felder `kapitel: {titel: string, frame: number}[]`; Szenen mit `art: "aufnahme" | "grafik"` (Grafik: `id` aus `grafiken`, Dauer aus Ton wie `block()`); Datei `fertig/grundschul-woerterbuch-kapitel.txt` im Format `MM:SS Titel` (erste Zeile `00:00 Einstieg`); Funktion `kapitelmarken(plan, fps) -> string` exportiert aus `untertitel.mjs`.

- [ ] **Step 1: Test** `kapitelmarken` mit kleinem Plan (Intro 150 Frames, zwei Kapitel ab Frame 150 und 2000 bei 30 fps) → `"00:00 Einstieg\n00:05 Suchen\n01:06 Wortseite\n"`.
- [ ] **Step 2:** `node --test` → FAIL.
- [ ] **Step 3: Implementieren.** `vorbereiten.mjs`: Grafik-Szenen an der Stelle einfügen, die ihre ID-Reihenfolge im Sprecher-JSON vorgibt (nach der letzten Aufnahmeszene desselben Kapitels); Kapitelframes berechnen; Kapiteldatei schreiben. `Erklaervideo.tsx`: zu Kapitelbeginn eine 1,5-s-Kapitelkarte (Nummer + Titel, Farben aus `styles.css`: `--ink`, `--periwinkle-soft`, `--apricot-milk`) über dem ersten Bild; Grafik-Szenen rendern `Installation`. `Installation.tsx`: drei vereinfachte, selbst gezeichnete Abläufe (keine fremden Screenshots, keine Markenlogos): *PC/Chromebook* (Browserfenster, Adressleiste mit Installieren-Symbol, Dialog „App installieren?“ → Fenster ohne Adressleiste), *iPad* (Safari-Leiste → Teilen-Symbol → Eintrag „Zum Home-Bildschirm“ → App-Symbol „Wörterbuch“ auf dem Home-Bildschirm), *Android* (Menü ⋮ → „App installieren“ → Symbol). Schritte im Takt der Untertitel einblenden. Das App-Symbol ist `scripts/offline/pwa/icon-512.png` (nach `remotion/public/` kopieren).
- [ ] **Step 4:** Tests → PASS; `npx remotion studio` – Kapitelkarten und Grafiken ansehen.
- [ ] **Step 5: Commit** „Erklärvideo: Kapitel und Installationsgrafiken“.

### Task 7: Vertonen, Rendern, Abnahme

**Files:**
- Modify: `docs/videos/README.md` (Ablauf für dieses Video, Kapitelmarken, Kontakt)

- [ ] **Step 1:** VoiceStudio-App muss offen sein (Nutzer startet sie). `docs/videos/fertigstellen.sh grundschul-woerterbuch`.
- [ ] **Step 2:** Prüfen: `ffprobe` Dauer 8–10 min, 1920×1080; `fertig/grundschul-woerterbuch.vtt` und `-kapitel.txt` vorhanden; Stichproben-Frames (`ffmpeg -ss … -frames:v 1`) je Kapitel ansehen; Tonhöhen-Ausreißer laut `sprechen.py` = 0.
- [ ] **Step 3:** Dem Nutzer Video, Untertitel und Kapitelliste zur Abnahme geben – Anhören bleibt nötig (Stimmwechsel erkennt die Prüfung nicht sicher).
- [ ] **Step 4: Commit** „Erklärvideo: Anleitung“ (nur README, keine Medien).
