"""JupyILE backend: runs inside the notebook kernel.

Entry points used by the frontend (see CONTRACT.md):
    display_check(b64)  decode the Check payload, run check(), publish the result
    log_event(b64)      append a UI event (hint unlocked, view switched) to the log
and for Python users / tests:
    check(exercise_id, code, ...) -> result dict (contract "Result JSON", version 1)

Flow of one Check:
    1. syntax check (analyzer, Hichem)        -> status "syntax_error" + his 3 hints
    2. pytest in a subprocess (test_runner)   -> "passed" / "failed" / "timeout" / "error"
    3a. passed: trace (tracer) + flowchart    -> "visual"
    3b. failed with an exception              -> error-type hints (test_feedback)
    3c. failed, wrong output, no exception    -> hints by failing test + "explanation"
    4. student model (PFA) decides offer_hint, everything is logged.
"""

import base64
import json

from . import analyzer, exercises, explainer, flowchart, logger, narration, student_model
from . import test_feedback, test_runner, tracer

__all__ = ["check", "display_check", "log_event"]
__version__ = "0.2.0"

RESULT_VERSION = 1
MIME_TYPE = "application/vnd.jupyile.result+json"
HELP_LEVELS = ("off", "little", "normal", "lots")

TRY_AGAIN = "Schau dir den Hinweis an und versuch es nochmal!"
SOLUTION_NOTE = ("Hier ist eine mögliche Lösung zum Vergleichen. Schau sie dir in Ruhe an,"
                 " dann schreib deinen Code selbst fertig und versuch es nochmal!")


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------

def _empty_result(exercise_id, attempt=1):
    return {
        "version": RESULT_VERSION,
        "exercise_id": exercise_id,
        "attempt": attempt,
        "status": "error",
        "summary": "",
        "error": {"type": None, "message": None, "line": None},
        "tests": {"passed": 0, "failed": 0, "failed_names": []},
        "hints": [],
        "explanation": None,
        "student_model": {"p_correct": None, "threshold": None, "offer_hint": False, "skills": {}},
        "visual": None,
    }


def _encourage(text):
    """Hint levels 1 and 2 end with a friendly call to try again."""
    text = text.strip()
    if not text.endswith((".", "!", "?")):
        text += "."
    return f"{text} Du schaffst das – pass deinen Code an und versuch es nochmal!"


def _hint_list(texts, solution):
    """Three hint cards; level 3 is always the model solution."""
    return [
        {"level": 1, "title": "Hinweis 1 von 3", "text": _encourage(texts[0])},
        {"level": 2, "title": "Hinweis 2 von 3", "text": _encourage(texts[1])},
        {"level": 3, "title": "Lösung", "text": f"{texts[2].strip()} {SOLUTION_NOTE}",
         "code": solution},
    ]


TIMEOUT_HINTS = [
    "Überprüfe deine Schleifen.",
    "Eine Schleife hört möglicherweise nie auf (Endlosschleife).",
    "Bei while: ändert sich die Bedingung in jedem Durchlauf? Bei for: benutze range(...) statt while.",
]


def _red_tests_summary(failed):
    if failed == 1:
        return "Ein Test ist noch rot."
    return f"{failed} Tests sind noch rot."


# --------------------------------------------------------------------------
# main API
# --------------------------------------------------------------------------

def check(exercise_id, code, student_id="s_local", seconds_on_task=None, help_level="normal"):
    """Check the learner's code for one exercise. Returns the contract's result dict."""
    if help_level not in HELP_LEVELS:
        help_level = "normal"
    code = code if isinstance(code, str) else ""

    entries = logger.read_all()
    attempt = logger.next_attempt(entries, student_id, exercise_id)
    result = _empty_result(exercise_id, attempt)

    exercise = exercises.load(exercise_id)
    if exercise is None:
        result["status"] = "unknown_exercise"
        result["summary"] = (f"Die Aufgabe „{exercise_id}“ kenne ich leider nicht. Prüfe die "
                             "Metadaten der Zelle (exercise_id) und versuch es nochmal!")
        _log(result, student_id, [], seconds_on_task, entries)
        return result

    skills = exercise["skills"]
    solution = exercise["solution"]

    # 1. Syntax (Hichem's analyzer)
    analysis = analyzer.analyze_code(code)
    if not analysis["valid"]:
        err = analysis["syntax_error"]
        result["status"] = "syntax_error"
        result["error"] = {"type": err["type"], "message": err["message"], "line": err["line"]}
        result["summary"] = (f"Python kann deinen Code in Zeile {err['line']} noch nicht lesen. "
                             f"{TRY_AGAIN}")
        result["hints"] = _hint_list(analyzer.syntax_hint_texts(analysis), solution)

    else:
        # 2. Tests (Hichem's runner, per exercise)
        tests = test_runner.run_tests(exercise_id, code)
        result["status"] = tests["status"]
        failed_count = len(tests["failed_tests"])
        result["tests"] = {"passed": tests["passed_count"], "failed": failed_count,
                           "failed_names": tests["failed_tests"]}

        if tests["status"] == "passed":
            result["summary"] = ("Super, alle Tests sind grün! Schau dir an, wie dein Code "
                                 "Schritt für Schritt läuft.")
            result["visual"] = _visual(code, exercise)

        elif tests["status"] == "failed" and tests["error_type"]:
            # 3b. Runtime error
            line = tests["error_line"]
            result["error"] = {"type": tests["error_type"], "message": tests["error_message"],
                               "line": line}
            where = f" in Zeile {line}" if line else ""
            result["summary"] = (f"Dein Code startet, stolpert aber{where} über einen "
                                 f"{tests['error_type']}. {TRY_AGAIN}")
            result["hints"] = _hint_list(
                test_feedback.failed_hint_texts(tests, exercise["hints"]), solution)

        elif tests["status"] == "failed":
            # 3c. Wrong output, no exception
            result["summary"] = f"{_red_tests_summary(failed_count)} {TRY_AGAIN}"
            result["hints"] = _hint_list(
                test_feedback.failed_hint_texts(tests, exercise["hints"]), solution)
            # The explanation is about the test whose hint we show (if any).
            key = test_feedback.hint_key(tests, exercise["hints"])
            ordered = ([key] if key else []) + [t for t in tests["failed_tests"] if t != key]
            try:
                result["explanation"] = explainer.explain(
                    code, solution, ordered, tests["failure_details"])
            except Exception:
                result["explanation"] = {
                    "source": "fallback", "model": None,
                    "text": explainer.fallback_text(ordered[0] if ordered else "?", {})}

        elif tests["status"] == "timeout":
            result["summary"] = ("Dein Code braucht zu lange – vielleicht eine Endlosschleife? "
                                 f"{TRY_AGAIN}")
            result["hints"] = _hint_list(TIMEOUT_HINTS, solution)

        else:
            result["summary"] = ("Beim Prüfen ist etwas schiefgelaufen. Führe die Zelle einmal "
                                 "aus und versuch es dann nochmal!")

    # 4. Student model + log
    result["student_model"] = student_model.predict(
        student_id, skills, help_level, log_entries=entries, current_status=result["status"])
    _log(result, student_id, skills, seconds_on_task, entries)
    return result


