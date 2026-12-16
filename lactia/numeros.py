"""Converte numeros escritos no padrao brasileiro.

Exemplos:
    "3.000"   -> 3000.0
    "3,6"     -> 3.6
    "1.250,50"-> 1250.5
    "5.40"    -> 5.4   (ponto seguido de 2 digitos = decimal)
"""

import re


def para_float(texto: str) -> float:
    t = texto.strip().replace("R$", "").replace(" ", "")
    if "," in t:
        # Padrao brasileiro: ponto = milhar, virgula = decimal
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        # "3.000" ou "1.250.000" -> milhar
        t = t.replace(".", "")
    return float(t)
