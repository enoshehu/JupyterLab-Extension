"""Backend tests. Run: cd backend && python -m pytest -q"""

import base64
import json
import re

import pytest

import jupyile
from jupyile import exercises, flowchart, logger, student_model, tracer

EXERCISE_IDS = ["ex01_variablen", "ex02_summe_schleife", "ex03_notenstufe"]

EX01_BUG = 'def text_bauen(a, b):\n    satz = a + " " + b\n    return satz\n\na = 4\nb = "Bus"\nprint(text_bauen(a, b))\n'
EX02_PRINT = "def summe_bis(n):\n    summe = 0\n    for i in range(1, n + 1):\n        summe = summe + i\n    print(summe)\n"
EX02_RANGE = "def summe_bis(n):\n    summe = 0\n    for i in range(n):\n        summe = summe + i\n    return summe\n"


@pytest.fixture(autouse=True)
def isolated_log(tmp_path, monkeypatch):
    """Every test gets its own log file and never calls Ollama."""
    monkeypatch.setenv("JUPYILE_LOG", str(tmp_path / "attempts.jsonl"))
    monkeypatch.setenv("JUPYILE_LLM", "off")
    return tmp_path / "attempts.jsonl"


def solution(exercise_id):
    return exercises.load(exercise_id)["solution"]


def b64(obj):
    return base64.b64encode(json.dumps(obj).encode("utf-8")).decode("ascii")


def assert_contract_shape(result):
    for key in ("version", "exercise_id", "attempt", "status", "summary", "error", "tests",
                "hints", "explanation", "student_model", "visual"):
        assert key in result
    assert result["version"] == 1
    json.dumps(result)  # must be JSON-serialisable


# --- the four main paths ---------------------------------------------------

def test_syntax_error_path():
    result = jupyile.check("ex02_summe_schleife", "def summe_bis(n)\n    return 0\n")
    assert_contract_shape(result)
    assert result["status"] == "syntax_error"
    assert result["error"]["line"] == 1
    assert [h["level"] for h in result["hints"]] == [1, 2, 3]
    assert "Doppelpunkt" in result["hints"][2]["text"]  # Hichem's level-3 wording
    assert result["hints"][2]["title"] == "Lösung"
    assert "range(1, n + 1)" in result["hints"][2]["code"]
    assert result["visual"] is None and result["explanation"] is None


def test_runtime_error_path():
    result = jupyile.check("ex01_variablen", EX01_BUG)
    assert_contract_shape(result)
    assert result["status"] == "failed"
    assert result["error"]["type"] == "TypeError"
    assert result["error"]["line"] == 2
    assert "str(a)" in result["hints"][2]["text"]
    assert result["explanation"] is None  # only for wrong output without exception
    assert result["visual"] is None


def test_wrong_output_print_instead_of_return_uses_fallback():
    result = jupyile.check("ex02_summe_schleife", EX02_PRINT)
    assert result["status"] == "failed"
    assert result["error"]["type"] is None
    assert "test_gibt_wert_zurueck" in result["tests"]["failed_names"]
    assert "return" in result["hints"][1]["text"]
    assert result["explanation"]["source"] == "fallback"
    assert result["explanation"]["model"] is None
    assert "None" in result["explanation"]["text"]
    assert result["summary"].endswith("versuch es nochmal!")


def test_wrong_output_off_by_one_names_expected_and_got():
    result = jupyile.check("ex02_summe_schleife", EX02_RANGE)
    assert result["status"] == "failed"
    assert "test_summe_5" in result["tests"]["failed_names"]
    assert "range(1, n + 1)" in result["hints"][2]["text"]
    assert "10" in result["explanation"]["text"]  # got 10 instead of 15


def test_unreachable_ollama_falls_back(monkeypatch):
    monkeypatch.setenv("JUPYILE_LLM", "on")
    monkeypatch.setenv("OLLAMA_HOST", "http://127.0.0.1:9")  # nothing listens here
    result = jupyile.check("ex02_summe_schleife", EX02_RANGE)
    assert result["explanation"]["source"] == "fallback"