def _visual(code, exercise):
    """Trace + flowchart for passing code. None if anything goes wrong."""
    try:
        trace = tracer.trace_code(code, exercise["entry"], exercise["demo_args"])
        chart = flowchart.flowchart_with_trace(code, trace["steps"])
    except Exception:
        return None
    # Optional extras from Sinem's mockup (page 8): card title + one sentence per step.
    try:
        sentences = narration.narrate(code, trace["steps"], trace["final_stdout"],
                                      trace["frames"])
        for step, sentence in zip(trace["steps"], sentences):
            if sentence:
                step["narration"] = sentence
        title = narration.trace_title(code)
    except Exception:
        title = "So läuft dein Code"
    return {
        "flowchart": chart,
        "trace": {"title": title, "code_lines": trace["code_lines"],
                  "truncated": trace["truncated"], "steps": trace["steps"]},
    }


def _log(result, student_id, skills, seconds_on_task, entries):
    try:
        logger.append({
            "student_id": student_id,
            "exercise_id": result["exercise_id"],
            "skills": skills,
            "attempt": result["attempt"],
            "status": result["status"],
            "error_type": result["error"]["type"],
            "seconds_on_task": seconds_on_task,
            "hints_opened": logger.hints_opened_since_last_check(
                entries, student_id, result["exercise_id"]),
            "p_correct": result["student_model"]["p_correct"],
            "offer_hint": result["student_model"]["offer_hint"],
        })
    except Exception:
        pass  # logging must never break the feedback


# --------------------------------------------------------------------------
# frontend entry points (must never raise)
# --------------------------------------------------------------------------

def _decode(b64):
    payload = json.loads(base64.b64decode(b64, validate=False).decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("payload is not a JSON object")
    return payload


def _plain_summary(result):
    return f"JupyILE – {result.get('status')}: {result.get('summary')}"


def display_check(b64):
    """Decode a base64 JSON payload, run check(), publish ONE display_data message."""
    try:
        payload = _decode(b64)
        exercise_id = payload.get("exercise_id")
        try:
            result = check(
                exercise_id,
                payload.get("code", ""),
                student_id=str(payload.get("student_id") or "s_local"),
                seconds_on_task=payload.get("seconds_on_task"),
                help_level=payload.get("help_level") or "normal",
            )
        except Exception:
            result = _empty_result(exercise_id)
            result["summary"] = ("Beim Prüfen ist intern etwas schiefgelaufen. "
                                 "Versuch es gleich nochmal!")
    except Exception:
        result = _empty_result(None)
        result["summary"] = ("Die Anfrage konnte nicht gelesen werden. "
                             "Lade die Seite neu und versuch es nochmal!")

    try:
        from IPython.display import display
        display({MIME_TYPE: result, "text/plain": _plain_summary(result)}, raw=True)
    except Exception:
        try:
            print(_plain_summary(result))
        except Exception:
            pass
    return None


def log_event(b64):
    """Append a UI event to the log. Never raises, displays nothing."""
    try:
        payload = _decode(b64)
        # hint_unlocked: level; view_switched: view; feedback: value ("up"/"down") + optional text
        entry = {k: payload.get(k) for k in ("student_id", "exercise_id", "event", "level", "view")}
        entry["event"] = entry["event"] or "unknown"
        if entry["event"] == "feedback":
            entry["value"] = payload.get("value") if payload.get("value") in ("up", "down") else None
            text = payload.get("text")
            if isinstance(text, str) and text.strip():
                entry["text"] = text.strip()[:1000]
        logger.append(entry)
    except Exception:
        pass
    return None
