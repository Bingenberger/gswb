"""Töne der Serverfassung neu erzeugen: jedes Wort einmal gesprochen (Chatterbox, Stimmvorbild der Schule).

Nutzt das Werkzeug aus dem Rechtschreib-Repo (`../rechtschreibung/werkzeuge/ton_chatterbox.py`) mit der
Chatterbox-Umgebung des Lese-Repos. Jede Datei wird dort mit Whisper gegen den Text geprüft und bei Abweichung
bis zu dreimal neu erzeugt. Etwa 18–20 s pro Ton auf dem Prozessor, alle 11.547 Wörter rund 2½ Tage.

Arbeitet in Teilen (--teil Wörter je Lauf). Bereits erzeugte Töne (WAV vorhanden) werden übersprungen, ein
Abbruch kostet also höchstens den Ton, der gerade läuft: einfach neu starten. Ergebnis (nicht im Git):

    data/ton/wav/<Name>.wav        Rohfassung, Name wie audio_datei des Worts (Hund, arm-Adjektiv)
    data/ton/mp3/<audio_datei>     fertige Datei für static/audio/
    data/ton/ergebnis/teil-*.json  was Whisper gehört hat, Ähnlichkeit 0–1, Versuche
    data/ton/hoerpruefung.tsv      unsichere Töne (Ähnlichkeit unter 0,85) zum Nachhören

Wörter in data/aussprache.tsv (wort TAB sprechen als) werden in der dort angegebenen Lautschrift gesprochen, z. B.
„GPS“ als „Ge, Pe, Es“; die Schreibweise im Wörterbuch bleibt.

Start (Notebook nicht in den Ruhezustand gehen lassen):

    systemd-inhibit --what=idle:sleep python3 scripts/ton_erzeugen.py
    python3 scripts/ton_erzeugen.py --nur-liste      # nur zählen und Dauer schätzen

Die fertigen MP3s werden NICHT automatisch nach static/audio kopiert: erst nachhören, dann übernehmen.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RS = ROOT.parent / "rechtschreibung"
CHATTERBOX_PY = ROOT.parent / "lesen" / "werkzeuge" / ".cache" / "chatterbox" / "bin" / "python"
SEKUNDEN_PRO_TON = 19
GRENZE = 0.85
AUSSPRACHE = ROOT / "data/aussprache.tsv"


def sprechtext(word):
    """Was gesprochen wird: das Lemma; bei „Lehrerin / der Lehrer“ nur der erste Teil, ohne Artikel und Auszeichnung."""
    text = str(word.get("lemma", "")).split(" / ")[0].replace("*", "").strip()
    parts = text.split()
    if len(parts) > 1 and parts[0] in {"der", "die", "das"}:
        text = " ".join(parts[1:])
    return text


def mp3_name(word):
    """audio_datei des Worts; ein „/“ (alte Einträge wie „Lehrerin / der Lehrer“) wird zu „-“, sonst entstünde ein Ordner."""
    return (word.get("audio_datei") or f"{word['lemma']}.mp3").replace("/", "-")


def wav_name(word):
    return mp3_name(word)[:-len(".mp3")] + ".wav"


def aussprache(tsv):
    """Lautschrift-Liste (wort TAB sprechen als, mit Kopfzeile): {lemma: Text, den Chatterbox sprechen soll}.
    Fehlt die Datei, gibt es keine Ersetzungen."""
    if not Path(tsv).exists():
        return {}
    zeilen = Path(tsv).read_text(encoding="utf-8").splitlines()[1:]
    return dict(z.split("\t", 1) for z in zeilen if "\t" in z)


def auftraege(words_dir, wav_dir, sprechen=None):
    """Aufträge für alle Wörter ohne fertige WAV, sortiert nach Lemma; sprechen: Lautschrift statt Lemma."""
    sprechen = sprechen or {}
    words = [json.loads(p.read_text(encoding="utf-8")) for p in Path(words_dir).glob("*.json")]
    result = []
    for word in sorted(words, key=lambda w: w["lemma"]):
        target = Path(wav_dir) / wav_name(word)
        if target.exists():
            continue
        result.append({"key": "w:" + word["lemma"], "text": sprechen.get(word["lemma"], sprechtext(word)), "wav": str(target), "versatz": 0,
                       "mp3": mp3_name(word)})
    return result


def zu_mp3(wav, mp3):
    mp3.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-ac", "1", "-codec:a", "libmp3lame",
                    "-qscale:a", "4", str(mp3)], check=True)


def hoerpruefung(ergebnis_dir, out):
    rows = []
    for path in sorted(Path(ergebnis_dir).glob("teil-*.json")):
        for key, value in json.loads(path.read_text(encoding="utf-8")).items():
            if "fehler" in value or value.get("passt", 0) < GRENZE:
                rows.append((value.get("passt", 0), key[2:], value.get("gehoert", value.get("fehler", ""))))
    out.write_text("passt\twort\tgehoert\n" + "".join(f"{p}\t{w}\t{g}\n" for p, w, g in sorted(rows)), encoding="utf-8")
    return len(rows)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--words", default=str(ROOT / "data/import_words"))
    parser.add_argument("--out", default=str(ROOT / "data/ton"))
    parser.add_argument("--teil", type=int, default=200, help="Wörter je Lauf")
    parser.add_argument("--nur-liste", action="store_true")
    parser.add_argument("--aussprache", default=str(AUSSPRACHE), help="Lautschrift-Liste (wort TAB sprechen als)")
    args = parser.parse_args()

    out = Path(args.out)
    wav_dir, mp3_dir, erg_dir = out / "wav", out / "mp3", out / "ergebnis"
    for folder in (wav_dir, mp3_dir, erg_dir):
        folder.mkdir(parents=True, exist_ok=True)
    todo = auftraege(args.words, wav_dir, aussprache(args.aussprache))
    stunden = len(todo) * SEKUNDEN_PRO_TON / 3600
    print(f"{len(todo)} Töne offen, geschätzt {stunden:.0f} Stunden", flush=True)
    if args.nur_liste or not todo:
        return
    if not CHATTERBOX_PY.exists() or not (RS / "werkzeuge" / "ton_chatterbox.py").exists():
        raise SystemExit(f"Chatterbox-Umgebung fehlt: {CHATTERBOX_PY} bzw. {RS}/werkzeuge/ton_chatterbox.py")

    start = time.time()
    for index in range(0, len(todo), args.teil):
        teil = todo[index:index + args.teil]
        nummer = len(list(erg_dir.glob("teil-*.json"))) + 1
        auftrag = erg_dir / f"auftrag-{nummer:03}.json"
        auftrag.write_text(json.dumps(teil, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"Teil {nummer}: {len(teil)} Wörter ab „{teil[0]['text']}“", flush=True)
        subprocess.run([str(CHATTERBOX_PY), "werkzeuge/ton_chatterbox.py", str(auftrag), str(erg_dir / f"teil-{nummer:03}.json")],
                       cwd=RS, check=False)
        for item in teil:
            wav = Path(item["wav"])
            if wav.exists():
                zu_mp3(wav, mp3_dir / item["mp3"])
        fertig = index + len(teil)
        rest = (time.time() - start) / fertig * (len(todo) - fertig) / 3600
        print(f"{fertig}/{len(todo)} fertig, noch etwa {rest:.1f} Stunden", flush=True)
    unsicher = hoerpruefung(erg_dir, out / "hoerpruefung.tsv")
    print(f"Fertig. {unsicher} unsichere Töne in {out / 'hoerpruefung.tsv'}")


if __name__ == "__main__":
    sys.exit(main())
