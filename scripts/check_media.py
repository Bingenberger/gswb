#!/usr/bin/env python3
"""Prueft, welche Bild- und Audiodateien zu den Woertern fehlen (nur lesend).

Aufruf im Projektordner (z. B. auf dem Server):
    python scripts/check_media.py              # Zusammenfassung
    python scripts/check_media.py --liste      # zusaetzlich alle fehlenden Woerter
    python scripts/check_media.py --csv fehlende_medien.csv

Grundlage sind die JSON-Dateien in data/import_words (bild_datei, audio_datei).
"Verwaist" sind Dateien im Medienordner, zu denen kein Wort mehr gehoert,
z. B. nach dem Loeschen oder Umbenennen von Eintraegen.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS_DIR = ROOT / "data" / "import_words"
IMAGE_DIR = ROOT / "static" / "images"
AUDIO_DIR = ROOT / "static" / "audio"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--liste", action="store_true", help="fehlende und verwaiste Dateien einzeln ausgeben")
    parser.add_argument("--csv", help="fehlende Medien als CSV speichern")
    args = parser.parse_args()

    words = []
    for path in sorted(WORDS_DIR.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        words.append(
            {
                "datei": path.name,
                "lemma": payload.get("lemma", ""),
                "bild": (payload.get("bild_datei") or "").strip(),
                "audio": (payload.get("audio_datei") or "").strip(),
            }
        )

    rows = []
    for word in words:
        image_missing = not word["bild"] or not (IMAGE_DIR / word["bild"]).exists()
        audio_missing = not word["audio"] or not (AUDIO_DIR / word["audio"]).exists()
        if image_missing or audio_missing:
            rows.append({**word, "bild_fehlt": image_missing, "audio_fehlt": audio_missing})

    used_images = {w["bild"] for w in words if w["bild"]}
    used_audio = {w["audio"] for w in words if w["audio"]}
    orphan_images = sorted(
        p.name for p in IMAGE_DIR.glob("*") if p.is_file() and p.suffix in {".webp", ".jpg", ".png"} and p.name not in used_images
    ) if IMAGE_DIR.exists() else []
    orphan_audio = sorted(
        p.name for p in AUDIO_DIR.glob("*") if p.is_file() and p.suffix == ".mp3" and p.name not in used_audio
    ) if AUDIO_DIR.exists() else []

    missing_images = [r for r in rows if r["bild_fehlt"]]
    missing_audio = [r for r in rows if r["audio_fehlt"]]
    print(f"Woerter:                {len(words)}")
    print(f"ohne Bild:              {len(missing_images)}  (Ordner: {IMAGE_DIR})")
    print(f"ohne Audio:             {len(missing_audio)}  (Ordner: {AUDIO_DIR})")
    print(f"ohne Bild und Audio:    {sum(1 for r in rows if r['bild_fehlt'] and r['audio_fehlt'])}")
    print(f"verwaiste Bilder:       {len(orphan_images)}")
    print(f"verwaiste Audiodateien: {len(orphan_audio)}")

    if args.liste:
        print("\nOhne Bild:")
        for r in missing_images:
            print(f"  {r['lemma']}  ({r['bild'] or 'kein Dateiname'})")
        print("\nOhne Audio:")
        for r in missing_audio:
            print(f"  {r['lemma']}  ({r['audio'] or 'kein Dateiname'})")
        print("\nVerwaiste Bilder:")
        for name in orphan_images:
            print(f"  {name}")
        print("\nVerwaiste Audiodateien:")
        for name in orphan_audio:
            print(f"  {name}")

    if args.csv:
        with open(args.csv, "w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, delimiter=";")
            writer.writerow(["lemma", "json_datei", "bild_datei", "bild_fehlt", "audio_datei", "audio_fehlt"])
            for r in rows:
                writer.writerow([r["lemma"], r["datei"], r["bild"], "ja" if r["bild_fehlt"] else "", r["audio"], "ja" if r["audio_fehlt"] else ""])
        print(f"\nCSV gespeichert: {args.csv}")


if __name__ == "__main__":
    main()