@pytest.mark.parametrize("exercise_id", EXERCISE_IDS)
def test_passing_path_has_visual(exercise_id):
    result = jupyile.check(exercise_id, solution(exercise_id))
    assert_contract_shape(result)
    assert result["status"] == "passed", result["tests"]
    assert result["hints"] == [] and result["explanation"] is None
    visual = result["visual"]
    assert visual["flowchart"]["mermaid"].startswith("flowchart TD")
    assert visual["trace"]["steps"], "trace should not be empty"
    assert visual["flowchart"]["taken_edges"]
    assert result["student_model"]["offer_hint"] is False


def test_entry_function_is_called_for_trace():
    result = jupyile.check("ex02_summe_schleife", solution("ex02_summe_schleife"))
    steps = result["visual"]["trace"]["steps"]
    # summe_bis(4): the loop line (3) runs 5 times (4 rounds + final check)
    assert [s["line"] for s in steps].count(3) == 5
    assert steps[-1]["locals"]["summe"] == "10"


def test_unknown_exercise():
    result = jupyile.check("ex99_gibts_nicht", "x = 1")
    assert result["status"] == "unknown_exercise"
    assert exercises.load("../etc") is None


# --- tracer ----------------------------------------------------------------

def test_trace_step_cap():
    trace = tracer.trace_code("x = 0\nwhile True:\n    x = x + 1\n")
    assert trace["truncated"] is True
    assert len(trace["steps"]) == tracer.MAX_STEPS


def test_trace_skips_modules_functions_and_cuts_repr():
    code = "import math\ndef f():\n    pass\ntext = 'a' * 100\nprint('hi')\nende = 1\n"
    steps = tracer.trace_code(code)["steps"]
    last = steps[-1]["locals"]
    assert "math" not in last and "f" not in last
    assert len(last["text"]) <= tracer.REPR_LIMIT
    assert steps[-1]["stdout"] == "hi\n"


# --- flowchart -------------------------------------------------------------

@pytest.mark.parametrize("exercise_id", EXERCISE_IDS)
def test_flowchart_for_each_solution(exercise_id):
    code = solution(exercise_id)
    mermaid = flowchart.to_mermaid(code)
    assert mermaid.splitlines()[0] == "flowchart TD"
    ids = set(re.findall(r"\b(L\d+(?:_\d+)?)[\[\{\(]", mermaid))
    assert ids, mermaid
    # every edge only uses declared node ids
    for src, dst in re.findall(r"(L\d+(?:_\d+)?) -->(?:\|[^|]*\|)? (L\d+(?:_\d+)?)", mermaid):
        assert src in ids and dst in ids
    # brackets balanced, no raw double quotes inside labels
    for line in mermaid.splitlines():
        if re.match(r"\s*L\d", line) and "-->" not in line:
            assert line.count('"') == 2, line


def test_flowchart_shapes_and_labels():
    mermaid = flowchart.to_mermaid(solution("ex03_notenstufe"))
    assert 'L2{"punkte #62;= 90?"}' in mermaid
    assert "L2 -->|Ja| L3" in mermaid and "L2 -->|Nein| L4" in mermaid
    assert 'L3(["return' in mermaid
    loop = flowchart.to_mermaid(solution("ex02_summe_schleife"))
    assert "weitere Elemente in range(1, n + 1)?" in loop
    assert "L4 --> L3" in loop  # back edge
    printing = flowchart.to_mermaid('print("ein sehr langer Text, der abgeschnitten wird")')
    assert printing.splitlines()[1].strip().startswith('L1[/"')
    assert "…" in printing  # label truncated


# --- student model ---------------------------------------------------------

def test_pfa_more_successes_gives_higher_p():
    skills = ["for_loop", "functions"]
    previous = -1.0
    for n in range(6):
        counts = {s: {"successes": n, "failures": 1} for s in skills}
        p = student_model.p_correct(counts)
        assert p > previous
        previous = p


