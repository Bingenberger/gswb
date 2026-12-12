"""Tempo und erster Schlag eines Musikstücks, damit Reel-Schnitte auf den Takt fallen.

Aufruf: python reels/takt.py <datei>  → {"bpm": …, "erster": …}
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 11025
HOP = 128  # ≈ 11,6 ms je Wert
FENSTER = 1024
BPM_MIN, BPM_MAX = 70, 160
RUECKFALL = {"bpm": 120.0, "erster": 0.0}
# Ein Takt gilt als deutlich, wenn die Spitze stark gegenüber Lag 0 (kein Rauschen) und gegenüber
# den übrigen Lags (kein gleichmäßiger Klangteppich) ist.
MIN_ZU_NULL = 0.3
MIN_ZU_MEDIAN = 4.0


def _lesen(datei: Path, sekunden: float = 60) -> np.ndarray:
    roh = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(datei), "-t", str(sekunden),
                          "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(roh, dtype=np.float32)


def _huellkurve(ton: np.ndarray) -> np.ndarray:
    """Spektralfluss: wie stark das Spektrum von Fenster zu Fenster ansteigt."""
    n = (len(ton) - FENSTER) // HOP
    if n < 2:
        return np.zeros(0)
    fenster = np.hanning(FENSTER)
    spektrum = np.abs(np.fft.rfft(
        np.stack([ton[i * HOP:i * HOP + FENSTER] * fenster for i in range(n)]), axis=1))
    fluss = np.maximum(np.diff(np.log1p(100 * spektrum), axis=0), 0).sum(axis=1)
    return fluss - fluss.mean()


def takt(datei: Path) -> dict:
    kurve = _huellkurve(_lesen(datei))
    if len(kurve) < 4 * RATE // HOP or not np.any(kurve):
        return dict(RUECKFALL)
    ak = np.correlate(kurve, kurve, mode="full")[len(kurve) - 1:]
    proS = RATE / HOP
    lag_min, lag_max = int(proS * 60 / BPM_MAX), int(proS * 60 / BPM_MIN) + 1
    lag = lag_min + int(np.argmax(ak[lag_min:lag_max]))
    bereich = ak[lag_min:lag_max]
    if ak[lag] / ak[0] < MIN_ZU_NULL or ak[lag] / np.median(np.abs(bereich)) < MIN_ZU_MEDIAN:
        return dict(RUECKFALL)
    # Parabel durch die Spitze für ein genaueres Tempo
    a, b, c = ak[lag - 1], ak[lag], ak[lag + 1]
    feiner = lag + 0.5 * (a - c) / (a - 2 * b + c) if (a - 2 * b + c) else lag
    periode = feiner / proS
    # Phase: Versatz, bei dem die Anstiege auf dem Schlagraster am stärksten sind
    schritte = int(round(periode * proS))
    anzahl = int((len(kurve) - schritte) / (periode * proS))
    staerke = [sum(kurve[min(len(kurve) - 1, int(round(p + k * periode * proS)))] for k in range(anzahl))
               for p in range(schritte)]
    # Wert i vergleicht die Fenster i und i+1; ein Anschlag zeigt sich, sobald er ins Ende von
    # Fenster i+1 rutscht, also bei (i+1)·HOP + FENSTER
    erster = ((int(np.argmax(staerke)) + 1) * HOP + FENSTER) / RATE
    erster = erster % periode
    return {"bpm": round(float(60 / periode), 2), "erster": round(float(erster), 3)}


if __name__ == "__main__":
    print(json.dumps(takt(Path(sys.argv[1]))))
