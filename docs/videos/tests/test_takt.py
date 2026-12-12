"""Tempo und erster Schlag der Reel-Musik."""

from conftest import ton

import takt


def test_klickspur_100_bpm(tmp_path):
    # kurzer Klick alle 0,6 s, erster bei 0,3 s
    datei = ton(tmp_path / "klick.wav", "0.8*sin(2*PI*1000*t)*lt(mod(t+0.3\\,0.6)\\,0.03)", sekunden=12)
    ergebnis = takt.takt(datei)
    assert abs(ergebnis["bpm"] - 100) <= 1
    assert abs(ergebnis["erster"] - 0.3) <= 0.03


def test_rauschen_ohne_takt_faellt_zurueck(tmp_path):
    datei = ton(tmp_path / "rauschen.wav", "0.3*(random(0)-0.5)", sekunden=8)
    assert takt.takt(datei) == {"bpm": 120.0, "erster": 0.0}
