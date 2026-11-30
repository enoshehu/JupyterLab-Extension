
import ast  # Importiert das Modul zur Analyse von Python-Code

from analyzer import analyze_code, generate_feedback

from test_runner import run_tests

from test_feedback import generate_test_feedback


def check_student(code, attempts=1):
    # Prüft den Studentencode und berücksichtigt die Fehlversuche

    analysis = analyze_code(code)  # Analysiert zuerst die Python-Syntax

    if analysis["valid"] == False:
        # Prüft, ob ein Syntaxfehler gefunden wurde

        feedback = generate_feedback(analysis, min(attempts, 3))

        return {
            "status": "syntax_error",
            "feedback": feedback
        }

    tests = run_tests(code)  # Startet Pytest, wenn die Syntax gültig ist

    if tests["status"] == "passed":

        feedback = "Gut gemacht! Alle Tests bestanden."

    elif tests["status"] == "failed":

        feedback = generate_test_feedback(tests, min(attempts, 3))

    else:

        feedback = "Die Tests konnten nicht erfolgreich abgeschlossen werden."

    return {
        "status": tests["status"],
        "feedback": feedback,
        "test_output": tests["output"]
    }


def get_code_structure(code):
    # Ermittelt die Struktur des Python-Codes

    try:

        tree = ast.parse(code)

        return ast.dump(tree, include_attributes=False)

    except SyntaxError:

        return code


def main():
    # Startet das bisherige CMD-Programm

    from pathlib import Path

    student_file = Path(__file__).resolve().parent / "student.py"

    attempts = 0
    previous_code = None

    while True:

        input(
            "Bearbeite student.py, speichere die Datei "
            "und drücke Enter..."
        )

        code = student_file.read_text(encoding="utf-8")

        if get_code_structure(code) == previous_code:

            print("Du hast deinen Code noch nicht verändert.")

            continue

        previous_code = get_code_structure(code)

        attempts += 1

        result = check_student(code, attempts)

        print("Versuch:", attempts)

        print("Status:", result["status"])

        print("Feedback:", result["feedback"])

        if result["status"] == "passed":

            print("Aufgabe erfolgreich gelöst!")

            break


if __name__ == "__main__":
    main()
