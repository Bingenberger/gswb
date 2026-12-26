"""Bilder im Dorfstil (eigene Zeichnungen aus ~/Gallerie) als Symbole der Offline-Fassung.

Jedes Wort mit einer Dorf-Zeichnung gleichen Namens bekommt diese statt des BildWort-Symbols; Wörter ohne
Dorf-Zeichnung behalten ihr BildWort-Symbol. Die Zeichnungen werden mit SVGO verkleinert, mit einer Nachkommastelle
(die Zeichenfläche ist 100 × 100, ganze Zahlen verziehen Augen und Schnäbel), und als dorf-<hash>.svg nach
data/offline/svg_min/ gelegt. Nicht mehr benutzte Dateien in svg_min werden entfernt.

    python3 scripts/offline/dorf_symbols.py
    python3 scripts/offline/dorf_symbols.py --gallerie ~/Gallerie --nur-zaehlen
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GALLERIE = Path.home() / "Gallerie"
# Reihenfolge: erste Zeichnung im Dorfstil (Satz 3), dann neue Begriffe (Satz 10, erste von fünf)
ORDNER = ("satz3/svg", "satz10/svg/1")
GRUPPE = 400


def dorf_index(ordner: list[Path]) -> dict[str, Path]:
    """Begriff (Dateiname ohne .svg, Groß-/Kleinschreibung genau) -> Datei; der erste Ordner gewinnt."""
    index: dict[str, Path] = {}
    for verzeichnis in ordner:
        for pfad in sorted(Path(verzeichnis).glob("*.svg")):
            index.setdefault(pfad.stem, pfad)
    return index


def datei_name(pfad: Path) -> str:
    return "dorf-" + hashlib.sha1(pfad.read_bytes()).hexdigest()[:16] + ".svg"


def ersatz_namen(eintrag: dict) -> list[str]:
    """Weitere Namen, unter denen die Gallerie ein Wort zeichnen kann: die Mehrzahl eines Nomens."""
    if eintrag.get("wortart") != "Nomen":
        return []
    plural = str((eintrag.get("grammatische_formen") or {}).get("plural", "")).split(" ")[-1].strip()
    return [plural] if plural and plural not in {"–", "-", eintrag.get("lemma")} else []


def assign_dorf(lemmata, index: dict[str, Path], symbols: dict,
                ersatz: dict[str, list[str]] | None = None) -> tuple[dict, dict[str, Path]]:
    """Neue Zuordnung Lemma -> Symbol und die zu verkleinernden Dorf-Dateien (Zielname -> Quelle).

    Hat die Gallerie keine Zeichnung zum Lemma, wird eine unter einem Ersatznamen (Mehrzahl) genommen.
    """
    neu, dateien = {}, {}
    ersatz = ersatz or {}
    for lemma in lemmata:
        quelle = index.get(lemma)
        for name in ersatz.get(lemma, []):
            if quelle is None:
                quelle = index.get(name)
        if quelle is not None:
            name = datei_name(quelle)
            neu[lemma] = {"svg": name, "quelle": "dorf"}
            dateien[name] = quelle
        elif lemma in symbols:
            neu[lemma] = symbols[lemma]
    return neu, dateien


def count(neu: dict) -> tuple[int, int]:
    """(Wörter im Dorfstil, Wörter mit BildWort-Symbol); null heißt „geprüft, kein Symbol“."""
    dorf = sum(1 for s in neu.values() if s and s.get("quelle") == "dorf")
    return dorf, sum(1 for s in neu.values() if s) - dorf


def verkleinern(dateien: dict[str, Path], ziel: Path) -> int:
    """SVGO mit einer Nachkommastelle; bricht SVGO an einer Datei ab, wird die Gruppe einzeln verkleinert und die
    störrische Datei unverändert übernommen. Gibt die Zahl der unverändert übernommenen Dateien zurück."""
    npx = shutil.which("npx")
    if not npx:
        raise SystemExit("npx fehlt: SVGO wird zum Verkleinern gebraucht")
    ziel.mkdir(parents=True, exist_ok=True)
    offen = [(n, q) for n, q in dateien.items() if not (ziel / n).exists()]
    unveraendert = 0

    def svgo(quelle_dir: Path) -> bool:
        lauf = subprocess.run([npx, "--yes", "svgo@3", "-q", "-f", str(quelle_dir), "-o", str(ziel), "--multipass",
                               "--precision=1"], capture_output=True)
        return lauf.returncode == 0

    for start in range(0, len(offen), GRUPPE):
        gruppe = offen[start:start + GRUPPE]
        with tempfile.TemporaryDirectory() as tmp:
            for name, quelle in gruppe:
                shutil.copy(quelle, Path(tmp) / name)
            if svgo(Path(tmp)):
                continue
            for name, quelle in gruppe:
                if (ziel / name).exists():
                    continue
                with tempfile.TemporaryDirectory() as einzeln:
                    shutil.copy(quelle, Path(einzeln) / name)
                    if not svgo(Path(einzeln)):
                        shutil.copy(quelle, ziel / name)
                        unveraendert += 1
        print(f"verkleinert: {min(start + GRUPPE, len(offen))}/{len(offen)}")
    return unveraendert


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gallerie", type=Path, default=GALLERIE)
    parser.add_argument("--words-dir", type=Path, default=ROOT / "data" / "import_words")
    parser.add_argument("--symbols", type=Path, default=ROOT / "data" / "offline" / "symbols.json")
    parser.add_argument("--svg-min", type=Path, default=ROOT / "data" / "offline" / "svg_min")
    parser.add_argument("--nur-zaehlen", action="store_true", help="nichts schreiben, nur zählen")
    args = parser.parse_args(argv)

    eintraege = [json.loads(p.read_text(encoding="utf-8")) for p in args.words_dir.glob("*.json")]
    lemmata = sorted(e["lemma"] for e in eintraege)
    ersatz = {e["lemma"]: ersatz_namen(e) for e in eintraege}
    symbols = json.loads(args.symbols.read_text(encoding="utf-8"))
    index = dorf_index([args.gallerie / o for o in ORDNER])
    neu, dateien = assign_dorf(lemmata, index, symbols, ersatz)
    dorf, bildwort = count(neu)
    print(f"{len(lemmata)} Wörter: {dorf} im Dorfstil, {bildwort} BildWort, {len(lemmata) - dorf - bildwort} ohne Bild")
    if args.nur_zaehlen:
        return 0

    unveraendert = verkleinern(dateien, args.svg_min)
    benutzt = {s["svg"] for s in neu.values() if s}
    entfernt = 0
    for pfad in args.svg_min.glob("*.svg"):
        if pfad.name not in benutzt:
            pfad.unlink()
            entfernt += 1
    args.symbols.write_text(json.dumps(dict(sorted(neu.items())), ensure_ascii=False, indent=1) + "\n",
                            encoding="utf-8")
    print(f"svg_min: {len(benutzt)} Dateien, {entfernt} entfernt, {unveraendert} ohne SVGO übernommen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
