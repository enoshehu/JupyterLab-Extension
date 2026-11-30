"""Record a step-by-step trace of the learner's (already passing) code.

How it works: Python can call a function of ours before every line it runs
(sys.settrace). We compile the learner's code under the file name "<student>"
and only record lines from that "file", so test code and library code are
invisible. For every line we store:
    line    the line number that is ABOUT to run
    locals  the learner's variables at that moment (repr, max 60 characters;
            no __dunder__ names, modules, functions or classes)
    stdout  everything printed so far

Safety nets: at most MAX_STEPS steps (then "truncated": true) and at most
TIME_LIMIT seconds. The code only runs here after the tests passed in a
separate process, so endless loops are already unlikely.

If the exercise has an entry function (meta.json "entry") and the code never
calls it at top level, we call it once with meta.json "demo_args", e.g.
summe_bis(4), so the loop inside actually runs.
"""

import ast
import builtins
import io
import sys
import time
import types
from contextlib import redirect_stdout

FILENAME = "<student>"
MAX_STEPS = 500
TIME_LIMIT = 3.0
REPR_LIMIT = 60


class _StopTrace(BaseException):
    """Raised inside the trace function to stop the learner's code.

    BaseException, so a learner's `except Exception:` cannot swallow it.
    """


def short_repr(value, limit=REPR_LIMIT):
    try:
        text = repr(value)
    except Exception:  # a broken __repr__ must not break the trace
        text = "<?>"
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _visible_locals(frame_locals):
    shown = {}
    for name, value in frame_locals.items():
        if name.startswith("__"):
            continue
        if isinstance(value, (types.ModuleType, types.FunctionType,
                              types.BuiltinFunctionType, type)):
            continue
        shown[name] = short_repr(value)
    return shown


def calls_at_top_level(code, function_name):
    """True if a top-level statement (outside any def) calls function_name."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return False
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            continue
        for node in ast.walk(stmt):
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == function_name):
                return True
    return False


def trace_code(code, entry=None, demo_args=None, max_steps=MAX_STEPS,
               time_limit=TIME_LIMIT):
    """Run `code` and return {"code_lines", "truncated", "steps", "error"}."""
    steps = []
    frames = []   # parallel to steps: which function call (frame) a step belongs to
    frame_ids = {}
    state = {"truncated": False}
    out = io.StringIO()
    started = time.monotonic()

    def tracer(frame, event, arg):
        if frame.f_code.co_filename != FILENAME:
            return None  # do not trace into other files
        if event == "call":
            frame_ids[id(frame)] = len(frame_ids)
        if event == "line":
            if len(steps) >= max_steps:
                state["truncated"] = True
                raise _StopTrace()
            if time.monotonic() - started > time_limit:
                state["truncated"] = True
                raise _StopTrace()
            steps.append({
                "line": frame.f_lineno,
                "locals": _visible_locals(frame.f_locals),
                "stdout": out.getvalue(),
            })
            frames.append(frame_ids.get(id(frame), -1))
        return tracer

    # Fresh namespace; input() returns "" so a stray input() cannot block the kernel.
    safe_builtins = dict(vars(builtins))
    safe_builtins["input"] = lambda prompt="": ""
    namespace = {"__name__": "__student__", "__builtins__": safe_builtins}
    error = None

    compiled = compile(code, FILENAME, "exec")
    previous = sys.gettrace()
    try:
        with redirect_stdout(out):
            sys.settrace(tracer)
            try:
                exec(compiled, namespace)
                if entry and not calls_at_top_level(code, entry) and callable(namespace.get(entry)):
                    namespace[entry](*(demo_args or []))
            finally:
                sys.settrace(previous)
    except _StopTrace:
        pass
    except Exception as exc:  # keep the steps recorded so far
        error = f"{type(exc).__name__}: {exc}"

    return {
        "code_lines": code.splitlines(),
        "truncated": state["truncated"],
        "steps": steps,
        "error": error,
        "final_stdout": out.getvalue(),  # for the narration of a last print()
        "frames": frames,  # internal: frame id per step, used by narration.py
    }
