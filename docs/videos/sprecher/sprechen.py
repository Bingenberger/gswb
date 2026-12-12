"""Sprechertexte eines Videos mit VoiceStudio vertonen (lokal, keine Cloud).

    uv run --project docs/videos python docs/videos/sprecher/sprechen.py grundschul-woerterbuch
    ... --nur intro,text          # nur diese Abschnitte neu

VoiceStudio muss laufen (App öffnen), die Stimme „Erklaerstimme abgen“ muss angelegt sein
(siehe abgen/docs/videos/sprecher/stimme.py; dieselbe Stimme wie in den abgen-Videos). Ergebnis: remotion/public/<name>/ton/<abschnitt>.wav, lautheitsnormalisiert
(−16 LUFS) und an den Rändern von Stille befreit. Bereits vorhandene Dateien bleiben stehen,
außer sie sind mit --nur genannt. Danach: node vorbereiten.mjs <name>.

Jeder Abschnitt wird geprüft: Störton statt Sprache (kaum Lücken) oder eine deutlich andere
Tonhöhe als die Referenzstimme (klingt nach einer anderen Sprecherin) → neu erzeugen.
"""

from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import subprocess
import tempfile
from pathlib import Path

import tonhoehe

HIER = Path(__file__).resolve().parent
CLI = os.environ.get("VOICESTUDIO_CLI", "voicestudio")
STIMME = "Erklaerstimme abgen"
GRUNDTON_DATEI = HIER / "referenz" / "grundton.json"

# Aussprachehilfen: nur für die Sprachausgabe, Untertitel behalten den Originaltext.
# Längere Muster zuerst.
AUSSPRACHE = {
    "florian@foerster.rocks": "florian at förster punkt rocks",
    "bingenberger.github.io/gswb": "bingenberger punkt github punkt io, Schrägstrich g s w b",
    "z. B.": "zum Beispiel",
    "FRESCH": "Fresch",
    "NRW": "N R W",
    "PC": "P C",
}

MIN_LUECKEN = 0.05
MAX_ABWEICHUNG = 0.12  # relativ zur Referenz-Tonhöhe
VERSUCHE = 3


def sprechtext(text: str) -> str:
    for alt in sorted(AUSSPRACHE, key=len, reverse=True):
        # Wörter nur als ganzes Wort ersetzen („PC“, nicht in „PCs“)
        muster = rf"(?<!\w){re.escape(alt)}(?!\w)" if alt[-1].isalnum() else re.escape(alt)
        text = re.sub(muster, AUSSPRACHE[alt], text)
    return text


def luecken_anteil(datei: Path) -> float:
    """Anteil der 20-ms-Fenster, die deutlich leiser sind als die lauten Stellen.

    Sprache hat zwischen Silben und Wörtern ständig leise Lücken (typisch 0,1–0,4). Verschluckt sich
    die Synthese und erzeugt einen Dauerton, gibt es kaum Lücken (gemessen: 0,02)."""
    roh = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(datei), "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    a = array.array("h", roh)
    n = 320
    db = [10 * math.log10(sum(x * x for x in a[i:i + n]) / n + 1e-9) for i in range(0, len(a) - n, n)]
    if not db:
        return 0.0
    oben = sorted(db)[int(len(db) * 0.95)]
    return sum(1 for d in db if d < oben - 25) / len(db)


def referenz_hz() -> float | None:
    if GRUNDTON_DATEI.exists():
        return json.loads(GRUNDTON_DATEI.read_text())["hz"]
    return None


def problem(ziel: Path, referenz: float | None) -> str | None:
    """Warum der Abschnitt neu muss – oder None, wenn er gut ist."""
    anteil = luecken_anteil(ziel)
    if anteil < MIN_LUECKEN:
        return f"klingt nach Störton (Lücken {anteil:.2f})"
    if referenz:
        try:
            hz = tonhoehe.grundton(ziel)
        except ValueError:
            return "Tonhöhe nicht messbar"
        if abs(hz - referenz) / referenz > MAX_ABWEICHUNG:
            return f"Tonhöhe {hz:.0f} Hz statt etwa {referenz:.0f} Hz – andere Stimme?"
    return None


def vertonen(text: str, ziel: Path, stimme: str, engine: str, referenz_hz: float | None) -> None:
    """Vertonen; bei Störton oder fremder Tonhöhe mit neuem Seed bis zu VERSUCHE-mal neu erzeugen."""
    # Erst geprüfte Tonspuren kommen unter den Zielnamen – sonst gälte eine verworfene oder
    # abgebrochene Datei beim nächsten Lauf als fertig.
    entwurf = ziel.with_name(f"{ziel.stem}.entwurf.wav")
    grund = None
    for versuch in range(1, VERSUCHE + 1):
        _vertonen(text, entwurf, stimme, engine, seed=versuch)
        grund = problem(entwurf, referenz_hz)
        if grund is None:
            os.replace(entwurf, ziel)
            return
        print(f"   ! {grund}, Versuch {versuch} von {VERSUCHE}", flush=True)
    verworfen = ziel.with_name(f"{ziel.stem}.verworfen.wav")
    os.replace(entwurf, verworfen)
    raise SystemExit(f"{ziel.name}: nach {VERSUCHE} Versuchen: {grund} – zum Anhören: {verworfen}")


def _vertonen(text: str, ziel: Path, stimme: str, engine: str, seed: int) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        roh = Path(tmp) / "roh.wav"
        subprocess.run([CLI, "speak", "--voice", stimme, "--engine", engine, "--language", "de",
                        "--seed", str(seed), "-o", str(roh), "--overwrite", sprechtext(text)],
                       check=True, timeout=900)
        stille_weg_und_normalisieren(roh, ziel)


def stille_weg_und_normalisieren(roh: Path, ziel: Path) -> None:
    """Stille vorn/hinten weg, Lautheit −16 LUFS, 48 kHz mono."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(roh), "-af",
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
                    "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-ac", "1", str(ziel)], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--stimme", default=STIMME)
    ap.add_argument("--nur", default="")
    # omnivoice-gguf (GPU) scheitert in VoiceStudio 0.5.10 an GLIBC 2.43 – daher die CPU-Engine
    ap.add_argument("--engine", default="omnivoice")
    args = ap.parse_args()

    referenz = referenz_hz()
    if referenz is None:
        print("Hinweis: keine Referenz-Tonhöhe (sprecher/referenz/grundton.json) – nur Störton-Prüfung")

    daten = json.loads((HIER / f"{args.name}.json").read_text())
    abschnitte = {"intro": daten["intro"], **daten["szenen"], **daten.get("grafiken", {}), "outro": daten["outro"]}
    nur = {n for n in args.nur.split(",") if n}
    ordner = HIER.parent / "remotion" / "public" / args.name / "ton"
    ordner.mkdir(parents=True, exist_ok=True)

    for aid, text in abschnitte.items():
        ziel = ordner / f"{aid}.wav"
        if (nur and aid not in nur) or (not nur and ziel.exists()):
            continue
        print(f"… {aid}: {text[:60]}", flush=True)
        vertonen(text, ziel, args.stimme, args.engine, referenz)
    print("Fertig. Jetzt: node vorbereiten.mjs", args.name)


if __name__ == "__main__":
    main()
