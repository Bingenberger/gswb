"""Videos, Tonspuren und Zwischenstände dürfen nie ins Repository."""

import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]

IGNORIERT = [
    "docs/videos/fertig/grundschul-woerterbuch.mp4",
    "docs/videos/fertig/grundschul-woerterbuch.vtt",
    "docs/videos/ausgabe/x/aufnahme.mp4",
    "docs/videos/ausgabe/_site/index.html",
    "docs/videos/remotion/public/x/ton/intro.wav",
    "docs/videos/sprecher/referenz/grundton.json",
    "docs/videos/.venv/x",
    "docs/videos/irgendwo/clip.webm",
]
NICHT_IGNORIERT = [
    "docs/videos/aufnahme/werkzeug.py",
    "docs/videos/remotion/src/plaene/grundschul-woerterbuch.json",
    "docs/videos/sprecher/grundschul-woerterbuch.json",
]


def ignoriert(pfad: str) -> bool:
    return subprocess.run(["git", "check-ignore", "-q", "--no-index", pfad], cwd=REPO).returncode == 0


@pytest.mark.parametrize("pfad", IGNORIERT)
def test_videos_und_ton_sind_ignoriert(pfad):
    assert ignoriert(pfad), pfad


@pytest.mark.parametrize("pfad", NICHT_IGNORIERT)
def test_skripte_nicht_ignoriert(pfad):
    assert not ignoriert(pfad), pfad