def test_pfa_success_counts_more_than_failure():
    fail = {"for_loop": {"successes": 0, "failures": 1}}
    win = {"for_loop": {"successes": 1, "failures": 0}}
    assert student_model.p_correct(win) > student_model.p_correct(fail)


def test_syntax_error_is_not_counted_as_failure():
    jupyile.check("ex02_summe_schleife", "def summe_bis(n)\n    return 0\n")
    model = jupyile.check("ex02_summe_schleife", "def summe_bis(n)\n    return 0\n")["student_model"]
    assert model["skills"]["for_loop"] == {"successes": 0, "failures": 0}


def test_help_level_thresholds():
    entries = []
    off = student_model.predict("s", ["for_loop"], "off", entries, "failed")
    lots = student_model.predict("s", ["for_loop"], "lots", entries, "failed")
    assert off["offer_hint"] is False
    assert lots["threshold"] == 0.7
    assert lots["offer_hint"] is True


# --- log, attempts, events -------------------------------------------------

def test_attempts_and_log(isolated_log):
    first = jupyile.check("ex02_summe_schleife", EX02_PRINT, student_id="s1", seconds_on_task=30)
    second = jupyile.check("ex02_summe_schleife", EX02_PRINT, student_id="s1")
    other = jupyile.check("ex02_summe_schleife", EX02_PRINT, student_id="s2")
    assert (first["attempt"], second["attempt"], other["attempt"]) == (1, 2, 1)
    lines = [json.loads(l) for l in isolated_log.read_text(encoding="utf-8").splitlines()]
    assert lines[0]["seconds_on_task"] == 30
    for field in ("ts", "student_id", "exercise_id", "skills", "attempt", "status",
                  "error_type", "seconds_on_task", "hints_opened", "p_correct", "offer_hint"):
        assert field in lines[0]


def test_log_event_and_hints_opened(isolated_log, capsys):
    jupyile.check("ex02_summe_schleife", EX02_PRINT)
    for level in (1, 2):
        jupyile.log_event(b64({"student_id": "s_local", "exercise_id": "ex02_summe_schleife",
                               "event": "hint_unlocked", "level": level}))
    jupyile.log_event("kaputt!!")  # must not raise
    jupyile.check("ex02_summe_schleife", EX02_PRINT)
    assert capsys.readouterr().out == ""  # log_event displays nothing
    checks = [e for e in logger.read_all() if "event" not in e]
    assert checks[-1]["hints_opened"] == [1, 2]


# --- display_check never raises --------------------------------------------

@pytest.mark.parametrize("payload", [
    "", "!!!kein base64!!!", None, 42,
    base64.b64encode(b"\xff\xfe").decode(),
    b64([1, 2, 3]),
    b64({"exercise_id": None}),
    b64({"exercise_id": "ex02_summe_schleife", "code": 123, "help_level": "maximal"}),
])
def test_display_check_never_raises(payload, monkeypatch):
    shown = []
    import IPython.display
    monkeypatch.setattr(IPython.display, "display", lambda obj, raw=False: shown.append(obj))
    assert jupyile.display_check(payload) is None
    assert len(shown) == 1
    result = shown[0][jupyile.MIME_TYPE]
    assert result["version"] == 1
    assert "text/plain" in shown[0]


def test_display_check_happy_path(monkeypatch):
    shown = []
    import IPython.display
    monkeypatch.setattr(IPython.display, "display", lambda obj, raw=False: shown.append(obj))
    jupyile.display_check(b64({"exercise_id": "ex02_summe_schleife",
                               "code": solution("ex02_summe_schleife"),
                               "student_id": "s_local", "seconds_on_task": 94,
                               "help_level": "normal"}))
    assert shown[0][jupyile.MIME_TYPE]["status"] == "passed"


# --- narration + trace title (mockup page 8) ------------------------------

MOCKUP_LOOP = "summe = 0\nfor i in range(1, 4):\n    summe = summe + i\nprint(summe)\n"


