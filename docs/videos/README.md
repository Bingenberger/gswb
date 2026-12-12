# Erklärvideo zum Grundschul-Wörterbuch

Ein Erklärvideo für Lehrkräfte (etwa 5 Minuten, sieben Kapitel): alle Funktionen der Pages-Fassung und
die Installation als App. Alles läuft lokal und lässt sich wiederholen: Ändert sich die Oberfläche,
nimmt man neu auf und rendert. Das Verfahren und die Werkzeuge stammen aus den Erklärvideos von abgen.

| Teil | Werkzeug | Ordner |
|---|---|---|
| Bildschirmaufnahme | Playwright + Chrome-Screencast, Full HD, sichtbarer Zeiger | `aufnahme/` |
| Sprechertext und Ton | Text als JSON, vertont mit VoiceStudio (lokal), Stimme „Erklaerstimme abgen“ | `sprecher/` |
| Schnitt, Zoom, Kapitel, Untertitel, Installationsgrafiken | Remotion | `remotion/` |
| Fertiges Video | MP4 1920×1080, WebVTT-Untertitel, Kapitelmarken | `fertig/` |

**Nicht ins Repository:** Videos, Tonspuren, Untertitel, Referenz-Tonhöhe und Zwischenstände
schließt `.gitignore` aus. Eingecheckt werden nur Skripte, Sprechertext und Schnittplan.

Aufgenommen wird die **Pages-Fassung**, lokal gebaut wie im Pages-Workflow
(`scripts/offline/build_offline.py --site`, nach `ausgabe/_site/`) und über einen kleinen
http-Server ausgeliefert – so greifen Manifest, Service Worker und der Download-Knopf.

## Ablauf

```bash
# 1. Aufnahme – baut die Site neu, frischer Browser
uv run --project docs/videos python docs/videos/aufnahme/video_woerterbuch.py

# 2. Ton, Zeitplan, Untertitel, Kapitel, Rendern – VoiceStudio-App muss offen sein
docs/videos/fertigstellen.sh grundschul-woerterbuch
```

Ohne Tonspuren rechnet `vorbereiten.mjs` mit geschätzten Sprechzeiten. Vorschau ohne Ton:
`cd docs/videos/remotion && node vorbereiten.mjs grundschul-woerterbuch && npx remotion studio`.

## Installierbarkeit prüfen

```bash
uv run --project docs/videos python docs/videos/aufnahme/pwa_pruefen.py
```

Prüft im Browser: Chrome hält die Seite für installierbar, Service Worker aktiv, Offline-Start,
Wortseite mit Umlaut offline, neuer Stand nach einer Veröffentlichung, alter Cache gelöscht,
heruntergeladene Datei ohne Download-Knopf und ohne Skriptfehler.

## Stimme

Dieselbe geklonte VoiceStudio-Stimme wie in den abgen-Videos. `sprechen.py` misst je Abschnitt die
Tonhöhe gegen `sprecher/referenz/grundton.json` (nur lokal, aus abgen kopiert) und erzeugt Ausreißer
neu. Anhören bleibt nötig.

## Einmalig

```bash
uv sync --project docs/videos
uv run --project docs/videos playwright install chromium
(cd docs/videos/remotion && npm install)
```

## Ergebnis

`fertig/grundschul-woerterbuch.mp4` (1920×1080, 30 fps), `fertig/grundschul-woerterbuch.vtt`
(Untertitel) und `fertig/grundschul-woerterbuch-kapitel.txt` (Kapitelmarken im Format `MM:SS Titel`,
passend für YouTube-Beschreibungen oder Moodle). Kontakt im Abspann: siehe `sprecher/grundschul-woerterbuch.json`.

Die Installationsschritte für PC, iPad und Android sind nachgestellte Grafiken (`remotion/src/Installation.tsx`);
Vorschau ohne Aufnahme: `npx remotion still src/index.ts grafik-ipad out.png --frame=200`.

## Wenn VoiceStudio sehr langsam ist

Ein kurzer Satz braucht normal etwa 20 Sekunden. Dauert er Minuten, läuft der Prozessor gedrosselt
(`cat /sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_avg_freq` unter Last weit unter 2 GHz) – Leistungsprofil
prüfen oder neu starten. Nicht gleichzeitig aufnehmen und vertonen.
