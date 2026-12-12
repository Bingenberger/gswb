import pytest
from conftest import ton

import tonhoehe


def test_grundton_sinus(sinus):
    assert abs(tonhoehe.grundton(sinus(180)) - 180) < 5


def test_grundton_tiefe_stimme(sinus):
    assert abs(tonhoehe.grundton(sinus(110)) - 110) < 5


def test_grundton_stille_wirft(tmp_path):
    with pytest.raises(ValueError):
        tonhoehe.grundton(ton(tmp_path / "still.wav", "0"))
