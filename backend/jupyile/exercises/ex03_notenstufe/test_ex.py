# Tests for ex03_notenstufe (boundaries 90/89, 75/74, 50/49). Every assert has the form
# `assert <call> == <expected>, "<message>"` (test_runner parses that).
from student import bewertung


def test_gibt_wert_zurueck():
    assert bewertung(95) is not None, "bewertung(95) sollte einen Text mit return zurückgeben"


def test_sehr_gut_grenze():
    assert bewertung(90) == "sehr gut", "bewertung(90) sollte 'sehr gut' ergeben"
    assert bewertung(100) == "sehr gut", "bewertung(100) sollte 'sehr gut' ergeben"


def test_gut_grenzen():
    assert bewertung(89) == "gut", "bewertung(89) sollte 'gut' ergeben"
    assert bewertung(75) == "gut", "bewertung(75) sollte 'gut' ergeben"


def test_bestanden_grenzen():
    assert bewertung(74) == "bestanden", "bewertung(74) sollte 'bestanden' ergeben"
    assert bewertung(50) == "bestanden", "bewertung(50) sollte 'bestanden' ergeben"


def test_nicht_bestanden():
    assert bewertung(49) == "nicht bestanden", "bewertung(49) sollte 'nicht bestanden' ergeben"
    assert bewertung(0) == "nicht bestanden", "bewertung(0) sollte 'nicht bestanden' ergeben"
