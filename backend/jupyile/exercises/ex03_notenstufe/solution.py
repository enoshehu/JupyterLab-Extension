def bewertung(punkte):
    if punkte >= 90:
        return "sehr gut"
    elif punkte >= 75:
        return "gut"
    elif punkte >= 50:
        return "bestanden"
    else:
        return "nicht bestanden"
