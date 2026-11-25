

import subprocess
import sys
import tempfile

from pathlib import Path


def run_tests(code=None):

    folder = Path(__file__).resolve().parent

    # Wenn kein Code übergeben wird, wie bisher lokal testen.
    if code is None:
        return execute_tests(folder)

    # Temporären Ordner für den Notebook-Code erstellen.
    with tempfile.TemporaryDirectory() as temp_dir:

        test_folder = Path(temp_dir)

        # Code aus der JupyterLab-Zelle speichern.
        student_file = test_folder / "student.py"
        student_file.write_text(code, encoding="utf-8")

        # Unsere vorhandenen Tests in den Ordner kopieren.
        original_tests = folder / "test_student.py"
        test_file = test_folder / "test_student.py"

        test_file.write_bytes(original_tests.read_bytes())

        # Tests mit dem übergebenen Studentencode ausführen.
        return execute_tests(test_folder)


def execute_tests(folder):

    command = [
        sys.executable,
        "-m",
        "pytest",
        "test_student.py",
        "-v",
        "-p",
        "no:cacheprovider"
    ]

    try:

        process = subprocess.run(
            command,
            cwd=folder,
            capture_output=True,
            text=True,
            timeout=15
        )

    except subprocess.TimeoutExpired:

        return {
            "status": "timeout",
            "exit_code": None,
            "output": "Die Tests haben zu lange gedauert.",
            "failed_tests": [],
            "error_type": None
        }

    if process.returncode == 0:
        status = "passed"

    elif process.returncode == 1:
        status = "failed"

    else:
        status = "error"

    output = process.stdout + process.stderr

    failed_tests = []

    for line in process.stdout.splitlines():

        if " FAILED" in line:

            test_name = line.split(" FAILED")[0]

            if "::" in test_name:
                failed_tests.append(test_name)

    result = {
        "status": status,
        "exit_code": process.returncode,
        "output": output,
        "failed_tests": failed_tests,
        "error_type": detect_runtime_error(output)
    }

    return result


def detect_runtime_error(output):

    error_types = [
        "NameError",
        "TypeError",
        "IndexError",
        "ZeroDivisionError",
        "KeyError",
        "AttributeError",
        "ValueError"
    ]

    for error_type in error_types:

        if any(
            line.lstrip().startswith("E ")
            and f"{error_type}:" in line
            for line in output.splitlines()
        ):
            return error_type

    return None


if __name__ == "__main__":

    result = run_tests()

    print("Status:", result["status"])
    print("Exit-Code:", result["exit_code"])
    print(result["output"])
    print("Fehlgeschlagene Tests:", result["failed_tests"])
    print("Fehlertyp:", result["error_type"])
