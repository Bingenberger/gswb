"""Mittlere Grundtonhöhe einer Sprachaufnahme – erkennt, ob ein Abschnitt nach einer anderen
Sprecherin klingt als die Referenz."""

from __future__ import annotations

import subprocess
from pathlib import Path

import numpy as np

RATE = 16000
FENSTER = int(0.04 * RATE)  # 40 ms
MIN_HZ, MAX_HZ = 70, 400


def _samples(datei: Path) -> np.ndarray:
    roh = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(datei), "-ac", "1", "-ar", str(RATE),
                          "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(roh, dtype=np.int16).astype(np.float64) / 32768


def grundton(datei: Path) -> float:
    """Median-F0 (Hz) der stimmhaften 40-ms-Fenster, per Autokorrelation (70–400 Hz)."""
    x = _samples(datei)
    lag_min, lag_max = RATE // MAX_HZ, RATE // MIN_HZ
    pegel = float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0
    werte = []
    for i in range(0, len(x) - FENSTER, FENSTER):
        f = x[i:i + FENSTER] - x[i:i + FENSTER].mean()
        energie = float(np.dot(f, f))
        # leise Fenster (Pausen, Atem) überspringen
        if energie < 1e-6 or np.sqrt(energie / FENSTER) < 0.5 * pegel:
            continue
        ak = np.correlate(f, f, "full")[FENSTER - 1:]
        lag = int(np.argmax(ak[lag_min:lag_max])) + lag_min
        if ak[lag] / energie < 0.5:  # nicht periodisch genug: stimmlos
            continue
        a, b, c = ak[lag - 1], ak[lag], ak[lag + 1]
        nenner = a - 2 * b + c
        versatz = (a - c) / (2 * nenner) if nenner else 0.0  # parabolische Verfeinerung
        werte.append(RATE / (lag + versatz))
    if len(werte) < 3:
        raise ValueError(f"{datei.name}: keine stimmhaften Stellen gefunden")
    return float(np.median(werte))
