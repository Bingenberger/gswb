import pytest
from conftest import ton

import sprechen


def test_sprechtext():
    assert (sprechen.sprechtext("Grundwortschatz NRW, z. B. am PC nach FRESCH")
            == "Grundwortschatz N R W, zum Beispiel am P C nach Fresch")


def test_sprechtext_adresse():
    assert (sprechen.sprechtext("unter bingenberger.github.io/gswb.")
            == "unter bingenberger punkt github punkt io, Schrägstrich g s w b.")


def test_sprechtext_mailadresse():
    assert sprechen.sprechtext("Schreib an florian@foerster.rocks.") == "Schreib an florian at förster punkt rocks."


def _gemockt(monkeypatch, frequenzen, aufrufe):
    def falsch_vertonen(text, ziel, stimme, engine, seed):
        aufrufe.append(seed)
        hz = frequenzen[len(aufrufe) - 1]
        ton(ziel, f"0.5*sin(2*PI*{hz}*t)*gt(sin(2*PI*3*t)\\,0)")
    monkeypatch.setattr(sprechen, "_vertonen", falsch_vertonen)


def test_abweichung_loest_neuversuch_aus(tmp_path, monkeypatch):
    aufrufe = []
    _gemockt(monkeypatch, [260, 182], aufrufe)
    sprechen.vertonen("Hallo.", tmp_path / "a.wav", "Stimme", "omnivoice", referenz_hz=180)
    assert aufrufe == [1, 2]


def test_dauerhafte_abweichung_bricht_ab(tmp_path, monkeypatch):
    aufrufe = []
    _gemockt(monkeypatch, [260, 260, 260], aufrufe)
    with pytest.raises(SystemExit, match="Tonhöhe"):
        sprechen.vertonen("Hallo.", tmp_path / "a.wav", "Stimme", "omnivoice", referenz_hz=180)
    assert len(aufrufe) == 3


def test_ohne_referenz_keine_tonhoehenpruefung(tmp_path, monkeypatch):
    aufrufe = []
    _gemockt(monkeypatch, [260], aufrufe)
    sprechen.vertonen("Hallo.", tmp_path / "a.wav", "Stimme", "omnivoice", referenz_hz=None)
    assert aufrufe == [1]


def test_abkuerzung_nur_als_ganzes_wort():
    assert sprechen.sprechtext("Die PCs und das NRWler-Fest") == "Die PCs und das NRWler-Fest"


def test_verworfene_tonspur_bleibt_nicht_unter_zielnamen(tmp_path, monkeypatch):
    aufrufe = []
    _gemockt(monkeypatch, [260, 260, 260], aufrufe)
    ziel = tmp_path / "a.wav"
    with pytest.raises(SystemExit):
        sprechen.vertonen("Hallo.", ziel, "Stimme", "omnivoice", referenz_hz=180)
    assert not ziel.exists()
    assert (tmp_path / "a.verworfen.wav").exists()


def test_gute_tonspur_liegt_unter_zielnamen(tmp_path, monkeypatch):
    _gemockt(monkeypatch, [181], [])
    ziel = tmp_path / "a.wav"
    sprechen.vertonen("Hallo.", ziel, "Stimme", "omnivoice", referenz_hz=180)
    assert ziel.exists()
    assert list(tmp_path.iterdir()) == [ziel]
