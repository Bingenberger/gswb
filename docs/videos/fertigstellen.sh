#!/usr/bin/env bash
# Vertont (fehlende Tonspuren), plant und rendert Videos nacheinander.
#
#   docs/videos/fertigstellen.sh grundschul-woerterbuch
#
# Voraussetzung: Aufnahme liegt in ausgabe/<name>/ (Skripte in aufnahme/), VoiceStudio-App ist offen
# und die Stimme „Erklaerstimme abgen“ ist angelegt (wie in abgen).
# Bricht beim ersten Fehler ab; schon fertige Tonspuren werden beim nächsten Aufruf nicht neu erzeugt.
set -euo pipefail
cd "$(dirname "$0")"
CLI="${VOICESTUDIO_CLI:-voicestudio}"

if ! "$CLI" status 2>&1 | grep -q "is running"; then
  echo "VoiceStudio läuft nicht – bitte die App öffnen." >&2
  exit 1
fi

for name in "$@"; do
  echo "=== $name: Ton"
  uv run --project . python sprecher/sprechen.py "$name"
  echo "=== $name: Zeitplan und Untertitel"
  (cd remotion && node vorbereiten.mjs "$name")
  echo "=== $name: Rendern"
  (cd remotion && npx remotion render src/index.ts "video-$name" "../fertig/$name.mp4" --log=error)
  echo "=== $name: fertig → fertig/$name.mp4, fertig/$name.vtt, fertig/$name-kapitel.txt"
done
