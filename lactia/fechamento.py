"""Tarefa 18: fechamento do mes.

fechar_mes() calcula o pagamento de todos os produtores do mes, grava
o resultado e TRAVA o periodo: depois disso nao da para lancar, editar
ou apagar registros daquele mes (a nao ser que o mes seja reaberto).
"""

import json
import sqlite3
from datetime import date, datetime

from .pagamento import REGRAS_PADRAO, pagamento_produtor


class MesFechadoError(ValueError):
    """Tentativa de alterar um registro de um mes ja fechado."""


def garantir_tabelas(con: sqlite3.Connection) -> None:
    con.executescript("""
        CREATE TABLE IF NOT EXISTS fechamentos (
            mes TEXT PRIMARY KEY, fechado_em TEXT, litros REAL, total REAL);
        CREATE TABLE IF NOT EXISTS fechamento_itens (
            mes TEXT, produtor TEXT, litros REAL,
            gordura REAL, proteina REAL, ccs REAL, cbt REAL,
            preco_base REAL, ajustes TEXT, preco_final REAL, total REAL,
            PRIMARY KEY (mes, produtor));
    """)


def _intervalo(mes: str) -> tuple[str, str]:
    inicio = date.fromisoformat(mes + "-01")
    fim = date(inicio.year + (inicio.month == 12), inicio.month % 12 + 1, 1)
    return inicio.isoformat(), fim.isoformat()


def mes_fechado(con: sqlite3.Connection, data_iso: str | None) -> bool:
    if not data_iso:
        return False
    garantir_tabelas(con)
    return con.execute("SELECT 1 FROM fechamentos WHERE mes = ?",
                       (str(data_iso)[:7],)).fetchone() is not None


def listar_fechamentos(con: sqlite3.Connection) -> list[dict]:
    garantir_tabelas(con)
    return [dict(r) for r in con.execute(
        "SELECT mes, fechado_em, litros, total FROM fechamentos ORDER BY mes DESC")]


def calcular_mes(con: sqlite3.Connection, mes: str, regras: dict = REGRAS_PADRAO) -> list[dict]:
    """Pagamento de cada produtor no mes (sem gravar nada)."""
    inicio, fim = _intervalo(mes)
    itens = []
    for produtor, litros in con.execute(
            "SELECT produtor, SUM(litros) FROM coletas WHERE data >= ? AND data < ? "
            "GROUP BY produtor ORDER BY produtor COLLATE NOCASE", (inicio, fim)).fetchall():
        q = con.execute(
            "SELECT gordura, proteina, ccs, cbt FROM qualidade WHERE produtor = ? AND data < ? "
            "ORDER BY data DESC, id DESC LIMIT 1", (produtor, fim)).fetchone()
        qualidade = dict(zip(("gordura", "proteina", "ccs", "cbt"), q)) if q else {}
        pg = pagamento_produtor(litros, qualidade, regras)
        itens.append({"mes": mes, "produtor": produtor, "litros": litros, **{
            k: qualidade.get(k) for k in ("gordura", "proteina", "ccs", "cbt")},
            "preco_base": pg["preco_base"], "ajustes": pg["ajustes"],
            "preco_final": pg["preco_final"], "total": pg["total"]})
    return itens


def fechar_mes(con: sqlite3.Connection, mes: str, regras: dict = REGRAS_PADRAO) -> dict:
    garantir_tabelas(con)
    if mes_fechado(con, mes):
        raise MesFechadoError(f"O mês {mes} já está fechado.")
    itens = calcular_mes(con, mes, regras)
    if not itens:
        raise ValueError(f"Não há coletas em {mes} para fechar.")
    for i in itens:
        con.execute(
            "INSERT INTO fechamento_itens VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (mes, i["produtor"], i["litros"], i["gordura"], i["proteina"], i["ccs"], i["cbt"],
             i["preco_base"], json.dumps(i["ajustes"]), i["preco_final"], i["total"]))
    resumo = {"mes": mes, "fechado_em": datetime.now().isoformat(timespec="minutes"),
              "litros": sum(i["litros"] for i in itens),
              "total": round(sum(i["total"] for i in itens), 2)}
    con.execute("INSERT INTO fechamentos VALUES (?,?,?,?)", tuple(resumo.values()))
    con.commit()
    return resumo


def itens_fechados(con: sqlite3.Connection, mes: str) -> list[dict]:
    garantir_tabelas(con)
    itens = []
    for r in con.execute("SELECT * FROM fechamento_itens WHERE mes = ? "
                         "ORDER BY produtor COLLATE NOCASE", (mes,)):
        d = dict(r)
        d["ajustes"] = json.loads(d["ajustes"] or "{}")
        itens.append(d)
    return itens


def reabrir_mes(con: sqlite3.Connection, mes: str) -> bool:
    garantir_tabelas(con)
    con.execute("DELETE FROM fechamento_itens WHERE mes = ?", (mes,))
    cur = con.execute("DELETE FROM fechamentos WHERE mes = ?", (mes,))
    con.commit()
    return cur.rowcount > 0
