"""Append-only JSON-lines log of checks and UI events.

File: $JUPYILE_LOG, or ~/.jupyile/attempts.jsonl if the variable is not set.

One line per Check:
    {"ts", "student_id", "exercise_id", "skills", "attempt", "status",
     "error_type", "seconds_on_task", "hints_opened", "p_correct", "offer_hint"}
One line per UI event (same file, recognisable by the "event" field):
    {"ts", "student_id", "exercise_id", "event": "hint_unlocked" | "view_switched",
     "level", "view"}
    feedback events (thumbs up/down) additionally carry "value": "up" | "down" and
    an optional "text".

"hints_opened" in a check line = list of hint levels the learner unlocked
(hint_unlocked events) since their previous check of the same exercise.

The log is also the memory of the student model (success/failure counts) and
of the attempt counter, so it is read back here as well.
"""

import json
import os
import time
from pathlib import Path


def log_path():
    custom = os.environ.get("JUPYILE_LOG")
    if custom:
        return Path(custom).expanduser()
    return Path.home() / ".jupyile" / "attempts.jsonl"


def append(entry):
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    line = dict(entry)
    line.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%S%z"))
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(line, ensure_ascii=False) + "\n")


def read_all():
    """All log lines as dicts. Broken lines are skipped, a missing file is empty."""
    path = log_path()
    if not path.is_file():
        return []
    entries = []
    with path.open(encoding="utf-8") as handle:
        for raw in handle:
            raw = raw.strip()
            if not raw:
                continue
            try:
                item = json.loads(raw)
            except ValueError:
                continue
            if isinstance(item, dict):
                entries.append(item)
    return entries


def checks(entries, student_id, exercise_id=None):
    """Check lines (not events) of one student, optionally for one exercise."""
    return [
        e for e in entries
        if "event" not in e
        and e.get("student_id") == student_id
        and (exercise_id is None or e.get("exercise_id") == exercise_id)
    ]


def next_attempt(entries, student_id, exercise_id):
    return len(checks(entries, student_id, exercise_id)) + 1


def hints_opened_since_last_check(entries, student_id, exercise_id):
    levels = []
    for e in entries:
        if e.get("student_id") != student_id or e.get("exercise_id") != exercise_id:
            continue
        if "event" not in e:
            levels = []  # a check resets the window
        elif e.get("event") == "hint_unlocked" and e.get("level") is not None:
            levels.append(e.get("level"))
    return levels
