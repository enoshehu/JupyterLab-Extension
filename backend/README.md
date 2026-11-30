# jupyile – Backend (Kernel-Seite) / kernel-side backend

Python-Paket, das im Notebook-Kernel läuft. Die JupyterLab-Erweiterung (`../extension`) ruft beim
Klick auf „Prüfen“ `jupyile.display_check(...)` auf. Schnittstelle: `../CONTRACT.md`.

The Python package that runs inside the notebook kernel. The JupyterLab extension calls
`jupyile.display_check(...)` when the learner clicks Check. Interface: `../CONTRACT.md`.

Teile von Hichem Bekkas Original (`../legacy`, Commit 8019cf8) stecken in `analyzer.py`,
`test_runner.py` und `test_feedback.py` (siehe Kopfkommentar der Dateien).

## Installation / install

```bash
cd backend
pip install -e .          # in the same environment as the Jupyter kernel
```

Abhängigkeit ist nur `pytest`. Python ≥ 3.9. / Only dependency: `pytest`. Python ≥ 3.9.

## Tests ausführen / run the tests

```bash
cd backend
python -m pytest -q
```

## Ollama (optional, lokale KI-Erklärung / local AI explanation)

Bei falschem Ergebnis ohne Fehlermeldung erklärt ein lokales Sprachmodell in max. 3 Sätzen, warum
das Ergebnis abweicht (ohne die Lösung zu verraten). Ohne Ollama gibt es einen festen Ersatztext
(`"source": "fallback"`).

```bash
# install Ollama from https://ollama.com, then:
ollama pull llama3.2
ollama serve              # usually already running as a service
```

## Umgebungsvariablen / environment variables

| Variable | Default | Bedeutung / meaning |
|---|---|---|
| `JUPYILE_LOG` | `~/.jupyile/attempts.jsonl` | Log-Datei / log file |
| `JUPYILE_LLM` | (an / on) | `off` = Ollama nie aufrufen / never call Ollama |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama-Server |
| `JUPYILE_OLLAMA_MODEL` | `llama3.2` | Modellname / model name |

## Logs

JSON Lines in `JUPYILE_LOG` (default `~/.jupyile/attempts.jsonl`). One line per Check
(`ts, student_id, exercise_id, skills, attempt, status, error_type, seconds_on_task,
hints_opened, p_correct, offer_hint`) and one per UI event (lines with an `event` field).
`hints_opened` = list of hint levels unlocked since the previous Check of that exercise.
The log is also the memory of the attempt counter and the student model (PFA counts), so
deleting it resets both.

## Extras beyond CONTRACT.md v1 (from the Canva mockup, pages 8–9)

- `visual.trace.title`: "So läuft deine Schleife" (code has a loop) or "So läuft dein Code".
- `visual.trace.steps[].narration` (optional): one German sentence per step, built by rules
  from the code structure and the recorded values (`narration.py`, never re-runs code),
  e.g. "Durchlauf 2 von 3: i ist jetzt 2. Gleich wird 1 + 2 gerechnet."
- `log_event` also accepts `{"event": "feedback", "value": "up" | "down", "text": "..."}`.

## Neue Aufgabe hinzufügen / add an exercise

Create `jupyile/exercises/<id>/` (the folder name is the `exercise_id`):

| Datei | Inhalt |
|---|---|
| `meta.json` | `{"id", "title", "skills": [...], "entry": "funktionsname" or null, "demo_args": [...]}` |
| `task.md` | Aufgabentext (Deutsch) für die Markdown-Zelle |
| `solution.py` | Musterlösung (wird als Hinweis 3 „Lösung“ gezeigt) |
| `test_ex.py` | pytest-Tests, `from student import ...`; Form `assert <aufruf> == <erwartet>, "<Nachricht>"` |
| `hints.json` | `{"tests": {"<testname>": [h1, h2, h3]}, "errors": {"TypeError": [h1, h2, h3]}, "default": [h1, h2, h3]}` |

- Skill ids used by the student model: `variables`, `if_else`, `elif_chain`, `for_loop`,
  `functions` (parameters in `student_model.py`). A new skill id works with default parameters.
- Order the `tests` in `hints.json` by priority: the first failing one gives the hint
  (put the "returns None / print instead of return" test first).
- Add a markdown cell + a code cell to `../demo/JupyILE_Demo.ipynb` with cell metadata
  `{"jupyile": {"exercise_id": "<id>", "skills": [...]}}`.
- Check it: `python -c "import jupyile; print(jupyile.check('<id>', open('jupyile/exercises/<id>/solution.py').read())['status'])"`
  must print `passed`.

Note: CONTRACT.md lists `backend/exercises/`; the folder lives inside the package
(`backend/jupyile/exercises/`) so that a normal (non-editable) `pip install` ships it.
