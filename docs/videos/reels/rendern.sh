#!/usr/bin/env bash
# Reels vorbereiten und rendern: je <name>.mp4 (mit Musik) und <name>-ohne-musik.mp4 (ohne Ton)
# in docs/videos/fertig/reels/.
#   reels/rendern.sh 1-meintest-du 2-ein-wort-alles-drin
#   reels/rendern.sh            # alle Pläne in reels/plaene/
set -euo pipefail
HIER="$(cd "$(dirname "$0")" && pwd)"
VIDEOS="$(dirname "$HIER")"
ZIEL="$VIDEOS/fertig/reels"
mkdir -p "$ZIEL"
namen=("$@")
if [ ${#namen[@]} -eq 0 ]; then
  for p in "$HIER"/plaene/*.json; do namen+=("$(basename "$p" .json)"); done
fi
for n in "${namen[@]}"; do node "$HIER/vorbereiten.mjs" "$n"; done
cd "$VIDEOS/remotion"
for n in "${namen[@]}"; do
  npx remotion render src/index.ts "reel-$n" "$ZIEL/$n.mp4" --log=error
  npx remotion render src/index.ts "reel-$n-ohne-musik" "$ZIEL/$n-ohne-musik.mp4" --muted --log=error
  if [ -n "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$ZIEL/$n-ohne-musik.mp4")" ]; then
    echo "FEHLER: $n-ohne-musik.mp4 hat eine Tonspur" >&2; exit 1
  fi
  echo "fertig: $ZIEL/$n.mp4 und $n-ohne-musik.mp4"
done
