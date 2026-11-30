# Adapted from Hichem Bekka's original (legacy/analyzer.py), commit 8019cf8
#
# What changed compared to the original:
# - analyze_code() and generate_feedback() are kept (logic + German wording).
# - feedback_manager() is kept; the package itself sends all 3 levels at once
#   (the frontend keeps level 2 and 3 locked), see syntax_hint_texts().
# - The interactive CMD tutor (start_tutor) was removed: the notebook is the UI now.

import ast  # Python-Modul für die Codeanalyse



BLOCK_KEYWORDS = ("if ", "elif ", "else", "for ", "while ", "def ", "class ", "try", "except", "finally", "with ")


def _normalise_message(msg, code, lineno):
    """Python 3.9 words some syntax errors differently than 3.10+.

    Hichem's hints match the newer wording ("expected ':'", "was never closed",
    "unterminated string literal"), so older messages are mapped onto it.
    """
    msg = msg or ""
    lines = code.splitlines()
    text = lines[lineno - 1].strip() if lineno and 0 < lineno <= len(lines) else ""
    if msg == "invalid syntax" and text.startswith(BLOCK_KEYWORDS) and not text.endswith(":"):
        return "expected ':'"
    if msg.startswith("EOL while scanning string literal"):
        return "unterminated string literal"
    if msg.startswith("unexpected EOF while parsing"):
        return "'(' was never closed"
    return msg

def analyze_code(code):  # Definiert unsere Funktion mit dem Parameter code

    result = {  # Erstellt ein Dictionary für die Analyseergebnisse
        "valid": True,
        "syntax_error": None,
        "functions": [],
        "for_loops": 0,
        "while_loops": 0,
        "if_statements": 0
    }

    try:
        tree = ast.parse(code)  # Erstellt den Syntaxbaum

    except SyntaxError as error:  # Erkennt SyntaxError, IndentationError und TabError
        result["valid"] = False

        result["syntax_error"] = {   # Speichert die Details des Syntaxfehlers
            "type": type(error).__name__,  # Erkennt SyntaxError, IndentationError oder TabError
            "message": _normalise_message(error.msg, code, error.lineno),
            "line": error.lineno,
            "column": error.offset
        }

        return result

    for node in ast.walk(tree):  # Durchläuft alle Knoten des Syntaxbaums

        if isinstance(node, ast.FunctionDef):
            result["functions"].append(node.name)

        if isinstance(node, ast.For):
            result["for_loops"] += 1

        if isinstance(node, ast.While):
            result["while_loops"] += 1

        if isinstance(node, ast.If):
            result["if_statements"] += 1

    return result  # Gibt das Dictionary mit allen Ergebnissen zurück


def generate_feedback(analysis, level):  # Erstellt Feedback für eine bestimmte Stufe

    if analysis["valid"] == True:  # Prüft, ob der Code syntaktisch korrekt ist
        return "Kein Syntaxfehler gefunden."

    error = analysis["syntax_error"]

    line = error["line"]

    message = error["message"]

    error_type = error["type"]

    if "expected ':'" in message:

        if level == 1:  # Erste Feedbackstufe
            return f"Zeile {line}: Überprüfe die Schreibweise deiner Anweisung."

        elif level == 2:  # Zweite Feedbackstufe
            return f"Zeile {line}: Am Ende deiner Anweisung fehlt möglicherweise ein Zeichen."

        elif level >= 3:  # Dritte Feedbackstufe
            return f"Zeile {line}: Füge am Ende der Anweisung einen Doppelpunkt (:) hinzu."

    # Erkennt Fehler durch Tabs und Leerzeichen
    if error_type == "TabError":

        if level == 1:
            return f"Zeile {line}: Überprüfe die Einrückung deines Codes."

        elif level == 2:
            return f"Zeile {line}: Du verwendest möglicherweise unterschiedliche Einrückungsarten."

        else:
            return f"Zeile {line}: Verwende einheitlich vier Leerzeichen statt Tabs."

    # Erkennt falsche Einrückungen
    if error_type == "IndentationError":

        if level == 1:
            return f"Zeile {line}: Überprüfe die Struktur deines Codes."

        elif level == 2:
            return f"Zeile {line}: Die Einrückung einer Anweisung ist möglicherweise falsch."

        else:
            return f"Zeile {line}: Überprüfe, ob der Codeblock korrekt eingerückt ist."

    # Erkennt nicht geschlossene Klammern
    if "was never closed" in message:

        if level == 1:
            return f"Zeile {line}: Überprüfe die verwendeten Zeichen."

        elif level == 2:
            return f"Zeile {line}: Eine Klammer wurde möglicherweise nicht geschlossen."

        else:
            return f"Zeile {line}: Ergänze die fehlende schließende Klammer."

    # Erkennt nicht geschlossene Zeichenketten
    if "unterminated string literal" in message:

        if level == 1:
            return f"Zeile {line}: Überprüfe deine Zeichenkette."

        elif level == 2:
            return f"Zeile {line}: Möglicherweise fehlt ein Anführungszeichen."

        else:
            return f"Zeile {line}: Schließe die Zeichenkette mit dem passenden Anführungszeichen."

    return f"Zeile {line}: Überprüfe deinen Python-Code."  # Allgemeines Feedback


def feedback_manager(analysis, attempts):  # Wählt den Hinweis anhand der Fehlversuche

    if analysis["valid"] == True:  # Prüft, ob der Code syntaktisch gültig ist
        return "Gut gemacht! Dein Code enthält keinen Syntaxfehler."

    if attempts <= 1:
        level = 1  # allgemeinen Hinweis

    elif attempts == 2:
        level = 2  # genaueren Hinweis

    else:
        level = 3  # Wählt den konkreten Hinweis

    feedback = generate_feedback(analysis, level)  # Erstellt den passenden Hinweis

    return feedback  # Gibt den ausgewählten Hinweis zurück


# --- New in prototype 2.0 -------------------------------------------------

def syntax_hint_texts(analysis):
    """Return Hichem's three hint texts (level 1, 2, 3) for a syntax error."""
    return [generate_feedback(analysis, level) for level in (1, 2, 3)]
