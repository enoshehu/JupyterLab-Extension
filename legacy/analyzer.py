

import ast  # Python-Modul für die Codeanalyse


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

    #except SyntaxError as error: 
    except SyntaxError as error:  # Erkennt SyntaxError, IndentationError und TabError
        result["valid"] = False  

        result["syntax_error"] = {   # Speichert die Details des Syntaxfehlers
            "type": type(error).__name__,  # Erkennt SyntaxError, IndentationError oder TabError
            "message": error.msg, 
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

    # NEU: Erkennt Fehler durch Tabs und Leerzeichen
    if error_type == "TabError":

        if level == 1:
            return f"Zeile {line}: Überprüfe die Einrückung deines Codes."

        elif level == 2:
            return f"Zeile {line}: Du verwendest möglicherweise unterschiedliche Einrückungsarten."


        else:
            return f"Zeile {line}: Verwende einheitlich vier Leerzeichen statt Tabs."

    # NEU: Erkennt falsche Einrückungen
    if error_type == "IndentationError":

        if level == 1:
            return f"Zeile {line}: Überprüfe die Struktur deines Codes."

        elif level == 2:
            return f"Zeile {line}: Die Einrückung einer Anweisung ist möglicherweise falsch."

        else:
            return f"Zeile {line}: Überprüfe, ob der Codeblock korrekt eingerückt ist."

    # NEU: Erkennt nicht geschlossene Klammern
    if "was never closed" in message:

        if level == 1:
            return f"Zeile {line}: Überprüfe die verwendeten Zeichen."

        elif level == 2:
            return f"Zeile {line}: Eine Klammer wurde möglicherweise nicht geschlossen."

        else:
            return f"Zeile {line}: Ergänze die fehlende schließende Klammer."

    # NEU: Erkennt nicht geschlossene Zeichenketten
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
        level = 2  #  genaueren Hinweis

    else:  
        level = 3  # Wählt den konkreten Hinweis

    feedback = generate_feedback(analysis, level)  # Erstellt den passenden Hinweis

    return feedback  # Gibt den ausgewählten Hinweis zurück


def start_tutor():  # Startet unser interaktives Lernprogramm

    attempts = 0 

    print("Willkommen beim Python Tutor!") 

    print("Gib deinen Python-Code ein.")  

    print("Schreibe ENDE in eine neue Zeile, wenn du fertig bist.") 

    while True:  # Wiederholt den Lernprozess, bis der Code gültig ist

        lines = []  

        while True:  

            line = input()  

            if line == "ENDE":  
                break  # Beendet die innere Eingabeschleife

            lines.append(line)  

        code = "\n".join(lines) 

        analysis = analyze_code(code)  

        if analysis["valid"] == True:  # Prüft, ob der Code syntaktisch gültig ist

            print("Gut gemacht! Kein Syntaxfehler gefunden.")  

            break  # Beendet den Lernprozess

        attempts += 1 

        feedback = feedback_manager(analysis, attempts)  

        print(feedback)  

        print("Versuche, deinen Code zu verbessern:")  



code = """for i in range(5)
    print(i)
"""  # Beispielcode mit fehlendem Doppelpunkt

analysis = analyze_code(code) 

if __name__ == "__main__":  # Prüft, ob diese Datei direkt gestartet wurde
    start_tutor()  # Startet den interaktiven Tutor nur dann



