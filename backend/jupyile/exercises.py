"""Load exercises from the folder jupyile/exercises/<exercise_id>/.

Each exercise folder contains:
    meta.json   {"id", "title", "skills", "entry": function name or null,
                 "demo_args": [arguments for the visualisation run]}
    task.md     task text (German) for the notebook's markdown cell
    solution.py model solution (shown as hint level 3 "Lösung")
    test_ex.py  pytest tests; they import from `student` (the learner's code)
    hints.json  exercise-specific hints, 3 levels each:
                {"tests":  {"<test name>": [l1, l2, l3], ...},   # priority order
                 "errors": {"<ErrorType>": [l1, l2, l3], ...},
                 "default": [l1, l2, l3]}

Note: CONTRACT.md shows the folder as backend/exercises/. It lives inside the
package (backend/jupyile/exercises/) so that a normal `pip install` ships it.
"""

import json
import re
from pathlib import Path

EXERCISES_DIR = Path(__file__).resolve().parent / "exercises"

# Only simple folder names, so a payload cannot point outside EXERCISES_DIR.
_VALID_ID = re.compile(r"^[A-Za-z0-9_\-]+$")


def exercise_dir(exercise_id):
    if not isinstance(exercise_id, str) or not _VALID_ID.match(exercise_id):
        return None
    folder = EXERCISES_DIR / exercise_id
    if not (folder / "meta.json").is_file():
        return None
    return folder


def exists(exercise_id):
    return exercise_dir(exercise_id) is not None


def list_ids():
    return sorted(p.parent.name for p in EXERCISES_DIR.glob("*/meta.json"))


def load(exercise_id):
    """Return a dict with everything about one exercise, or None if unknown."""
    folder = exercise_dir(exercise_id)
    if folder is None:
        return None
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    hints_path = folder / "hints.json"
    hints = json.loads(hints_path.read_text(encoding="utf-8")) if hints_path.is_file() else {}
    return {
        "id": meta.get("id", exercise_id),
        "title": meta.get("title", exercise_id),
        "skills": list(meta.get("skills", [])),
        "entry": meta.get("entry"),
        "demo_args": list(meta.get("demo_args", [])),
        "task": _read(folder / "task.md"),
        "solution": _read(folder / "solution.py"),
        "hints": hints,
        "folder": folder,
    }


def test_file(exercise_id):
    folder = exercise_dir(exercise_id)
    if folder is None:
        raise KeyError(exercise_id)
    return folder / "test_ex.py"


def _read(path):
    return path.read_text(encoding="utf-8") if path.is_file() else ""
