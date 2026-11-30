
def generate_test_feedback(test_result, level):  # Erstellt Hinweise anhand der Testergebnisse

    if test_result["status"] == "passed":  
        return "Gut gemacht! Alle Tests bestanden."

    if test_result["status"] != "failed":  
        return "Die Tests konnten nicht erfolgreich ausgeführt werden."
    
    error_type = test_result.get("error_type")  # Holt den erkannten Laufzeitfehler

    if error_type == "NameError": 

        if level == 1:  
            return "Überprüfe die Variablen, die du in deinem Code verwendest."

        elif level == 2:  
            return "Eine Variable wird verwendet, bevor sie definiert wurde."

        else:  
            return "Überprüfe die Schreibweise deiner Variablennamen und definiere sie vor ihrer Verwendung."


    failed_tests = test_result.get("failed_tests", [])  # Liest die Namen der fehlgeschlagenen Tests

    if any("test_negative_numbers" in name for name in failed_tests): 

        if level == 1: 
            return "Überprüfe, ob deine Funktion auch mit negativen Zahlen funktioniert."

        elif level == 2:  
            return "Teste deine Funktion mit zwei negativen Zahlen und überprüfe das Ergebnis."

        elif level >= 3:  
            return "Bei add(-2, -3) erwarten wir -5. Überprüfe deine Rechenoperation."

    if any("test_add" in name for name in failed_tests):  

        if level == 1:  
            return "Überprüfe, ob deine Funktion die richtigen Ergebnisse liefert."

        elif level == 2:  
            return "Überprüfe die mathematische Operation zwischen a und b."

        elif level >= 3:  
            return "Die Funktion soll addieren. Überprüfe, ob du a + b verwendest."

    return "Überprüfe deine Funktion und versuche es erneut."  # Allgemeiner Hinweis
