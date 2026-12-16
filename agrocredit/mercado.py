"""Preços de referência do agro + dólar e Selic do Banco Central.

Os preços agropecuários vêm de indicadores públicos (Cepea/Esalq) e ficam aqui como
REFERÊNCIA com data; o analista pode corrigir na tela Mercado. Dólar e Selic são
buscados ao vivo na API pública do Banco Central (SGS); se a internet falhar, o
sistema segue com o último valor conhecido ou sem ele.
"""

from __future__ import annotations

from datetime import date, timedelta

import requests

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
SERIE_DOLAR = 1      # dólar comercial (venda), R$
SERIE_SELIC = 432    # meta Selic definida pelo Copom, % ao ano

REFERENCIAS = {
    "leite": {"nome": "Leite ao produtor", "preco": 2.62, "unidade": "R$/litro",
              "fonte": "Cepea/Esalq - Média Brasil", "data": "out/2026"},
    "soja": {"nome": "Soja", "preco": 131.17, "unidade": "R$/saca 60 kg",
             "fonte": "Indicador Cepea/Esalq (via Conab)", "data": "29/11/2026"},
    "milho": {"nome": "Milho", "preco": 66.36, "unidade": "R$/saca 60 kg",
              "fonte": "Indicador Esalq/B3 - Campinas", "data": "11/12/2026"},
    "boi": {"nome": "Boi gordo", "preco": 395.00, "unidade": "R$/arroba",
            "fonte": "Indicador Cepea/Esalq - SP", "data": "11/12/2026"},
}


def precos(ajustes: dict | None = None) -> dict:
    """{produto: preço} com eventuais correções feitas pelo analista."""
    base = {k: v["preco"] for k, v in REFERENCIAS.items()}
    if ajustes:
        base.update({k: float(v) for k, v in ajustes.items() if k in base and v})
    return base


def _ultimo_sgs(serie: int, dias: int = 15) -> float | None:
    fim = date.today()
    params = {"formato": "json", "dataInicial": (fim - timedelta(days=dias)).strftime("%d/%m/%Y"),
              "dataFinal": fim.strftime("%d/%m/%Y")}
    try:
        r = requests.get(URL_SGS.format(serie=serie), params=params, timeout=10)
        r.raise_for_status()
        dados = r.json()
        return float(dados[-1]["valor"]) if dados else None
    except Exception:
        return None


def dolar() -> float | None:
    return _ultimo_sgs(SERIE_DOLAR)


def selic() -> float | None:
    return _ultimo_sgs(SERIE_SELIC, dias=120)
