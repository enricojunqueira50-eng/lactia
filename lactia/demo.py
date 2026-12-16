"""Modo demonstracao: banco separado (demo.db) com dados ficticios realistas.

Serve para apresentar o LactIA com o painel "cheio", sem misturar com
os dados reais do lactia.db.

- 10 produtores, coletas a cada 2 dias nos ultimos ~3 meses
- analises de qualidade quinzenais
- despesas e vendas mensais
- os 2 meses completos mais antigos ja vem FECHADOS (para mostrar o PDF)
- o produtor Carlos tem uma queda recente de producao (para mostrar o alerta)
"""

import random
from datetime import date, timedelta
from pathlib import Path

from . import banco, fechamento

CAMINHO_DEMO = Path(__file__).resolve().parent.parent / "demo.db"

# nome, fazenda, rota, litros medios, (gordura, proteina, ccs, cbt) tipicos
PRODUTORES = [
    ("Joao", "Sitio Boa Vista", "Rota 1", 420, (3.6, 3.2, 180, 60)),
    ("Maria", "Fazenda Santa Rita", "Rota 1", 310, (3.1, 2.9, 520, 330)),
    ("Pedro", "Sitio Agua Limpa", "Rota 2", 150, (3.4, 3.0, 300, 120)),
    ("Ana", "Fazenda Esperanca", "Rota 2", 780, (3.8, 3.3, 150, 40)),
    ("Carlos", "Sitio Sao Jose", "Rota 3", 260, (3.3, 3.0, 350, 150)),
    ("Lucia", "Fazenda Primavera", "Rota 3", 540, (3.5, 3.1, 220, 90)),
    ("Jose", "Sitio Recanto", "Rota 1", 190, (3.2, 2.9, 410, 260)),
    ("Rita", "Fazenda Bela Vista", "Rota 2", 630, (3.7, 3.2, 170, 70)),
    ("Antonio", "Sitio Pedra Branca", "Rota 3", 340, (3.4, 3.1, 280, 110)),
    ("Helena", "Fazenda Rio Claro", "Rota 1", 880, (3.9, 3.4, 130, 35)),
]

DESPESAS = [("racao", 9500), ("energia", 1800), ("veterinario", 1200),
            ("combustivel do caminhao", 3400), ("manutencao do tanque", 700)]


def _primeiro_dia(d: date, meses_atras: int) -> date:
    m = d.month - meses_atras
    ano = d.year + (m - 1) // 12
    return date(ano, (m - 1) % 12 + 1, 1)


def popular(con, hoje: date | None = None, semente: int = 42) -> None:
    hoje = hoje or date.today()
    rnd = random.Random(semente)
    inicio = _primeiro_dia(hoje, 3)

    for nome, fazenda_, rota, *_ in PRODUTORES:
        banco.salvar_produtor(con, nome, f"(65) 9{rnd.randint(8000, 9999)}-{rnd.randint(1000, 9999)}",
                              fazenda_, rota)

    dia = inicio
    while dia < hoje:
        for nome, _, _, media, (g, p, ccs, cbt) in PRODUTORES:
            if (dia - inicio).days % 2 == 0:
                litros = media * rnd.uniform(0.9, 1.1)
                con.execute("INSERT INTO coletas (data, produtor, litros) VALUES (?,?,?)",
                            (dia.isoformat(), nome, round(litros)))
            if dia.day in (5, 20):
                con.execute(
                    "INSERT INTO qualidade (data, produtor, gordura, proteina, ccs, cbt) "
                    "VALUES (?,?,?,?,?,?)",
                    (dia.isoformat(), nome, round(g + rnd.uniform(-0.15, 0.15), 1),
                     round(p + rnd.uniform(-0.1, 0.1), 1),
                     round(ccs * rnd.uniform(0.85, 1.15)), round(cbt * rnd.uniform(0.8, 1.2))))
        if dia.day == 10:
            for desc, valor in DESPESAS:
                con.execute("INSERT INTO lancamentos (data, tipo, descricao, valor) VALUES (?,?,?,?)",
                            (dia.isoformat(), "despesa", desc, round(valor * rnd.uniform(0.9, 1.1), 2)))
        if dia.day == 28:
            con.execute("INSERT INTO lancamentos (data, tipo, descricao, valor) VALUES (?,?,?,?)",
                        (dia.isoformat(), "venda", "queijo minas e mussarela",
                         round(rnd.uniform(38000, 46000), 2)))
            con.execute("INSERT INTO cambio (data, moeda, valor) VALUES (?,?,?)",
                        (dia.isoformat(), "USD", round(rnd.uniform(5.3, 5.9), 4)))
        dia += timedelta(days=1)

    # Queda recente do Carlos (para o alerta de producao)
    ultimo = con.execute("SELECT MAX(data) FROM coletas WHERE produtor = 'Carlos'").fetchone()[0]
    if ultimo:
        con.execute("UPDATE coletas SET litros = 150 WHERE produtor = 'Carlos' AND data = ?", (ultimo,))
    con.commit()

    # Os 2 meses completos mais antigos ja fechados
    for meses_atras in (3, 2):
        mes = _primeiro_dia(hoje, meses_atras).strftime("%Y-%m")
        if not fechamento.mes_fechado(con, mes):
            fechamento.fechar_mes(con, mes)


def conectar_demo(caminho: Path = CAMINHO_DEMO, hoje: date | None = None):
    con = banco.conectar(caminho)
    if con.execute("SELECT COUNT(*) FROM coletas").fetchone()[0] == 0:
        popular(con, hoje)
    return con


def recriar_demo(caminho: Path = CAMINHO_DEMO, hoje: date | None = None):
    Path(caminho).unlink(missing_ok=True)
    return conectar_demo(caminho, hoje)
