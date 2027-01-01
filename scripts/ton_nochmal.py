"""Für alle in der Hörprüfung mit „neu“ markierten Wörter zwei neue Fassungen erzeugen:

    A  wie ton_erzeugen.py, aber mit anderem Startwert (versatz 1)
    B  im Trägersatz gesprochen und herausgeschnitten (ton_satz.py)

Ergebnis in data/ton/neu/{a,b}/ (WAV, MP3, ergebnis.json). Die bisherigen Töne bleiben unverändert; welche Fassung
gilt, wird danach mit scripts/ton_pruefen.py --neu ausgewählt. Bereits erzeugte Fassungen werden übersprungen.

    systemd-inhibit --what=idle:sleep python3 scripts/ton_nochmal.py
    python3 scripts/ton_nochmal.py --aussprache data/ton/aussprache.tsv --ordner neu2   # mit Lautschrift
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ton_erzeugen import CHATTERBOX_PY, RS, ROOT, mp3_name, sprechtext, wav_name, zu_mp3  # noqa: E402

TON = ROOT / "data/ton"


def neu_woerter(entscheidungen, words_dir):
    d = json.loads(Path(entscheidungen).read_text(encoding="utf-8"))
    gesucht = {k for k, v in d.items() if v == "neu"}
    words = [json.loads(p.read_text(encoding="utf-8")) for p in Path(words_dir).glob("*.json")]
    return sorted((w for w in words if w["lemma"] in gesucht), key=lambda w: w["lemma"])


def aussprache(tsv):
    """Lautschrift-Liste (wort TAB sprechen als, mit Kopfzeile): {lemma: Text, den Chatterbox sprechen soll}."""
    zeilen = Path(tsv).read_text(encoding="utf-8").splitlines()[1:]
    return dict(z.split("\t", 1) for z in zeilen if "\t" in z)


def auftraege(words, ziel, versatz, sprechen=None):
    sprechen = sprechen or {}
    return [{"key": "w:" + w["lemma"], "text": sprechen.get(w["lemma"], sprechtext(w)), "wav": str(Path(ziel) / wav_name(w)), "versatz": versatz,
             "mp3": mp3_name(w)} for w in words if not (Path(ziel) / wav_name(w)).exists()]


def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--aussprache", help="Lautschrift-Liste (TSV): nur diese Wörter, so gesprochen")
    parser.add_argument("--ordner", default="neu", help="Unterordner von data/ton für die Fassungen")
    args = parser.parse_args()
    sprechen = aussprache(args.aussprache) if args.aussprache else {}
    if sprechen:
        alle = [json.loads(p.read_text(encoding="utf-8")) for p in (ROOT / "data/import_words").glob("*.json")]
        words = sorted((w for w in alle if w["lemma"] in sprechen), key=lambda w: w["lemma"])
    else:
        words = neu_woerter(TON / "entscheidungen.json", ROOT / "data/import_words")
    print(f"{len(words)} Wörter neu", flush=True)
    for name, befehl, versatz in (("a", [str(CHATTERBOX_PY), "werkzeuge/ton_chatterbox.py"], 1),
                                  ("b", [str(CHATTERBOX_PY), str(ROOT / "scripts/ton_satz.py")], 0)):
        ziel = TON / args.ordner / name
        ziel.mkdir(parents=True, exist_ok=True)
        todo = auftraege(words, ziel, versatz, sprechen)
        print(f"Fassung {name.upper()}: {len(todo)} offen", flush=True)
        if todo:
            auftrag = ziel / "auftrag.json"
            auftrag.write_text(json.dumps(todo, ensure_ascii=False, indent=1), encoding="utf-8")
            erg = ziel / ("ergebnis-%d.json" % len(list(ziel.glob("ergebnis-*.json"))))
            subprocess.run(befehl + [str(auftrag), str(erg)], cwd=RS, check=False)
        for w in words:
            wav = ziel / wav_name(w)
            if wav.exists() and not (ziel / mp3_name(w)).exists():
                zu_mp3(wav, ziel / mp3_name(w))
    print("Fertig.", flush=True)


if __name__ == "__main__":
    main()
