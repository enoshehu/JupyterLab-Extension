# Adapted from Hichem Bekka's original (legacy/test_feedback.py), commit 8019cf8
#
# What changed compared to the original:
# - Same order of checks: passed -> not failed -> runtime error type -> failing
#   test names -> general hint. His NameError texts are kept word for word.
# - Runtime errors: more error types, written in the same 3-level style
#   (general -> more precise -> concrete). An exercise can override them in
#   its hints.json ("errors" section), e.g. ex01 for the int + str TypeError.
# - Failing tests: the hard-coded test_add / test_negative_numbers hints moved
#   into each exercise's hints.json ("tests" section, keyed by test name).

# Generic runtime-error hints: error type -> [level 1, level 2, level 3]
ERROR_HINTS = {
    # Hichem's original wording
    "NameError": [
        "Überprüfe die Variablen, die du in deinem Code verwendest.",
        "Eine Variable wird verwendet, bevor sie definiert wurde.",
        "Überprüfe die Schreibweise deiner Variablennamen und definiere sie vor ihrer Verwendung.",
    ],
    "UnboundLocalError": [
        "Überprüfe die Variablen in deiner Funktion.",
        "Eine Variable wird in der Funktion benutzt, bevor sie dort einen Wert bekommt.",
        "Gib der Variable am Anfang der Funktion einen Startwert, z. B. summe = 0.",
    ],
    "TypeError": [
        "Überprüfe, welche Datentypen du miteinander verbindest.",
        "Du verbindest möglicherweise eine Zahl (int) mit einem Text (str).",
        "Wandle die Zahl mit str(...) in Text um, bevor du sie mit + an einen Text hängst.",
    ],
    "IndexError": [
        "Überprüfe, auf welche Stelle deiner Liste du zugreifst.",
        "Du greifst möglicherweise auf eine Stelle zu, die es in der Liste nicht gibt.",
        "Denk daran: Die erste Stelle hat den Index 0, die letzte len(liste) - 1.",
    ],
    "ZeroDivisionError": [
        "Überprüfe deine Rechnungen.",
        "Irgendwo wird durch 0 geteilt.",
        "Prüfe vor dem Teilen mit if, ob der Teiler 0 ist.",
    ],
    "KeyError": [
        "Überprüfe, auf welche Schlüssel du in deinem Dictionary zugreifst.",
        "Ein Schlüssel, den du verwendest, existiert im Dictionary nicht.",
        "Überprüfe die Schreibweise des Schlüssels oder prüfe mit `in`, ob er existiert.",
    ],
    "AttributeError": [
        "Überprüfe die Methoden, die du aufrufst.",
        "Dieser Datentyp hat die verwendete Methode oder Eigenschaft nicht.",
        "Überprüfe die Schreibweise und den Datentyp der Variable vor dem Punkt.",
    ],
    "ValueError": [
        "Überprüfe die Werte, die du umwandelst.",
        "Ein Wert hat nicht das Format, das die Funktion erwartet.",
        "int(...) funktioniert nur mit Text, der wirklich eine ganze Zahl ist, z. B. \"42\".",
    ],
    "RecursionError": [
        "Überprüfe, ob sich deine Funktion selbst aufruft.",
        "Deine Funktion ruft sich immer wieder selbst auf und hört nie auf.",
        "Benutze statt eines Selbstaufrufs eine Schleife oder baue eine Abbruchbedingung ein.",
    ],
    "ImportError": [
        "Überprüfe den Namen deiner Funktion.",
        "Die Tests finden die Funktion aus der Aufgabe nicht.",
        "Schreibe die Funktion genau mit dem Namen aus der Aufgabenstellung (def ...).",
    ],
}

GENERAL_HINTS = [
    "Überprüfe deine Funktion und versuche es erneut.",
    "Vergleiche dein Ergebnis mit dem Beispiel in der Aufgabenstellung.",
    "Geh deinen Code Zeile für Zeile durch und schreib dir die Werte der Variablen auf.",
]


def generate_test_feedback(test_result, level, exercise_hints=None):  # Erstellt Hinweise anhand der Testergebnisse

    exercise_hints = exercise_hints or {}

    if test_result["status"] == "passed":
        return "Gut gemacht! Alle Tests bestanden."

    if test_result["status"] != "failed":
        return "Die Tests konnten nicht erfolgreich ausgeführt werden."

    index = min(max(level, 1), 3) - 1

    error_type = test_result.get("error_type")  # Holt den erkannten Laufzeitfehler

    if error_type:
        # Exercise-specific wording first, then the generic table.
        specific = exercise_hints.get("errors", {}).get(error_type)
        if specific:
            return specific[index]
        if error_type in ERROR_HINTS:
            return ERROR_HINTS[error_type][index]

    failed_tests = test_result.get("failed_tests", [])  # Liest die Namen der fehlgeschlagenen Tests

    # hints.json lists tests in priority order (e.g. "returns None" first,
    # because it explains every other red test as well).
    for test_name, texts in exercise_hints.get("tests", {}).items():
        if any(test_name == name for name in failed_tests):
            return texts[index]

    default = exercise_hints.get("default") or GENERAL_HINTS
    return default[index]  # Allgemeiner Hinweis


def hint_key(test_result, exercise_hints=None):
    """Which hint was chosen (for the log/explainer): error type or test name."""
    exercise_hints = exercise_hints or {}
    if test_result.get("error_type"):
        return test_result["error_type"]
    for test_name in exercise_hints.get("tests", {}):
        if test_name in test_result.get("failed_tests", []):
            return test_name
    return None


def failed_hint_texts(test_result, exercise_hints=None):
    """All three levels for a failed test run."""
    return [generate_test_feedback(test_result, level, exercise_hints) for level in (1, 2, 3)]
