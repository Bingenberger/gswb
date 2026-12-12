import subprocess
import sys
from pathlib import Path

import pytest

VIDEOS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VIDEOS / "sprecher"))
sys.path.insert(0, str(VIDEOS / "aufnahme"))
sys.path.insert(0, str(VIDEOS / "reels"))


def ton(ziel: Path, ausdruck: str, sekunden: float = 2.0) -> Path:
    """Testton mit ffmpeg (aevalsrc-Ausdruck), 48 kHz mono."""
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"aevalsrc={ausdruck}:s=48000:d={sekunden}", "-ac", "1", str(ziel)], check=True)
    return ziel


@pytest.fixture
def sinus(tmp_path):
    def machen(hz: float, name: str = "sinus.wav") -> Path:
        # Sinus mit Pausen (Silbenlücken), damit auch die Störton-Prüfung zufrieden ist
        return ton(tmp_path / name, f"0.5*sin(2*PI*{hz}*t)*gt(sin(2*PI*3*t)\\,0)")
    return machen
