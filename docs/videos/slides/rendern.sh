#!/usr/bin/env bash
# Instagram-Slides (1080×1080) rendern: erst Bildschirmfotos, dann je Slide ein PNG in fertig/slides/.
#   slides/rendern.sh            # alle Sätze
#   slides/rendern.sh neu        # nur „Neu im Wörterbuch“
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
VIDEOS="$(dirname "$HIER")"
ZIEL="$VIDEOS/fertig/slides"
mkdir -p "$ZIEL"
uv run --project "$VIDEOS" python "$HIER/bilder.py"
cp "$VIDEOS/../../scripts/offline/pwa/icon-512.png" "$VIDEOS/remotion/public/icon-512.png"
cd "$VIDEOS/remotion"
# Sätze: „slide“ (Vorstellung, slide-1 …) und „neu“ (neu-1 …); ohne Angabe alle
saetze=("$@")
[ ${#saetze[@]} -eq 0 ] && saetze=(slide neu)
for satz in "${saetze[@]}"; do
  for id in $(npx remotion compositions src/index.ts --quiet 2>/dev/null | tr ' ' '\n' | grep -E "^${satz}-[0-9]+$" | sort -t- -k2 -n); do
    npx remotion still src/index.ts "$id" "$ZIEL/$id.png" --log=error
    echo "fertig: $ZIEL/$id.png"
  done
done
