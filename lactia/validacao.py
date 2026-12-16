"""Tarefa 17: avisa sobre valores absurdos ANTES de salvar.

verificar(con, registro) devolve uma lista de avisos (textos).
Lista vazia = tudo certo, pode salvar direto.

Os limites ficam em LIMITES para voce ajustar a realidade do laticinio.
"""

import sqlite3
from datetime import date

from .formato import brl, litros, numero

LIMITES = {
    "fator_media_alto": 3.0,     # litros 3x acima da media do produtor
    "fator_media_baixo": 0.3,    # litros abaixo de 30% da media
    "min_coletas_para_media": 3, # so compara com a media depois de 3 coletas
    "litros_max": 20000,         # uma entrega acima disso e suspeita
    "gordura": (2.0, 6.0),       # %
    "proteina": (2.0, 5.0),      # %
    "ccs_max": 2000,             # mil celulas/mL
    "cbt_max": 3000,             # mil UFC/mL
    "valor_max": 1_000_000,      # R$ numa despesa ou venda
    "cambio": {"USD": (1.0, 20.0), "EUR": (1.0, 25.0), "ARS": (0.0001, 1.0),
               "UYU": (0.01, 2.0)},
}


def media_litros(con: sqlite3.Connection, produtor: str) -> tuple[float | None, int]:
    """Media de litros por coleta do produtor e quantas coletas existem."""
    linha = con.execute(
        "SELECT AVG(litros), COUNT(*) FROM coletas WHERE produtor = ?", (produtor,)
    ).fetchone()
    return (linha[0], linha[1]) if linha else (None, 0)


def _verificar_coleta(con, r: dict, lim: dict) -> list[str]:
    avisos = []
    l, nome = r.get("litros", 0), r.get("produtor", "?")
    if l <= 0:
        return [f"{nome}: a quantidade de leite precisa ser maior que zero."]
    if l > lim["litros_max"]:
        avisos.append(f"{nome}: {litros(l)} numa entrega é muito acima do comum.")
    media, n = media_litros(con, nome)
    if media and n >= lim["min_coletas_para_media"]:
        if l > media * lim["fator_media_alto"]:
            avisos.append(f"{nome}: {litros(l)} é {numero(l / media, 1)}x a média dele "
                          f"({litros(media)}). Não sobrou um zero a mais?")
        elif l < media * lim["fator_media_baixo"]:
            avisos.append(f"{nome}: {litros(l)} é bem menos que a média dele "
                          f"({litros(media)}). Confira o número.")
    return avisos


def _verificar_qualidade(r: dict, lim: dict) -> list[str]:
    avisos, nome = [], r.get("produtor", "?")
    for campo in ("gordura", "proteina"):
        v = r.get(campo)
        if v is None:
            continue
        minimo, maximo = lim[campo]
        if not minimo <= v <= maximo:
            dica = ""
            if minimo <= v / 10 <= maximo:
                dica = f" Você quis dizer {numero(v / 10, 1)}%?"
            avisos.append(f"{nome}: {campo} de {numero(v, 1)}% está fora do normal "
                          f"({numero(minimo, 0)}% a {numero(maximo, 0)}%).{dica}")
    for campo, chave in (("ccs", "ccs_max"), ("cbt", "cbt_max")):
        v = r.get(campo)
        if v is not None and (v < 0 or v > lim[chave]):
            avisos.append(f"{nome}: {campo.upper()} de {numero(v, 0)} mil/mL está fora do normal.")
    return avisos


def verificar(con: sqlite3.Connection, registro: dict, hoje: date | None = None,
              limites: dict = LIMITES) -> list[str]:
    hoje = hoje or date.today()
    avisos = []
    t = registro.get("tipo")

    if registro.get("data") and registro["data"] > hoje.isoformat():
        avisos.append(f"A data {registro['data']} está no futuro.")

    if t == "lote":
        for r in registro.get("registros", []):
            avisos += _verificar_coleta(con, r, limites)
    elif t == "coleta":
        avisos += _verificar_coleta(con, registro, limites)
    elif t == "qualidade":
        avisos += _verificar_qualidade(registro, limites)
    elif t in ("despesa", "venda"):
        v = registro.get("valor", 0)
        if v <= 0:
            avisos.append("O valor precisa ser maior que zero.")
        elif v > limites["valor_max"]:
            avisos.append(f"{brl(v)} é um valor muito alto. Confira se não sobrou um zero.")
    elif t == "cambio":
        faixa = limites["cambio"].get(registro.get("moeda"))
        v = registro.get("valor", 0)
        if faixa and not faixa[0] <= v <= faixa[1]:
            avisos.append(f"Cotação de {registro['moeda']} = {brl(v, 4)} parece errada.")
    return avisos
