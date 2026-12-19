"""Ordnet den BildWort-Einträgen ihr Symbol über die bildwort_id zu und lädt die SVGs.

Anders als fetch_symbols.py (Suche nach der Beschriftung) nimmt dieses Skript genau
das Bild, das in BildWort für die Bedeutung gewählt wurde: Spalte `id` der CSV ist
die `bildwort_id` im Wort-JSON, Spalte `svgUrl` die Datei. Nur CC-BY-4.0.
Aeltere Eintraege ohne bildwort_id bekommen ein Bild, wenn ihr Lemma genau einmal
als Stichwort in der CSV steht (bei mehreren Bedeutungen bleibt es offen).
Ergebnis wie bei fetch_symbols.py: data/offline/symbols.json (Lemma -> id, svg) und
SVG-Cache data/offline/svg (nicht im Git). Vorhandene Treffer bleiben, bereits
geladene Dateien werden nicht erneut geladen.

    python3 scripts/offline/fetch_bildwort_symbols.py --csv data/bildwort/BildWort_Grundschulwoerterbuch_bereinigt.csv
"""
import argparse
import csv
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEADERS = {"User-Agent": "grundschul-woerterbuch-offline-build"}


def load_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        return {row["id"]: row for row in csv.DictReader(handle, delimiter=";") if row.get("id")}


def http_download(url, path, delay=0.2):
    request = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                path.write_bytes(response.read())
            time.sleep(delay)
            return
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def svg_name(url):
    return hashlib.sha1(url.encode()).hexdigest()[:16] + ".svg"


def assign(mapping, rows, words_dir, svg_dir, download=http_download, log=lambda message: None):
    """Ergänzt mapping (Lemma -> {id, svg} oder None) um die BildWort-Symbole und gibt es zurück."""
    svg_dir = Path(svg_dir)
    svg_dir.mkdir(parents=True, exist_ok=True)
    # Aeltere Eintraege ohne bildwort_id: nur ein Stichwort mit genau einer Bedeutung in der CSV
    by_keyword = {}
    for row_id, row in rows.items():
        by_keyword.setdefault((row.get("Stichwort") or "").strip(), []).append(row_id)
    for path in sorted(Path(words_dir).glob("*.json")):
        word = json.loads(path.read_text(encoding="utf-8"))
        lemma, bildwort_id = word.get("lemma"), word.get("bildwort_id")
        if not bildwort_id and len(by_keyword.get(lemma, [])) == 1:
            bildwort_id = by_keyword[lemma][0]
        if not bildwort_id or mapping.get(lemma):
            continue
        row = rows.get(bildwort_id)
        if not row or not row.get("svgUrl") or row.get("license") != "CC-BY-4.0":
            continue
        name = svg_name(row["svgUrl"])
        target = svg_dir / name
        if not target.exists():
            try:
                download(row["svgUrl"], target)
            except Exception as error:  # einzelne Fehler nicht den ganzen Lauf abbrechen lassen
                log(f"Fehler bei {lemma}: {error}")
                continue
        mapping[lemma] = {"id": bildwort_id, "svg": name}
    return mapping


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True)
    parser.add_argument("--words", default=str(ROOT / "data/import_words"))
    parser.add_argument("--out", default=str(ROOT / "data/offline/symbols.json"))
    parser.add_argument("--svg-dir", default=str(ROOT / "data/offline/svg"))
    args = parser.parse_args()

    out = Path(args.out)
    mapping = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    before = sum(1 for value in mapping.values() if value)
    assign(mapping, load_csv(args.csv), args.words, args.svg_dir,
           log=lambda message: print(message, file=sys.stderr, flush=True))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(mapping, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Fertig: {sum(1 for v in mapping.values() if v)} Wörter mit Symbol (vorher {before})")


if __name__ == "__main__":
    main()
