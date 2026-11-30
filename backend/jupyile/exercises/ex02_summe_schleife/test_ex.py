# Tests for ex02_summe_schleife. Every assert has the form
# `assert <call> == <expected>, "<message>"` (test_runner parses that).
import ast
from pathlib import Path

from student import summe_bis


def test_gibt_wert_zurueck():
    assert summe_bis(5) is not None, "summe_bis(5) sollte eine Zahl mit return zurückgeben"


def test_summe_5():
    assert summe_bis(5) == 15, "summe_bis(5) sollte 15 ergeben"


def test_summe_1():
    assert summe_bis(1) == 1, "summe_bis(1) sollte 1 ergeben"


def test_summe_0():
    assert summe_bis(0) == 0, "summe_bis(0) sollte 0 ergeben"


def test_summe_10():
    assert summe_bis(10) == 55, "summe_bis(10) sollte 55 ergeben"


def test_benutzt_for_schleife():
    tree = ast.parse(Path(__file__).with_name("student.py").read_text(encoding="utf-8"))
    has_for = any(isinstance(node, ast.For) for node in ast.walk(tree))
    assert has_for, "summe_bis sollte eine for-Schleife benutzen"
