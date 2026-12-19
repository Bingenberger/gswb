"""Bereinigt die Wort-JSON-Dateien in data/import_words/ technisch.

Siehe grundschul_woerterbuch/word_cleaning.py fuer die Regeln.

    python3 scripts/clean_word_json.py --dry-run     # nur anzeigen
    python3 scripts/clean_word_json.py               # Dateien schreiben
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from grundschul_woerterbuch.word_cleaning import clean_payload, normalize_for_compare  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--import-dir", default=str(ROOT_DIR / "data" / "import_words"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verbose", "-v", action="store_true", help="Jede Aenderung einzeln ausgeben")
    args = parser.parse_args()

    paths = sorted(Path(args.import_dir).glob("*.json"))
    payloads = {path: json.loads(path.read_text(encoding="utf-8")) for path in paths}
    known = {normalize_for_compare(p.get("lemma", "")) for p in payloads.values()}
    # Exakte Lemmata aus allen Wortordnern, damit Verweise auf gleich geschriebene Woerter
    # (Deutsch -> deutsch) nicht als Selbstbezug geloescht werden.
    exact = {p.get("lemma") for p in payloads.values()}
    for folder in (ROOT_DIR / "data" / "import_words", ROOT_DIR / "data" / "import_words_bildwort"):
        for other in folder.glob("*.json"):
            try:
                exact.add(json.loads(other.read_text(encoding="utf-8")).get("lemma"))
            except json.JSONDecodeError:
                pass

    summary, changed_files = Counter(), 0
    for path, payload in payloads.items():
        cleaned, changes = clean_payload(payload, known_lemmas=known, known_exact_lemmas=exact)
        if not changes:
            continue
        changed_files += 1
        for change in changes:
            summary[change.split("'")[0].split("(")[0].strip()] += 1
            if args.verbose:
                print(f"{path.name}: {change}")
        if not args.dry_run:
            path.write_text(json.dumps(cleaned, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{changed_files} Datei(en) {'wuerden geaendert' if args.dry_run else 'geaendert'}.")
    for label, count in summary.most_common():
        print(f"{count:6d}  {label}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
