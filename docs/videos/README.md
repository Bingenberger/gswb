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

## Instagram: Reels und Slides

**Reels** (1080×1920, 20–30 s, ohne Sprecherin): geschnitten aus der Aufnahme des Erklärvideos
(`ausgabe/grundschul-woerterbuch/`) und den Installationsgrafiken. Die Pläne liegen in `reels/plaene/`
(Schlagzeile, Clips mit Szene, Tempo, Zeile und Ausschnitt; `{"grafik": "ipad"|"android"|"pc"}` für die
Installationsschritte). Schnitte fallen auf den Takt der Musik. Den Takt erkennt `reels/takt.py`, oder er
steht fest im Plan (`"takt": {"bpm": 100, "erster": 0.58}` für das Ukulele-Stück, die Erkennung misst nur
60 s und liegt dort um 0,1 BPM daneben).

```bash
# Musik nach reels/musik/ legen (nicht im Repository):
#   ikoliks-children-ukulele-upbeat-positive-pop-rock-622115.mp3 (Pixabay)
reels/rendern.sh                    # alle Pläne, oder: reels/rendern.sh 1-meintest-du
```

Reel 4 „Neu im Wörterbuch“ hat eine eigene Aufnahme im Hochformat (Gerät `hochkant`, 864×1080, die Seite
ordnet Wort und Bild untereinander an): `uv run --project docs/videos python docs/videos/aufnahme/video_neu.py`
→ `ausgabe/neu-im-woerterbuch/`. Der Plan nutzt dort `"ausschnitt": "ganz"`.

Ergebnis: `fertig/reels/<plan>.mp4` (mit Musik) und `<plan>-ohne-musik.mp4` (ohne Ton, für Musik aus
der Instagram-Bibliothek).

**Slides** (Karussell, 1080×1080): Texte in `remotion/src/Slides.tsx`, Bildschirmfotos aus
`slides/bilder.py`.

```bash
slides/rendern.sh                   # beide Sätze
slides/rendern.sh slide             # Vorstellung → fertig/slides/slide-1.png … slide-6.png
slides/rendern.sh neu               # Neu im Wörterbuch → fertig/slides/neu-1.png … neu-6.png
```

Abschlusskarte und letzte Slide nennen `bingenberger.github.io/gswb` und `@herrnfoerster`.
