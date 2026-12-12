#!/usr/bin/env bash
# Instagram-Slides (1080×1080) rendern: erst Bildschirmfotos, dann je Slide ein PNG in fertig/slides/.
#   slides/rendern.sh
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
VIDEOS="$(dirname "$HIER")"
ZIEL="$VIDEOS/fertig/slides"
mkdir -p "$ZIEL"
uv run --project "$VIDEOS" python "$HIER/bilder.py"
cp "$VIDEOS/../../scripts/offline/pwa/icon-512.png" "$VIDEOS/remotion/public/icon-512.png"
cd "$VIDEOS/remotion"
anzahl=$(grep -c '{ art: "' src/Slides.tsx)
for i in $(seq 1 "$anzahl"); do
  npx remotion still src/index.ts "slide-$i" "$ZIEL/slide-$i.png" --log=error
  echo "fertig: $ZIEL/slide-$i.png"
done