def _narrations(code, **kwargs):
    from jupyile import narration
    trace = tracer.trace_code(code, **kwargs)
    return trace["steps"], narration.narrate(code, trace["steps"], trace["final_stdout"], trace["frames"])


def test_narration_matches_mockup_loop_sentence():
    steps, sentences = _narrations(MOCKUP_LOOP)
    assert "Durchlauf 2 von 3: i ist jetzt 2. Gleich wird 1 + 2 gerechnet." in sentences
    assert sentences[-1] == "Ausgabe: 6"
    assert any("die Schleife ist fertig" in s for s in sentences)
    assert len(sentences) == len(steps)


def test_narration_if_elif_and_return():
    code = solution("ex03_notenstufe")
    _, sentences = _narrations(code, entry="bewertung", demo_args=[80])
    assert any(s.startswith("Die Bedingung punkte >= 90") and "False, also geht es bei elif weiter" in s
               for s in sentences)
    assert sentences[-1] == "Die Funktion gibt 'gut' zurück."


def test_narration_unknown_length_and_no_eval():
    # Loop length unknown (function call) -> "Durchlauf k" without "von n".
    # The narration must not call anything: werte() would raise if called again.
    code = ("calls = []\ndef werte():\n    if calls:\n        raise RuntimeError('nicht nochmal!')\n"
            "    calls.append(1)\n    return [1, 2]\nfor x in werte():\n    y = x * 2\n")
    _, sentences = _narrations(code)
    loop_lines = [s for s in sentences if s and s.startswith("Durchlauf")]
    assert loop_lines and all(" von " not in s.split(":")[0] for s in loop_lines)
    assert "Durchlauf 2: x ist jetzt 2. Gleich wird 2 * 2 gerechnet." in sentences


def test_trace_title_and_narration_in_result():
    loop = jupyile.check("ex02_summe_schleife", solution("ex02_summe_schleife"))["visual"]["trace"]
    plain = jupyile.check("ex01_variablen", solution("ex01_variablen"))["visual"]["trace"]
    assert loop["title"] == "So läuft deine Schleife"
    assert plain["title"] == "So läuft dein Code"
    assert all(isinstance(s.get("narration"), str) for s in loop["steps"])
    assert "Ausgabe: 4 Bus" in [s.get("narration") for s in plain["steps"]]


def test_feedback_event_is_logged():
    jupyile.log_event(b64({"student_id": "s_local", "exercise_id": "ex01_variablen",
                           "event": "feedback", "value": "down", "text": "  zu lang  "}))
    jupyile.log_event(b64({"student_id": "s_local", "exercise_id": "ex01_variablen",
                           "event": "feedback", "value": "up"}))
    events = [e for e in logger.read_all() if e.get("event") == "feedback"]
    assert events[0]["value"] == "down" and events[0]["text"] == "zu lang"
    assert events[1]["value"] == "up" and "text" not in events[1]


def test_ex01_typeerror_hints_follow_mockup():
    hints = jupyile.check("ex01_variablen", EX01_BUG)["hints"]
    assert "Du musst beide zum selben Typ machen." in hints[1]["text"]
    assert "f-String" in hints[2]["text"] and "str(a)" in hints[2]["code"]


def test_failures_lower_p_so_hints_get_offered():
    """29.11 fix: a failed Check must lower the predicted chance (rho < 0)."""
    from jupyile import student_model as sm
    p0 = sm.p_correct({"variables": {"successes": 0, "failures": 0}})
    p2 = sm.p_correct({"variables": {"successes": 0, "failures": 2}})
    assert p2 < p0


def test_runner_ignores_forced_colour(monkeypatch):
    """The notebook kernel sets FORCE_COLOR; pytest colour codes broke error detection."""
    import jupyile
    monkeypatch.setenv("FORCE_COLOR", "1")
    code = 'def text_bauen(a, b):\n    return a + " " + b\n\nprint(text_bauen(4, "Bus"))\n'
    r = jupyile.check("ex01_variablen", code, "s_colour")
    assert r["status"] == "failed" and r["error"]["type"] == "TypeError"
