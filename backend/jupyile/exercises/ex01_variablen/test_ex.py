# Tests for ex01_variablen. Every assert has the form
# `assert <call> == <expected>, "<message>"` (test_runner parses that).
from student import text_bauen


def test_gibt_wert_zurueck():
    assert text_bauen(4, "Bus") is not None, "text_bauen(4, 'Bus') sollte einen Text mit return zurückgeben"


def test_text_4_bus():
    assert text_bauen(4, "Bus") == "4 Bus", "text_bauen(4, 'Bus') sollte '4 Bus' ergeben"


def test_text_andere_werte():
    assert text_bauen(12, "Äpfel") == "12 Äpfel", "text_bauen(12, 'Äpfel') sollte '12 Äpfel' ergeben"
