"""Tarefa 5: alerta de queda de producao.

Para cada produtor, compara a ULTIMA entrega com a media das entregas
dos 7 dias anteriores. Se caiu mais de 20%, gera um alerta.
"""

import sqlite3
from datetime import date, timedelta

DIAS_JANELA = 7
QUEDA_MAXIMA = 0.20   # 20%
MIN_ENTREGAS = 3      # precisa de pelo menos 3 entregas na janela para comparar


def alertas_queda(con: sqlite3.Connection, hoje: date | None = None,
                  dias: int = DIAS_JANELA, queda: float = QUEDA_MAXIMA,
                  produtores: list[str] | None = None) -> list[dict]:
    hoje = hoje or date.today()
    nomes = produtores or [r[0] for r in con.execute(
        "SELECT DISTINCT produtor FROM coletas WHERE data <= ?", (hoje.isoformat(),))]
    alertas = []
    for nome in nomes:
        ultima = con.execute(
            "SELECT data, SUM(litros) FROM coletas WHERE produtor = ? AND data <= ? "
            "GROUP BY data ORDER BY data DESC LIMIT 1", (nome, hoje.isoformat())).fetchone()
        if not ultima:
            continue
        data_ultima = date.fromisoformat(ultima[0])
        inicio = (data_ultima - timedelta(days=dias)).isoformat()
        anteriores = [r[0] for r in con.execute(
            "SELECT SUM(litros) FROM coletas WHERE produtor = ? AND data >= ? AND data < ? "
            "GROUP BY data", (nome, inicio, ultima[0]))]
        if len(anteriores) < MIN_ENTREGAS:
            continue
        media = sum(anteriores) / len(anteriores)
        if media > 0 and ultima[1] < media * (1 - queda):
            alertas.append({
                "produtor": nome,
                "data": ultima[0],
                "litros": ultima[1],
                "media": round(media, 1),
                "queda_pct": round((1 - ultima[1] / media) * 100, 1),
            })
    return sorted(alertas, key=lambda a: -a["queda_pct"])
