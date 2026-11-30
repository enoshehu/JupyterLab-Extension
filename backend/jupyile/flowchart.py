"""Turn Python code into a Mermaid flowchart ("flowchart TD").

Shapes (Mermaid syntax in brackets):
    assignment / other statement   rectangle      L2["summe = 0"]
    print(...)                     parallelogram  L6[/"print(x)"/]
    if / elif / while condition    diamond        L3{"punkte >= 90?"}   edges "Ja" / "Nein"
    for loop                       diamond        L3{"weitere Elemente in range(1, n + 1)?"}
                                                  with a back edge from the end of the body
    function definition            subgraph with a start node  L1[["summe_bis(n)"]]
    return                         stadium        L5(["return summe"])

Node ids are "L<line number>" (plus "_2", "_3" if one line holds several
statements), so the frontend can highlight the node of the line that is
running. highlight() turns a trace (see tracer.py) into executed_lines and
taken_edges (consecutive lines that are an actual edge of the chart).
"""

import ast

MAX_LABEL = 40


def escape_label(text):
    """Shorten to MAX_LABEL characters and escape characters Mermaid would misread."""
    text = " ".join(str(text).split())  # one line, single spaces
    if len(text) > MAX_LABEL:
        text = text[: MAX_LABEL - 1] + "…"
    # '#' first, because the entity codes themselves start with '#'.
    for char, code in (("#", "#35;"), ('"', "#34;"), ("<", "#60;"),
                       (">", "#62;"), ("`", "#96;")):
        text = text.replace(char, code)
    return text


def _src(node):
    """Source text of an AST node (first line only)."""
    try:
        text = ast.unparse(node)
    except Exception:
        text = type(node).__name__
    return text.splitlines()[0] if text else ""


def _is_print(stmt):
    return (isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call)
            and isinstance(stmt.value.func, ast.Name) and stmt.value.func.id == "print")


