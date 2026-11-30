# JupyILE prototype 2.0 — interface contract (frontend <-> kernel)

Both halves are built against this file. Change it only together.

## Repo layout (branch `prototype-2.0`)

```
backend/            Python package `jupyile` (runs inside the notebook kernel)
  pyproject.toml
  jupyile/
    __init__.py     display_check(b64), log_event(b64), check(...)
    analyzer.py     Hichem's syntax check + 3-level syntax hints (logic kept)
    test_runner.py  Hichem's pytest runner, now per exercise
    test_feedback.py Hichem's test hints (logic kept, generalised)
    exercises.py    loads exercises/<id>/
    tracer.py       sys.settrace recorder (runs only when tests pass)
    flowchart.py    ast -> Mermaid flowchart, node ids L<line>
    student_model.py PFA with hand-set parameters
    explainer.py    Ollama client (wrong output, no error) + fallback
    logger.py       appends JSON lines to the log
  exercises/ex01_.., ex02_.., ex03_..  (task.md, solution.py, test_ex.py, meta.json, hints.json)
  tests/            pytest for the backend
extension/          JupyterLab 4 frontend extension (TypeScript), labextension name `jupyile`
demo/JupyILE_Demo.ipynb   one notebook, 3 exercise cells with metadata
legacy/             Hichem's original files from commit 8019cf8, untouched
```

## Cell metadata (Kai's tip, 18.11)

Exercise code cells carry:
```json
"metadata": { "jupyile": { "exercise_id": "ex02_sum_loop", "skills": ["for_loop", "variables"] } }
```
A markdown cell above holds the task text (not needed by the code).

## Frontend -> kernel

The Check button builds a payload, base64-encodes the UTF-8 JSON, and runs in the notebook's kernel
(`session.kernel.requestExecute({code, silent: false, store_history: false})`):

```python
import jupyile as __jupyile; __jupyile.display_check("<BASE64>")
```

Payload:
```json
{ "exercise_id": "ex02_sum_loop", "code": "<cell source>", "student_id": "s_local",
  "seconds_on_task": 94, "help_level": "normal" }
```
`help_level` is one of `off | little | normal | lots` (setting comes later; send "normal" now).

`display_check` calls `check(...)` and publishes ONE display_data message with MIME
`application/vnd.jupyile.result+json` (and a short `text/plain` fallback). The frontend listens on the
future's IOPub for that MIME type. It must never raise: on internal error it returns status "error".

Hint unlocks and view switches are logged the same way, fire-and-forget, `silent: true`:
```python
import jupyile as __jupyile; __jupyile.log_event("<BASE64>")
```
Event payload: `{ "student_id", "exercise_id", "event": "hint_unlocked" | "view_switched" | "feedback", "level": 2, "view": "graph", "value": "up" | "down", "text": "..." }`.

Design reference: `design/canva-v1/` (Sinem's Canva mockup, 9 pages, exported element by element).

## Result JSON (version 1)

```json
{
  "version": 1,
  "exercise_id": "ex02_sum_loop",
  "attempt": 3,
  "status": "passed | failed | syntax_error | error | timeout | unknown_exercise",
  "summary": "Ein Test ist noch rot. Schau dir den Hinweis an und versuch es nochmal!",
  "error": { "type": "TypeError | null", "message": "str | null", "line": 3 },
  "tests": { "passed": 1, "failed": 1, "failed_names": ["test_sum_5"] },
  "hints": [
    { "level": 1, "title": "Hinweis 1 von 3", "text": "..." },
    { "level": 2, "title": "Hinweis 2 von 3", "text": "..." },
    { "level": 3, "title": "Lösung", "text": "...", "code": "<model solution>" }
  ],
  "explanation": { "source": "ollama | fallback", "model": "llama3.2 | null", "text": "..." },
  "student_model": { "p_correct": 0.42, "threshold": 0.6, "offer_hint": true,
                     "skills": { "for_loop": { "successes": 1, "failures": 2 } } },
  "visual": {
    "flowchart": { "mermaid": "flowchart TD ...", "executed_lines": [1,2,3,2,3,4],
                   "taken_edges": [["L2","L3"],["L3","L2"]] },
    "trace": { "code_lines": ["total = 0", "..."], "truncated": false,
               "title": "So läuft deine Schleife",
               "steps": [ { "line": 2, "locals": { "total": "0", "i": "1" }, "stdout": "",
                            "narration": "Durchlauf 1 von 3: i ist jetzt 1." } ] }
  }
}
```
Rules:
- `hints` is empty when status is "passed". All three are sent; the frontend keeps 2 and 3 locked.
- `explanation` is non-null only when tests failed AND no exception was raised (wrong output, no error).
- `visual` is non-null only when status is "passed" (team decision: code runs = visualization, code fails = hints).
- `student_model.offer_hint` decides whether the "Hinweise" button is highlighted/offered (locked hints stay locked until clicked).
- All user-facing text is German, positive, and ends with a call to try again when not passed.

## Design (Sinem's Canva mockup v1, refined as "2.0")

Panel title: "PyTest Tutor". Colours from her legend:
- Hint-Blau `#378ADD` (hint panel border, buttons)
- Test bestanden `#009E73` (passed)
- Warn-Amber `#BA7517` (wrong output, warnings)
- Neutral-Grau `#5F5E5A` (secondary text, locked state)
- Error box: light red background as in the mockup.
Layout under the cell output: error/status box with a "3 Hinweise" bulb button on the right; below it the
PyTest Tutor card: hint 1 card + "Hinweis 2 anzeigen" + "Hinweis 3 anzeigen" buttons.
On pass: green status box, then the visualization card with a toggle "Graph | Schritt für Schritt".
Light glass touch allowed on buttons and card headers only (backdrop blur, subtle border), never on code or text blocks.
Must work in both JupyterLab light and dark themes (use --jp-* variables for neutrals).
