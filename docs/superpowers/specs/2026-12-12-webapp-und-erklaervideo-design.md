# Installierbare Webapp und Erklärvideo für Lehrkräfte

Stand: 2026-12-12

## Absicht

Lehrkräfte sollen das Grundschul-Wörterbuch aus der HTML-Fassung auf GitHub Pages
(vermutlich https://bingenberger.github.io/gswb/ – vor der Aufnahme prüfen) kennenlernen und auf Schulgeräten als App installieren
können. Dazu gibt es ein Erklärvideo, das alle Funktionen der HTML-Fassung und die
Installation zeigt. Damit das Video keine halbe Lösung vorführt, wird die Pages-Fassung vorher
richtig installierbar und offline nutzbar gemacht.

## Ziele

1. **Installierbar (Teil A):** Die Pages-Fassung bekommt Web-App-Manifest, App-Symbole und einen
   Service Worker. Chrome/Edge (PC, Chromebook, Android) zeigen „App installieren“, iPadOS legt
   über „Zum Home-Bildschirm“ eine eigenständige App an. Nach dem ersten Aufruf startet die App
   ohne Internet.
2. **Erklärvideo (Teil B):** ein Video, ca. 8–10 Minuten, 1920×1080, mit Sprecherin, Untertiteln
   (WebVTT) und Kapitelmarken, für Lehrkräfte.

## Nicht-Ziele

- Keine Änderung an der Flask-Fassung (Server, Wortlisten, Üben, Material, Handschrift).
  Das Video zeigt nur die HTML-Fassung.
- Keine Videoserie wie bei abgen, kein Reel.
- Videos, Tonspuren und Zwischenstände kommen nicht ins Repository.

## Anti-Ziele

- Die heruntergeladene Einzeldatei (`woerterbuch.html`, z. B. für Moodle oder per `file://`)
  darf nicht kaputtgehen: Ohne http(s) wird kein Service Worker registriert, und die Datei
  bleibt eigenständig.
- Kein veralteter Stand für immer: Nach einer neuen Veröffentlichung muss die App den neuen
  Wortbestand bekommen (spätestens beim übernächsten Start).
- Das Video zeigt nichts, was die Fassung nicht kann.

## Ansätze

**Installierbarkeit**

- *Gewählt: Manifest + Service Worker als zusätzliche Dateien im Pages-Build.* `build_offline.py`
  bzw. der Pages-Workflow legen `manifest.webmanifest`, `sw.js` und PNG-Symbole neben
  `index.html`. Das Template verlinkt das Manifest und registriert den Service Worker nur unter
  http(s). Echte Installation in Chrome/Edge, Offline-Start überall.
- *Verworfen: nur „Zum Home-Bildschirm“ ohne Service Worker.* Kein Installieren-Knopf in
  Chrome/Edge, Offline-Start nicht gesichert.
- *Verworfen: Manifest als data-URL in der HTML-Datei.* Chrome braucht für die Installation
  ohnehin einen Service Worker als eigene Datei.

**Video**

- *Gewählt: ein Video mit Kapiteln* (Wunsch: „ein umfassendes Erklärvideo“), gebaut mit dem
  Verfahren aus abgen: Playwright-Aufnahme → Sprechertext als JSON → VoiceStudio → Remotion.
- *Verworfen: Serie kurzer Videos wie bei abgen* – nicht gewünscht, kann später aus den Kapiteln
  geschnitten werden.

## Teil A: Entscheidungen

- Dateien in `_site/`: `index.html`, `woerterbuch.html` (Download), `manifest.webmanifest`,
  `sw.js`, `icons/icon-192.png`, `icons/icon-512.png`, `icons/icon-maskable-512.png`,
  `icons/apple-touch-icon.png` (180×180).
- Manifest: `name` „Grundschul-Wörterbuch“, `short_name` „Wörterbuch“, `start_url` und `scope`
  `./`, `display` `standalone`, Farben aus `styles.css`, `lang` `de`.
- App-Symbol: einfaches, eigenes Motiv (Buch/„Aa“ in Fredoka auf Akzentfarbe), als SVG im Repo
  unter `scripts/offline/`, PNGs werden beim Bauen erzeugt oder als fertige PNGs eingecheckt
  (der Pages-Runner hat nur Python – Entscheidung des Umsetzers, ohne neue Abhängigkeit im
  Workflow bevorzugt: PNGs einchecken).
- Service Worker: Cache-Name enthält eine Build-Kennung (Hash der `index.html`), die
  `build_offline.py` einsetzt. Install: alle Dateien vorladen. Fetch: für Seitenaufrufe
  erst Netz, bei Fehler Cache; für die übrigen eigenen Dateien Cache zuerst. Activate: alte
  Caches löschen. Fremde Adressen (Lizenzlinks) werden nicht abgefangen.
- Template: `<link rel="manifest">`, `<link rel="apple-touch-icon">`, `theme-color`;
  Registrierung nur wenn `location.protocol` http/https und `serviceWorker in navigator`.
  Die Seite „Hinweise“ bekommt einen kurzen Abschnitt „Als App installieren“ (iPad, Android,
  PC/Chromebook), damit Lehrkräfte die Anleitung auch ohne Video finden.
- Download (entschieden): Die Seite „Hinweise“ bekommt einen Knopf „Wörterbuch als Datei
  herunterladen“ (Link auf `woerterbuch.html` mit `download`-Attribut) und einen Satz, wofür
  die Datei gedacht ist (Moodle, Lernplattform, Gerät ohne Internet). Der Knopf erscheint nur,
  wenn die Seite über http(s) läuft – in der heruntergeladenen Datei selbst ist er sinnlos.
  Die Datei bleibt eigenständig: unter `file://` keine Service-Worker-Registrierung, keine
  Manifest-Abhängigkeit.
- Der Pages-Workflow muss bei Änderungen an den neuen Dateien neu bauen (`paths` ergänzen).
- Tests: `pytest` prüft, dass der Build Manifest, Service Worker und Symbole erzeugt, dass die
  Build-Kennung eingesetzt ist und dass `woerterbuch.html` ohne diese Dateien funktionsfähig
  bleibt (Registrierung nur unter http(s)). Manuell: Lighthouse/Chrome „installierbar“,
  Offline-Start nach Installation.

## Teil B: Entscheidungen

- Ort: `GSWB/docs/videos/` mit dem Aufbau aus abgen (`aufnahme/`, `sprecher/`, `remotion/`,
  `fertig/`, `fertigstellen.sh`, `.gitignore`). Werkzeuge aus abgen werden übernommen und
  angepasst (`werkzeug.py`, `sprechen.py`, `tonhoehe.py`, `vorbereiten.mjs`, `untertitel.mjs`,
  `Erklaervideo.tsx`), nicht verlinkt – das Wörterbuch-Repo soll für sich laufen.
- Aufnahme: Playwright/Chromium, Full HD, sichtbarer Zeiger, von einer lokal gebauten
  Pages-Fassung (`_site/` über einen kleinen http-Server, damit auch Manifest und Service Worker
  greifen) – gleicher Stand wie online, reproduzierbar. Im Bild wird als Adresse die echte
  Pages-Adresse genannt.
- Stimme: die geklonte VoiceStudio-Stimme „Erklaerstimme abgen“, gleiche Tonhöhenprüfung.
- Sprechertext: Anrede mit „du“ wie in den abgen-Videos (die sich ebenfalls an Lehrkräfte
  richten), kurze Sätze, je Szene ein Text.
- Kapitel (je Kapitel eine Titeleinblendung, Kapitelmarken als Liste für YouTube/Moodle):
  1. Einstieg: Was ist das Wörterbuch, für wen, läuft im Browser, ohne Anmeldung, ohne Daten.
  2. Suchen: Startseite, Wort des Tages, Suche mit Vorschlägen, Fehlschreibung → „meintest du?“,
     Grundform aus gebeugter Form, Suche in der Kopfzeile.
  3. Die Wortseite: Wortart-Farbe, Silben, Vorlesen (ganz und in Silben), Bild, Klassenstufe,
     Grundwortschatz-Hinweis, Beugung (Deklination/Konjugation/Steigerung), Übersetzungen mit
     Vorlesen, Rechtschreibstrategien mit Tipp, Wortfamilie und Wortfeld.
  4. Rechtschreibstrategien: Übersicht FRESCH, Strategieseite mit Wortliste, Filter Klasse 1/2
     und 3/4.
  5. Grundwortschatz NRW und ABC-Register, Stufenfilter.
  6. Im Unterricht: Vorlesen über die Gerätestimme, Tablet in der Hand der Kinder, Datei für
     Moodle/Lernplattform herunterladen, Hinweise und Lizenzen.
  7. Als App installieren: PC/Chromebook (Chrome/Edge, Aufnahme), Android (nachgestellte
     Schritte), iPad (Safari → Teilen → Zum Home-Bildschirm, nachgestellte Schritte in
     Remotion), danach offline nutzbar.
  8. Abschluss: Adresse des Wörterbuchs; Fragen und Fehlermeldungen per Mail an
     florian@foerster.rocks (entschieden, wird gesprochen und eingeblendet).
- Die iPad- und Android-Schritte werden in Remotion als nachgebaute, vereinfachte Grafiken
  gezeigt (keine Bildschirmfotos fremder Oberflächen). Die PC-Installation wird echt
  aufgenommen, soweit Playwright den Installationsdialog zeigen kann; sonst ebenfalls
  nachgestellt.
- Ausgabe: `fertig/grundschul-woerterbuch.mp4`, `.vtt` und `kapitel.txt` (Zeitmarken).

## Dem Umsetzer überlassen

- Genaue Beispielwörter (Vorschlag: „Fahrrad“, „Hund“ für Verlängern, Fehlschreibung „Fahrad“,
  Beugung „lief“ → „laufen“), sofern sie im Bestand sind.
- Gestaltung der Titel- und Kapiteleinblendungen in Anlehnung an abgen, Farben des Wörterbuchs.
- Ob die Gerätestimme in der Aufnahme hörbar ist (Playwright-Chromium unter Linux hat oft
  keine Stimme) – sonst wird das Vorlesen gezeigt und gesagt, nicht gehört.