class _Builder:
    def __init__(self):
        self.groups = []          # list of (subgraph title or None, [node lines])
        self.current = None       # node lines of the group being filled
        self.edges = []           # (src, dst, label or None)
        self.used_ids = set()
        self.line_to_node = {}
        self.functions = []       # (start id, first body id, set of body lines)

    # -- nodes and edges ---------------------------------------------------
    def node(self, lineno, shape, label):
        base = f"L{lineno}"
        node_id, n = base, 2
        while node_id in self.used_ids:
            node_id, n = f"{base}_{n}", n + 1
        self.used_ids.add(node_id)
        self.line_to_node.setdefault(lineno, node_id)
        text = escape_label(label)
        open_, close = {
            "rect": ('["', '"]'),
            "print": ('[/"', '"/]'),
            "diamond": ('{"', '"}'),
            "stadium": ('(["', '"])'),
            "start": ('[["', '"]]'),
        }[shape]
        self.current.append(f"{node_id}{open_}{text}{close}")
        return node_id

    def edge(self, src, dst, label=None):
        if src and dst:
            self.edges.append((src, dst, label))

    def connect(self, exits, dst):
        for src, label in exits:
            self.edge(src, dst, label)

    # -- statements --------------------------------------------------------
    def block(self, stmts, loop=None):
        """Build a list of statements. Returns (entry id, open exits)."""
        entry, pending = None, []
        for stmt in stmts:
            s_entry, s_exits = self.stmt(stmt, loop)
            if s_entry is None:
                continue
            if entry is None:
                entry = s_entry
            self.connect(pending, s_entry)
            pending = s_exits
        return entry, pending

    def stmt(self, stmt, loop):
        line = stmt.lineno

        if isinstance(stmt, ast.Return):
            node_id = self.node(line, "stadium", _src(stmt))
            return node_id, []  # nothing follows a return

        if isinstance(stmt, ast.If):
            head = self.node(line, "diamond", _src(stmt.test) + "?")
            body_entry, body_exits = self.block(stmt.body, loop)
            self.edge(head, body_entry, "Ja")
            exits = list(body_exits)
            if stmt.orelse:  # else, or an elif (= an If inside orelse)
                else_entry, else_exits = self.block(stmt.orelse, loop)
                self.edge(head, else_entry, "Nein")
                exits += else_exits
            else:
                exits.append((head, "Nein"))
            return head, exits

        if isinstance(stmt, (ast.For, ast.While)):
            if isinstance(stmt, ast.For):
                label = f"weitere Elemente in {_src(stmt.iter)}?"
            else:
                label = _src(stmt.test) + "?"
            head = self.node(line, "diamond", label)
            ctx = {"head": head, "breaks": []}
            body_entry, body_exits = self.block(stmt.body, ctx)
            self.edge(head, body_entry, "Ja")
            self.connect(body_exits, head)  # back edge: next round
            exits = [(head, "Nein")]
            if stmt.orelse:
                else_entry, else_exits = self.block(stmt.orelse, loop)
                self.edge(head, else_entry, "Nein")
                exits = list(else_exits)
            return head, exits + ctx["breaks"]

        if isinstance(stmt, ast.Break):
            node_id = self.node(line, "rect", "break")
            if loop:
                loop["breaks"].append((node_id, None))
                return node_id, []
            return node_id, [(node_id, None)]

        if isinstance(stmt, ast.Continue):
            node_id = self.node(line, "rect", "continue")
            if loop:
                self.edge(node_id, loop["head"])
                return node_id, []
            return node_id, [(node_id, None)]

        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            # A def inside a function: one box, body not drawn.
            node_id = self.node(line, "rect", f"def {stmt.name}(...)")
            return node_id, [(node_id, None)]

        if _is_print(stmt):
            node_id = self.node(line, "print", _src(stmt))
            return node_id, [(node_id, None)]

        body = getattr(stmt, "body", None)
        if isinstance(body, list) and body:
            # with / try / class: header box, then the body in order.
            header = _src(stmt).split(":")[0] if not isinstance(stmt, ast.Try) else "try"
            node_id = self.node(line, "rect", header)
            body_entry, body_exits = self.block(body, loop)
            if body_entry is None:
                return node_id, [(node_id, None)]
            self.edge(node_id, body_entry)
            return node_id, body_exits

        # Assignments, expressions, calls, pass, imports, ...
        node_id = self.node(line, "rect", _src(stmt))
        return node_id, [(node_id, None)]

    # -- whole module ------------------------------------------------------
    def module(self, tree):
        top_level = []
        for stmt in tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                self.function(stmt)
            else:
                top_level.append(stmt)
        if top_level:
            self.current = []
            self.groups.append((None, self.current))
            self.block(top_level)

    def function(self, fdef):
        self.current = []
        self.groups.append((fdef.name, self.current))
        args = ", ".join(a.arg for a in fdef.args.args)
        start = self.node(fdef.lineno, "start", f"{fdef.name}({args})")
        body_entry, _ = self.block(fdef.body)
        self.edge(start, body_entry)
        body_lines = {
            n.lineno for s in fdef.body for n in ast.walk(s) if hasattr(n, "lineno")
        }
        self.functions.append((start, body_entry, body_lines))

    def render(self):
        out = ["flowchart TD"]
        for title, nodes in self.groups:
            if title is None:
                out += [f"    {n}" for n in nodes]
            else:
                out.append(f'    subgraph F_{title}["Funktion {escape_label(title)}"]')
                out.append("        direction TB")
                out += [f"        {n}" for n in nodes]
                out.append("    end")
        for src, dst, label in self.edges:
            if label:
                out.append(f"    {src} -->|{label}| {dst}")
            else:
                out.append(f"    {src} --> {dst}")
        return "\n".join(out)


def build(code):
    """Return (mermaid text, builder) for `code`. Raises SyntaxError on bad code."""
    builder = _Builder()
    builder.module(ast.parse(code))
    return builder.render(), builder


def to_mermaid(code):
    return build(code)[0]


def highlight(builder, steps):
    """executed_lines and taken_edges for a trace (list of steps with "line")."""
    executed = [step["line"] for step in steps]
    edge_set = {(src, dst) for src, dst, _ in builder.edges}
    taken, seen = [], set()

    def add(pair):
        if pair in edge_set and pair not in seen:
            seen.add(pair)
            taken.append([pair[0], pair[1]])

    previous = None
    for line in executed:
        # Entering a function: draw the edge from its start node.
        for start, first, body_lines in builder.functions:
            if first and line in body_lines and (previous is None or previous not in body_lines):
                if builder.line_to_node.get(line) == first:
                    add((start, first))
        if previous is not None:
            a = builder.line_to_node.get(previous)
            b = builder.line_to_node.get(line)
            if a and b:
                add((a, b))
        previous = line
    return {"executed_lines": executed, "taken_edges": taken}


def flowchart_with_trace(code, steps):
    """The contract's visual.flowchart block."""
    mermaid, builder = build(code)
    result = {"mermaid": mermaid}
    result.update(highlight(builder, steps))
    return result
