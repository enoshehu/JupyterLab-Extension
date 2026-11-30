"""Explain a wrong result (tests red, but no exception) in plain German.

First choice: a local Ollama server (no cloud, no API key). We send the
learner's code, the model solution and the failing test, and ask for at most
3 sentences WITHOUT the solution code. If Ollama is off, unreachable, slow
(> 8 s) or its answer quotes the solution, we build a fixed text from the
failing test instead (source "fallback").

Environment variables:
    OLLAMA_HOST            default http://localhost:11434
    JUPYILE_OLLAMA_MODEL   default llama3.2
    JUPYILE_LLM=off        never call Ollama (tests, offline demo)
"""

import json
import os
import urllib.error
import urllib.request

TIMEOUT_SECONDS = 8
TRY_AGAIN = "Pass deinen Code an und versuch es nochmal!"

PROMPT = """Du bist ein geduldiger Python-Tutor für absolute Anfänger.
Ein Test ist fehlgeschlagen, aber es gab keine Fehlermeldung: der Code läuft, liefert aber ein falsches Ergebnis.

Code der lernenden Person:
```python
{student}
```

Musterlösung (NUR für dich, NIEMALS zeigen oder zitieren):
```python
{solution}
```

Fehlgeschlagener Test: {test}
{details}

Erkläre der lernenden Person auf Deutsch in höchstens 3 kurzen Sätzen, warum ihr Ergebnis vom erwarteten abweicht.
Regeln: Verrate die Lösung nicht und schreibe keinen Code. Sprich sie mit "du" an. Sei freundlich und ermutigend.
Beende die Antwort mit einer kurzen Aufforderung, es nochmal zu versuchen."""


def _details_text(detail):
    if not detail:
        return ""
    parts = []
    if detail.get("message"):
        parts.append(f"Testnachricht: {detail['message']}")
    if detail.get("expected") is not None:
        parts.append(f"Erwartet: {detail['expected']}")
    if detail.get("got") is not None:
        parts.append(f"Erhalten: {detail['got']}")
    return "\n".join(parts)


def fallback_text(test_name, detail):
    """Deterministic explanation built only from the failing test."""
    detail = detail or {}
    expected, got, message = detail.get("expected"), detail.get("got"), detail.get("message")
    if message and expected is not None and got is not None:
        text = f"Der Test „{test_name}“ ist noch rot: {message}, dein Code liefert aber {got}."
    elif expected is not None and got is not None:
        text = f"Der Test „{test_name}“ erwartet {expected}, dein Code liefert aber {got}."
    elif message:
        text = f"Der Test „{test_name}“ ist noch rot: {message}."
    else:
        text = f"Der Test „{test_name}“ ist noch rot: dein Code läuft, aber das Ergebnis stimmt noch nicht."
    if got == "None":
        text += (" None bedeutet: deine Funktion gibt nichts mit return zurück –"
                 " vielleicht steht dort print statt return?")
    return f"{text} {TRY_AGAIN}"


def _leaks_solution(text, solution):
    """True if the answer copies a non-trivial line of the model solution."""
    for line in solution.splitlines():
        line = line.strip()
        if len(line) >= 12 and line in text:
            return True
    return "```" in text


def ask_ollama(prompt, model, host, timeout=TIMEOUT_SECONDS):
    body = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    request = urllib.request.Request(
        host.rstrip("/") + "/api/generate",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        data = json.loads(response.read().decode("utf-8"))
    return (data.get("response") or "").strip()


def explain(student_code, solution, failed_tests, failure_details):
    """Return the contract's explanation block: {"source", "model", "text"}."""
    test_name = failed_tests[0] if failed_tests else "?"
    detail = (failure_details or {}).get(test_name, {})
    fallback = {"source": "fallback", "model": None, "text": fallback_text(test_name, detail)}

    if os.environ.get("JUPYILE_LLM", "").lower() == "off":
        return fallback

    model = os.environ.get("JUPYILE_OLLAMA_MODEL", "llama3.2")
    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    if not host.startswith("http"):
        host = "http://" + host  # Ollama itself accepts OLLAMA_HOST=127.0.0.1:11434
    prompt = PROMPT.format(student=student_code, solution=solution,
                           test=test_name, details=_details_text(detail))
    try:
        text = ask_ollama(prompt, model, host)
    except (urllib.error.URLError, OSError, ValueError):
        return fallback  # not running, timeout, or bad JSON
    if not text or _leaks_solution(text, solution):
        return fallback
    return {"source": "ollama", "model": model, "text": text}
