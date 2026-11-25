
from student import add  


def test_add():  
    result = add(2, 3)  
    assert result == 5  # Überprüft, ob das Ergebnis richtig ist


def test_negative_numbers(): 
    result = add(-2, -3)  
    assert result == -5  # Überprüft das erwartete Ergebnis

