"""One plain-German sentence per trace step ("narration"), built by rules.

Example (mockup page 8, line `summe = summe + i` inside `for i in range(1, 4)`):
    "Durchlauf 2 von 3: i ist jetzt 2. Gleich wird 1 + 2 gerechnet."

Safety: we never run the learner's code again here. We only combine
    - the code's structure (ast) and
    - the values the tracer already recorded (their repr strings).
Loop lengths like range(1, n + 1) are worked out by a tiny calculator that only
knows whole numbers and + - * //, with values read back via ast.literal_eval.

Which branch an if took is read from the NEXT recorded step (did Python go
into the indented block or not), not by evaluating the condition.
"""

import ast


def trace_title(code):
    """Card title: mention the loop if there is one."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return "So läuft dein Code"
    has_loop = any(isinstance(n, (ast.For, ast.While)) for n in ast.walk(tree))
    return "So läuft deine Schleife" if has_loop else "So läuft dein Code"


# -- small helpers ------------------------------------------------------------

def _value(text):
    """Python value of a recorded repr string, or None if it is not a literal."""
    try:
        return ast.literal_eval(text)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return None


def _int_expr(node, local_vars):
    """Whole-number value of a simple expression, or None (no eval of code!)."""
    if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.Name) and node.id in local_vars:
        value = _value(local_vars[node.id])
        return value if isinstance(value, int) and not isinstance(value, bool) else None
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        inner = _int_expr(node.operand, local_vars)
        return -inner if inner is not None else None
    if isinstance(node, ast.BinOp):
        left, right = _int_expr(node.left, local_vars), _int_expr(node.right, local_vars)
        if left is None or right is None:
            return None
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.FloorDiv) and right != 0:
            return left // right
    return None


def _loop_length(iter_node, local_vars):
    """Number of rounds of a for loop, if we can tell without running code."""
    if (isinstance(iter_node, ast.Call) and isinstance(iter_node.func, ast.Name)
            and iter_node.func.id == "range" and 1 <= len(iter_node.args) <= 3
            and not iter_node.keywords):
        args = [_int_expr(a, local_vars) for a in iter_node.args]
        if None in args or (len(args) == 3 and args[2] == 0):
            return None
        return len(range(*args))
    if isinstance(iter_node, (ast.List, ast.Tuple, ast.Set)):
        return len(iter_node.elts)
    if isinstance(iter_node, ast.Constant) and isinstance(iter_node.value, str):
        return len(iter_node.value)
    if isinstance(iter_node, ast.Name) and iter_node.id in local_vars:
        value = _value(local_vars[iter_node.id])
        if isinstance(value, (list, tuple, str, dict, set)):
            return len(value)
    return None


class _Substitute(ast.NodeTransformer):
    """Replace variable names by their recorded values (text only)."""

    def __init__(self, local_vars):
        self.local_vars = local_vars
        self.replaced = 0
        self.missing = 0

    def visit_Call(self, node):
        # keep function names (print, str, len, ...), substitute the arguments
        node.args = [self.visit(a) for a in node.args]
        node.keywords = [self.visit(k) for k in node.keywords]
        return node

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            if node.id in self.local_vars:
                self.replaced += 1
                return ast.copy_location(ast.Name(id=self.local_vars[node.id], ctx=ast.Load()), node)
            self.missing += 1
        return node


def _substituted(expr, local_vars):
    """(text with values filled in, all names known?)"""
    import copy
    sub = _Substitute(local_vars)
    try:
        text = ast.unparse(sub.visit(copy.deepcopy(expr)))
    except Exception:
        return None, False
    return text, sub.missing == 0 and sub.replaced > 0


def _src(node):
    try:
        return ast.unparse(node)
    except Exception:
        return "?"


_OP_TEXT = {ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.FloorDiv: "//",
            ast.Mod: "%", ast.Pow: "**"}


# -- structure of the code ------------------------------------------------------

class _Structure:
    def __init__(self, tree):
        self.stmt_at = {}     # line -> first statement starting on that line
        self.loops = []       # (loop node, set of body lines)
        self.function_at = {}  # def line -> name (module-level defs)
        for node in ast.walk(tree):
            if isinstance(node, ast.stmt):
                self.stmt_at.setdefault(node.lineno, node)
            if isinstance(node, (ast.For, ast.While)):
                self.loops.append((node, _lines(node.body)))

    def loops_around(self, line):
        """Loops whose body contains `line`, innermost last."""
        found = [(n, body) for n, body in self.loops if line in body]
        return sorted(found, key=lambda item: item[0].lineno)


def _lines(stmts):
    return {n.lineno for s in stmts for n in ast.walk(s) if hasattr(n, "lineno")}


# -- main ------------------------------------------------------------------------

def narrate(code, steps, final_stdout="", frames=None):
    """List with one sentence (or None) per step.

    frames: frame id per step (from tracer). With it, "the next step" means the next
    step of the SAME function call, so a call inside a loop header (for x in f():)
    does not confuse the round counting.
    """
    if frames is None or len(frames) != len(steps):
        frames = [0] * len(steps)
    try:
        structure = _Structure(ast.parse(code))
    except SyntaxError:
        return [None] * len(steps)

    loop_state = {}  # loop line -> {"count": k, "n": n or None}
    sentences = []
    for index, step in enumerate(steps):
        line, local_vars = step["line"], step.get("locals", {})
        prev_line = next(
            (steps[j]["line"] for j in range(index - 1, -1, -1) if frames[j] == frames[index]), None)
        next_step = next(
            (steps[j] for j in range(index + 1, len(steps)) if frames[j] == frames[index]), None)
        next_line = next_step["line"] if next_step else None

        # Loop bookkeeping happens at the loop's own line.
        for loop, body in structure.loops:
            if loop.lineno != line:
                continue
            if prev_line not in body:  # coming from outside: a fresh run of the loop
                n = _loop_length(loop.iter, local_vars) if isinstance(loop, ast.For) else None
                loop_state[line] = {"count": 0, "n": n}
            if next_line in body:
                loop_state[line]["count"] += 1

        # What a print on this line adds: the first later stdout that differs
        # (the print finishes only after any function call inside it returns).
        printed_after = final_stdout
        for later in steps[index + 1:]:
            if later.get("stdout", "") != step.get("stdout", ""):
                printed_after = later["stdout"]
                break
        try:
            text = _sentence(structure, step, next_step, line, local_vars, loop_state, printed_after)
        except Exception:
            text = None  # narration is a bonus, never a reason to fail
        sentences.append(text)
    return sentences


def _sentence(structure, step, next_step, line, local_vars, loop_state, printed_after):
    parts = []
    stmt = structure.stmt_at.get(line)
    next_line = next_step["line"] if next_step else None

    # Prefix for lines inside a loop body: which round, loop variable value.
    around = structure.loops_around(line)
    if around:
        loop, _ = around[-1]
        state = loop_state.get(loop.lineno)
        if state and state["count"]:
            prefix = f"Durchlauf {state['count']}"
            if state["n"] is not None:
                prefix += f" von {state['n']}"
            if isinstance(loop, ast.For) and isinstance(loop.target, ast.Name) \
                    and loop.target.id in local_vars:
                prefix += f": {loop.target.id} ist jetzt {local_vars[loop.target.id]}."
            else:
                prefix += "."
            parts.append(prefix)

    if stmt is None:
        parts.append(f"Zeile {line} wird ausgeführt.")
        return " ".join(parts)

    if isinstance(stmt, ast.For):
        state = loop_state.get(line, {})
        if next_line is not None and any(next_line in body for n, body in structure.loops if n is stmt):
            target = _src(stmt.target)
            text = f"Die Schleife holt den nächsten Wert aus {_src(stmt.iter)} für {target}"
            if state.get("n") is not None:
                text += f" (Durchlauf {state['count']} von {state['n']})"
            parts.append(text + ".")
        else:
            parts.append(f"Keine weiteren Elemente in {_src(stmt.iter)} – die Schleife ist fertig.")

    elif isinstance(stmt, ast.While):
        cond = _src(stmt.test)
        filled, _ = _substituted(stmt.test, local_vars)
        cond = f"{cond} (also {filled})" if filled and filled != cond else cond
        if next_line is not None and any(next_line in body for n, body in structure.loops if n is stmt):
            parts.append(f"Die Bedingung {cond} ist True, also läuft die Schleife noch eine Runde.")
        else:
            parts.append(f"Die Bedingung {cond} ist False, also ist die Schleife fertig.")

    elif isinstance(stmt, ast.If):
        cond = _src(stmt.test)
        filled, _ = _substituted(stmt.test, local_vars)
        shown = f"{cond} (also {filled})" if filled and filled != cond else cond
        if next_line is not None and next_line in _lines(stmt.body):
            parts.append(f"Die Bedingung {shown} ist True, also wird der eingerückte Block ausgeführt.")
        else:
            if len(stmt.orelse) == 1 and isinstance(stmt.orelse[0], ast.If):
                where = "bei elif"
            elif stmt.orelse:
                where = "bei else"
            else:
                where = "nach dem if"
            parts.append(f"Die Bedingung {shown} ist False, also geht es {where} weiter.")

    elif isinstance(stmt, ast.Return):
        if stmt.value is None:
            parts.append("Die Funktion ist fertig und gibt nichts (None) zurück.")
        elif isinstance(stmt.value, ast.Name) and stmt.value.id in local_vars:
            parts.append(f"Die Funktion gibt {local_vars[stmt.value.id]} zurück.")
        elif isinstance(stmt.value, ast.Constant):
            parts.append(f"Die Funktion gibt {_src(stmt.value)} zurück.")
        else:
            filled, known = _substituted(stmt.value, local_vars)
            if known:
                parts.append(f"Die Funktion rechnet {filled} und gibt das Ergebnis zurück.")
            else:
                parts.append(f"Die Funktion gibt den Wert von {_src(stmt.value)} zurück.")

    elif isinstance(stmt, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
        parts.append(_assignment(stmt, local_vars))

    elif (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
          and isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "print"):
        printed = printed_after[len(step.get("stdout", "")):].rstrip("\n")
        parts.append(f"Ausgabe: {printed}" if printed else "Gleich wird etwas ausgegeben.")

    elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        parts.append(f"Python merkt sich die Funktion {stmt.name}. Sie läuft erst, wenn sie aufgerufen wird.")

    elif isinstance(stmt, ast.Expr):
        parts.append(f"{_src(stmt.value)} wird ausgeführt.")

    else:
        parts.append(f"Zeile {line} wird ausgeführt.")

    return " ".join(parts)


def _assignment(stmt, local_vars):
    if isinstance(stmt, ast.AugAssign):
        target, value = stmt.target, stmt.value
        op = _OP_TEXT.get(type(stmt.op), "?")
        combined = ast.BinOp(left=ast.Name(id=_src(target), ctx=ast.Load()), op=stmt.op, right=value)
        filled, known = _substituted(combined, local_vars)
        if known:
            return f"Gleich wird {filled} gerechnet ({_src(target)} {op}= {_src(value)})."
        return f"{_src(target)} wird um {_src(value)} verändert."

    target = stmt.targets[0] if isinstance(stmt, ast.Assign) else stmt.target
    value = stmt.value
    name = _src(target)
    if value is None:
        return f"{name} wird angelegt."
    if isinstance(value, ast.Constant):
        return f"{name} bekommt den Wert {_src(value)}."
    filled, known = _substituted(value, local_vars)
    if known and isinstance(value, (ast.BinOp, ast.BoolOp, ast.Compare, ast.UnaryOp)):
        return f"Gleich wird {filled} gerechnet."
    if known:
        return f"{name} bekommt den Wert von {filled}."
    return f"{name} bekommt einen neuen Wert: {_src(value)}."
