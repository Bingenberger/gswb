"""Uebernimmt freigegebene Korrekturvorschlaege fuer Rechtschreibkategorien und -strategien.

Eingabe ist die Pruef-Tabelle docs/pruefung/rechtschreibstrategien_vorschlaege.csv
(Semikolon-getrennt, UTF-8). Uebernommen werden nur Zeilen, in deren Spalte
"freigabe" ja / x / 1 steht. Die Spalten "kategorien_neu" (durch "; " getrennt)
und "strategie_neu" duerfen vorher von Hand angepasst werden.

    python3 scripts/apply_strategy_review.py --dry-run
    python3 scripts/apply_strategy_review.py
    python3 scripts/apply_strategy_review.py --alle-hoch   # alle Zeilen mit Prioritaet hoch, ohne Freigabespalte
    python3 scripts/apply_strategy_review.py --alle        # alle Zeilen (Gesamtfreigabe)

Danach: python3 scripts/import_words.py --rebuild
"""

import argparse
import csv
import json
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "scripts"))

from import_words import VALID_SPELLING_CATEGORIES  # noqa: E402

DEFAULT_CSV = ROOT_DIR / "docs" / "pruefung" / "rechtschreibstrategien_vorschlaege.csv"
IMPORT_DIR = ROOT_DIR / "data" / "import_words"
YES = {"ja", "x", "1", "yes", "j"}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--csv", default=str(DEFAULT_CSV))
    parser.add_argument("--import-dir", default=str(IMPORT_DIR))
    parser.add_argument("--dry-run", action="store_true", help="Nur anzeigen, nichts schreiben")
    parser.add_argument("--alle-hoch", action="store_true", help="Alle Zeilen mit Prioritaet 'hoch' uebernehmen")
    parser.add_argument("--alle", action="store_true", help="Alle Zeilen uebernehmen (Gesamtfreigabe)")
    args = parser.parse_args()

    import_dir = Path(args.import_dir)
    with open(args.csv, encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter=";"))

    applied, errors = 0, []
    for row in rows:
        approved = row.get("freigabe", "").strip().lower() in YES
        if not (approved or args.alle or (args.alle_hoch and row.get("prioritaet") == "hoch")):
            continue
        path = import_dir / row["datei"]
        if not path.exists():
            errors.append(f"{row['datei']}: Datei fehlt")
            continue
        categories = [c.strip() for c in row["kategorien_neu"].split(";") if c.strip()]
        invalid = [c for c in categories if c not in VALID_SPELLING_CATEGORIES]
        strategy = row["strategie_neu"].strip()
        if not categories or invalid or not strategy:
            errors.append(f"{row['datei']}: ungueltige Kategorien {invalid} oder leere Strategie")
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        if payload.get("rechtschreibkategorien") == categories and payload.get("rechtschreibstrategie") == strategy:
            continue
        payload["rechtschreibkategorien"] = categories
        payload["rechtschreibstrategie"] = strategy
        applied += 1
        print(f"{'(dry-run) ' if args.dry_run else ''}{row['datei']}: {', '.join(categories)}")
        if not args.dry_run:
            path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"\n{applied} Datei(en) {'wuerden geaendert' if args.dry_run else 'geaendert'}.")
    for error in errors:
        print(f"FEHLER {error}", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
