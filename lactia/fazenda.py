"""Calculos mensais de custo da fazenda."""

import sqlite3
from datetime import date


def calcular_custo_por_litro(despesas: float, litros: float) -> float | None:
    """Calcula o custo medio das despesas por litro; None se nao houver volume."""
    if litros <= 0:
        return None
    return round(despesas / litros, 4)


def resumo_mensal(con: sqlite3.Connection, mes: str | None = None) -> dict:
    """Soma despesas e coletas de um mes no formato AAAA-MM."""
    mes = mes or date.today().strftime("%Y-%m")
    try:
        inicio = date.fromisoformat(mes + "-01")
    except ValueError as exc:
        raise ValueError("O mes deve estar no formato AAAA-MM.") from exc
    if inicio.strftime("%Y-%m") != mes:
        raise ValueError("O mes deve estar no formato AAAA-MM.")

    if inicio.month == 12:
        proximo_mes = date(inicio.year + 1, 1, 1)
    else:
        proximo_mes = date(inicio.year, inicio.month + 1, 1)
    intervalo = (inicio.isoformat(), proximo_mes.isoformat())

    despesa = con.execute(
        "SELECT COALESCE(SUM(valor), 0) FROM lancamentos "
        "WHERE tipo = 'despesa' AND data >= ? AND data < ?",
        intervalo,
    ).fetchone()[0]
    litros = con.execute(
        "SELECT COALESCE(SUM(litros), 0) FROM coletas "
        "WHERE data >= ? AND data < ?",
        intervalo,
    ).fetchone()[0]
    despesas = float(despesa)
    total_litros = float(litros)
    return {
        "mes": mes,
        "despesas": despesas,
        "litros": total_litros,
        "custo_por_litro": calcular_custo_por_litro(despesas, total_litros),
    }
