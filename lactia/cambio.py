"""Cotacao do dolar pela API publica do Banco Central (SGS) + previsao simples.

Serie 1 do SGS = dolar comercial (venda), em R$.
Documentacao: https://dadosabertos.bcb.gov.br/

Se a internet ou a API falhar, o sistema usa o cambio digitado
pelo usuario (ex.: frase "dolar 5,40").
"""

from datetime import date, timedelta

import numpy as np
import requests

URL_SGS = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{serie}/dados"
SERIE_DOLAR_VENDA = 1


def buscar_historico(dias: int = 90, serie: int = SERIE_DOLAR_VENDA) -> list:
    """Retorna [(data, valor), ...] dos ultimos `dias` dias corridos."""
    fim = date.today()
    inicio = fim - timedelta(days=dias)
    params = {
        "formato": "json",
        "dataInicial": inicio.strftime("%d/%m/%Y"),
        "dataFinal": fim.strftime("%d/%m/%Y"),
    }
    r = requests.get(URL_SGS.format(serie=serie), params=params, timeout=15)
    r.raise_for_status()
    dados = r.json()
    return [(d["data"], float(d["valor"])) for d in dados]


def cotacao_atual(padrao: float | None = None) -> float | None:
    """Ultima cotacao disponivel; se falhar, devolve `padrao`."""
    try:
        hist = buscar_historico(dias=10)
        return hist[-1][1] if hist else padrao
    except Exception:
        return padrao


def prever(valores: list, dias_a_frente: int = 30) -> dict:
    """Previsao simples por tendencia linear (regressao).

    Isso e um ponto de partida didatico, NAO uma previsao confiavel
    de cambio. Veja TAREFAS.md para melhorar o modelo.
    """
    if len(valores) < 5:
        raise ValueError("Precisa de pelo menos 5 cotacoes para prever.")
    y = np.array(valores, dtype=float)
    x = np.arange(len(y))
    a, b = np.polyfit(x, y, 1)
    previsao = a * (len(y) - 1 + dias_a_frente) + b
    residuos = y - (a * x + b)
    erro = float(np.std(residuos))
    return {
        "tendencia_por_dia": round(float(a), 5),
        "previsao": round(float(previsao), 4),
        "faixa_min": round(float(previsao - 2 * erro), 4),
        "faixa_max": round(float(previsao + 2 * erro), 4),
        "direcao": "subindo" if a > 0 else "caindo" if a < 0 else "estavel",
    }
