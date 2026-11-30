# Adapted from Hichem Bekka's original (legacy/test_runner.py), commit 8019cf8
#
# What changed compared to the original:
# - run_tests() now takes an exercise_id and copies exercises/<id>/test_ex.py
#   (instead of the fixed test_student.py) next to the student's code (student.py)
#   in a temporary folder. Same pytest subprocess, same 15 s timeout.
# - A pytest collection error (exit code 2) caused by the student's code, e.g. a
#   TypeError in a top-level print(...), counts as "failed" with that error type,
#   because for the learner it is a runtime error, not a broken test setup.
# - Extra parsing: failed test names without the "test_ex.py::" prefix, number of
#   passed tests, the error message and the line in student.py, and for wrong
#   output the assertion message plus expected/got values (used by explainer.py).

import ast
import re
import os
import subprocess
import sys
import tempfile

from pathlib import Path

from . import exercises

TIMEOUT_SECONDS = 15


def run_tests(exercise_id, code, timeout=TIMEOUT_SECONDS):

    test_source = exercises.test_file(exercise_id)

    # Temporären Ordner für den Notebook-Code erstellen.
    with tempfile.TemporaryDirectory(prefix="jupyile_") as temp_dir:

        test_folder = Path(temp_dir)

        # Code aus der JupyterLab-Zelle speichern.
        student_file = test_folder / "student.py"
        student_file.write_text(code, encoding="utf-8")

        # Die Tests der Aufgabe in den Ordner kopieren.
        test_file = test_folder / "test_ex.py"
        test_file.write_bytes(test_source.read_bytes())

        # Tests mit dem übergebenen Studentencode ausführen.
        return execute_tests(test_folder, timeout)


def execute_tests(folder, timeout=TIMEOUT_SECONDS):

    command = [
        sys.executable,
        "-m",
        "pytest",
        "test_ex.py",
        "-v",
        "-p",
        "no:cacheprovider",
        "--color=no",  # the notebook kernel forces colour codes; they break error detection
        "--rootdir",
        str(folder),
    ]

    all_tests = _test_names(folder / "test_ex.py")

    try:

        process = subprocess.run(
            command,
            cwd=folder,
            env={k: v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "CLICOLOR_FORCE", "PY_COLORS")},
            capture_output=True,
            text=True,
            timeout=timeout
        )

    except subprocess.TimeoutExpired:

        return {
            "status": "timeout",
            "exit_code": None,
            "output": "Die Tests haben zu lange gedauert.",
            "failed_tests": [],
            "passed_count": 0,
            "total_count": len(all_tests),
            "error_type": None,
            "error_message": None,
            "error_line": None,
            "failure_details": {},
        }

    output = process.stdout + process.stderr
    error_type = detect_runtime_error(output)

    if process.returncode == 0:
        status = "passed"

    elif process.returncode == 1:
        status = "failed"

    elif process.returncode == 2 and error_type is not None:
        # Collection error: student.py crashed while being imported.
        status = "failed"

    else:
        status = "error"

    failed_tests = []
    passed_count = 0

    for line in process.stdout.splitlines():

        if " FAILED" in line or " ERROR" in line:

            marker = " FAILED" if " FAILED" in line else " ERROR"
            test_name = line.split(marker)[0]

            if "::" in test_name:
                name = test_name.split("::")[-1].strip()
                if name not in failed_tests:
                    failed_tests.append(name)

        elif " PASSED" in line and "::" in line:
            passed_count += 1

    if status == "failed" and not failed_tests:
        # Nothing ran (collection error), so every test counts as failed.
        failed_tests = list(all_tests)

    result = {
        "status": status,
        "exit_code": process.returncode,
        "output": output,
        "failed_tests": failed_tests,
        "passed_count": passed_count,
        "total_count": len(all_tests),
        "error_type": error_type,
        "error_message": detect_error_message(output, error_type),
        "error_line": detect_student_line(output) if error_type else None,
        "failure_details": parse_failure_details(process.stdout),
    }

    return result


# Order matters a little: UnboundLocalError before NameError (it is a subclass).
ERROR_TYPES = [
    "UnboundLocalError",
    "NameError",
    "TypeError",
    "IndexError",
    "ZeroDivisionError",
    "KeyError",
    "AttributeError",
    "ValueError",
    "RecursionError",
    "ImportError",
]


def detect_runtime_error(output):

    for error_type in ERROR_TYPES:

        if any(
            line.lstrip().startswith("E ")
            and f"{error_type}:" in line
            for line in output.splitlines()
        ):
            return error_type

    return None


def detect_error_message(output, error_type):
    """Text after 'TypeError: ' on the first pytest 'E' line with that error."""
    if not error_type:
        return None
    for line in output.splitlines():
        stripped = line.lstrip()
        if stripped.startswith("E ") and f"{error_type}:" in stripped:
            return stripped.split(f"{error_type}:", 1)[1].strip()
    return None


def detect_student_line(output):
    """Last line number in student.py that appears in the traceback (or None)."""
    matches = re.findall(r"student\.py:(\d+)", output)
    return int(matches[-1]) if matches else None


def parse_failure_details(stdout):
    """For each failed test: assertion message, expected and got (as text).

    pytest prints one block per failure, starting with '____ test_name ____'.
    Inside, our tests produce lines like:
        E   AssertionError: summe_bis(5) sollte 15 ergeben
        E   assert None == 15
    The left side of '==' is what the student's code returned (got), the right
    side is the expected value, because every test is written as
    `assert <call> == <expected>, "<message>"`.
    """
    details = {}
    current = None
    for line in stdout.splitlines():
        header = re.match(r"^_{3,} (test_\w+) _{3,}$", line.strip())
        if header:
            current = header.group(1)
            details[current] = {"message": None, "expected": None, "got": None}
            continue
        if current is None:
            continue
        stripped = line.lstrip()
        if not stripped.startswith("E "):
            continue
        body = stripped[1:].strip()
        if body.startswith("AssertionError:") and details[current]["message"] is None:
            details[current]["message"] = body.split(":", 1)[1].strip()
        compare = re.match(r"^assert (.+) == (.+)$", body)
        if compare and details[current]["got"] is None:
            details[current]["got"] = compare.group(1).strip()
            details[current]["expected"] = compare.group(2).strip()
        not_none = re.match(r"^assert (.+) is not None$", body)
        if not_none and details[current]["got"] is None:
            # "return" tests: assert <call> is not None
            details[current]["got"] = not_none.group(1).strip()
            details[current]["expected"] = "einen Wert (nicht None)"
    return details


def _test_names(test_path):
    """Names of the test functions in a test file (in file order)."""
    try:
        tree = ast.parse(Path(test_path).read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return []
    return [
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test")
    ]
