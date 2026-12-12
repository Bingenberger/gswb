"""Ordnet Woertern Symbole von symbole.urff.app (CC BY 4.0) zu und laedt die SVGs.

Nur exakte Treffer (Beschriftung == Lemma) werden uebernommen. Ergebnis:
data/offline/symbols.json (Lemma -> id, svg-Datei) und ein SVG-Cache
(standardmaessig data/offline/svg, nicht im Git). Bereits geladene Woerter
werden uebersprungen, das Skript kann also jederzeit neu gestartet werden.
"""
import argparse
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
API = "https://symbole.urff.app/api/v1/search?q="
HEADERS = {"User-Agent": "grundschul-woerterbuch-offline-build"}


def get(url, binary=False):
    request = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read()
                return data if binary else json.loads(data)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def norm(text):
    return " ".join(text.strip().lower().split())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--words", default=str(ROOT / "data/import_words"))
    parser.add_argument("--out", default=str(ROOT / "data/offline/symbols.json"))
    parser.add_argument("--svg-dir", default=str(ROOT / "data/offline/svg"))
    parser.add_argument("--delay", type=float, default=0.25)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()

    out = Path(args.out)
    svg_dir = Path(args.svg_dir)
    svg_dir.mkdir(parents=True, exist_ok=True)
    mapping = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    lemmas = sorted({json.loads(p.read_text(encoding="utf-8"))["lemma"] for p in Path(args.words).glob("*.json")})
    todo = [lemma for lemma in lemmas if lemma not in mapping]
    print(f"{len(lemmas)} Wörter, {len(todo)} noch offen", flush=True)
    def lookup(lemma):
        items = get(API + urllib.parse.quote(lemma)).get("items", [])
        hit = next((i for i in items if norm(i.get("label", "")) == norm(lemma) and i.get("svgUrl")), None)
        if not hit or hit.get("license") != "CC-BY-4.0":
            return None
        name = hashlib.sha1(hit["svgUrl"].encode()).hexdigest()[:16] + ".svg"
        if not (svg_dir / name).exists():
            (svg_dir / name).write_bytes(get(hit["svgUrl"], binary=True))
        time.sleep(args.delay)
        return {"id": hit["id"], "svg": name}

    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {pool.submit(lookup, lemma): lemma for lemma in todo}
        for index, future in enumerate(as_completed(futures), 1):
            lemma = futures[future]
            try:
                mapping[lemma] = future.result()
            except Exception as error:
                print(f"Fehler bei {lemma}: {error}", file=sys.stderr, flush=True)
            if index % 100 == 0:
                out.write_text(json.dumps(mapping, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
                print(f"{index}/{len(todo)} – Treffer bisher: {sum(1 for v in mapping.values() if v)}", flush=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(mapping, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    print(f"Fertig: {sum(1 for v in mapping.values() if v)} von {len(mapping)} Wörtern mit Symbol")


if __name__ == "__main__":
    main()
