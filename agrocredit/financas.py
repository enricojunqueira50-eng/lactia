"""Análise financeira da fazenda: receita, custos, geração de caixa, endividamento,
fluxo de caixa de 12 meses e capacidade de pagamento.

Conceitos usados (explicados para quem está começando):
    Geração de caixa = receita - insumos - custos fixos - retirada da família.
    Serviço da dívida = soma das parcelas que vencem no ano.
    DSCR (cobertura da dívida) = geração de caixa / serviço da dívida.
        Acima de 1,3 é confortável; abaixo de 1,0 o caixa não paga as parcelas.
    LTV = dívida total / patrimônio.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from . import simulador
from .produtores import SAZONALIDADE

DSCR_ALVO = 1.3

# Quando os insumos são comprados ao longo do ano (jan..dez), por produto.
CALENDARIO_INSUMOS = {
    "leite": [100 / 12] * 12,
    "boi": [100 / 12] * 12,
    "soja": [0, 0, 0, 0, 0, 0, 5, 10, 30, 35, 15, 5],
    "milho": [10, 40, 30, 10, 0, 0, 0, 0, 0, 0, 5, 5],
}

MESES_ABREV = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]


def _pct(choque, produto):
    if isinstance(choque, dict):
        return choque.get(produto, 0.0)
    return choque or 0.0


def receitas(prod: dict, precos: dict, choque_preco=0.0, choque_volume=0.0) -> dict:
    """{produto: receita anual} já com choques (ex.: choque_preco=-0.15 = preço 15% menor)."""
    saida = {}
    for item in prod.get("producao", []):
        p = item["produto"]
        volume = item["volume_anual"] * (1 + _pct(choque_volume, p))
        saida[p] = volume * precos[p] * (1 + _pct(choque_preco, p))
    return saida


def servico_divida(prod: dict) -> float:
    return sum(d["parcela_anual"] for d in prod.get("dividas", []))


def divida_total(prod: dict) -> float:
    return sum(d["saldo"] for d in prod.get("dividas", []))


def patrimonio_total(prod: dict) -> float:
    return sum(prod.get("patrimonio", {}).values())


def tendencia_producao(prod: dict, precos: dict) -> float:
    """Crescimento anual médio do volume (ponderado pela receita), ex.: 0.06 = +6%/ano."""
    rec = receitas(prod, precos)
    total = sum(rec.values()) or 1
    t = 0.0
    for item in prod.get("producao", []):
        h = [v for v in item.get("historico", []) if v]
        if len(h) >= 2 and h[0] > 0:
            cresc = (h[-1] / h[0]) ** (1 / (len(h) - 1)) - 1
            t += cresc * rec.get(item["produto"], 0) / total
    return t


def indicadores(prod: dict, precos: dict, choque_preco=0.0, choque_volume=0.0,
                choque_custo=0.0, parcela_extra_anual: float = 0.0) -> dict:
    """Números principais da fazenda num cenário (o cenário base tem choques zero)."""
    rec = receitas(prod, precos, choque_preco, choque_volume)
    receita = sum(rec.values())
    c = prod.get("custos", {})
    insumos = c.get("insumos_anual", 0) * (1 + choque_custo)
    fixo = c.get("fixo_anual", 0) * (1 + choque_custo)
    retirada = c.get("retirada_anual", 0)
    geracao = receita - insumos - fixo - retirada
    servico = servico_divida(prod) + parcela_extra_anual
    divida = divida_total(prod)
    patrimonio = patrimonio_total(prod)
    return {
        "receita": receita,
        "receita_por_produto": rec,
        "insumos": insumos,
        "custo_fixo": fixo,
        "retirada": retirada,
        "geracao_caixa": geracao,
        "margem": geracao / receita if receita else 0.0,
        "servico_divida": servico,
        "dscr": (geracao / servico) if servico > 0 else float("inf"),
        "sobra_apos_dividas": geracao - servico,
        "divida_total": divida,
        "patrimonio": patrimonio,
        "ltv": divida / patrimonio if patrimonio else 1.0,
        "divida_sobre_receita": divida / receita if receita else float("inf"),
        "anos_para_quitar": divida / geracao if geracao > 0 else float("inf"),
    }


def capacidade_pagamento(prod: dict, precos: dict, taxa_aa: float, prazo_meses: int,
                         dscr_alvo: float = DSCR_ALVO) -> dict:
    """Maior parcela nova que mantém o DSCR no alvo, e o crédito que ela permite (Price)."""
    ind = indicadores(prod, precos)
    parcela_anual_max = max(0.0, ind["geracao_caixa"] / dscr_alvo - ind["servico_divida"])
    parcela_mensal = parcela_anual_max / 12
    return {
        "parcela_mensal_max": parcela_mensal,
        "parcela_anual_max": parcela_anual_max,
        "credito_max": simulador.valor_presente(parcela_mensal, taxa_aa, prazo_meses),
        "dscr_alvo": dscr_alvo,
    }


def analisar_pedido(prod: dict, precos: dict) -> dict:
    """Simula o crédito pedido e mede o impacto no caixa da fazenda."""
    ped = prod.get("pedido") or {}
    if not ped.get("valor"):
        return {}
    tab = simulador.simular(ped["valor"], ped["taxa_aa"], ped["prazo_meses"],
                            ped.get("carencia_meses", 0), ped.get("sistema", "Price"))
    anual = simulador.parcela_anual_tipica(tab, ped.get("carencia_meses", 0))
    depois = indicadores(prod, precos, parcela_extra_anual=anual)
    cap = capacidade_pagamento(prod, precos, ped["taxa_aa"], ped["prazo_meses"])
    return {"tabela": tab, "resumo": simulador.resumo(tab, ped.get("carencia_meses", 0)),
            "parcela_anual": anual, "dscr_depois": depois["dscr"],
            "sobra_depois": depois["sobra_apos_dividas"], "capacidade": cap,
            "cabe": depois["dscr"] >= DSCR_ALVO}


def fluxo_caixa(prod: dict, precos: dict, meses: int = 12, inicio: date | None = None,
                choque_preco=0.0, choque_volume=0.0, choque_custo=0.0,
                incluir_pedido: bool = True) -> pd.DataFrame:
    """Fluxo de caixa mês a mês: entradas, saídas, parcelas e saldo acumulado."""
    inicio = inicio or date.today()
    rec = receitas(prod, precos, choque_preco, choque_volume)
    total_rec = sum(rec.values()) or 1
    c = prod.get("custos", {})
    insumos = c.get("insumos_anual", 0) * (1 + choque_custo)
    fixo_mes = (c.get("fixo_anual", 0) * (1 + choque_custo) + c.get("retirada_anual", 0)) / 12

    novo = None
    ped = prod.get("pedido") or {}
    if incluir_pedido and ped.get("valor"):
        novo = simulador.simular(ped["valor"], ped["taxa_aa"], ped["prazo_meses"],
                                 ped.get("carencia_meses", 0), ped.get("sistema", "Price"))

    saldo = prod.get("caixa_inicial", 0)
    linhas = []
    for k in range(meses):
        m = (inicio.month - 1 + k + 1) % 12          # começa no mês seguinte
        ano = inicio.year + (inicio.month + k) // 12
        entradas = sum(rec[p] * SAZONALIDADE[p][m] / 100 for p in rec)
        gasto_insumos = sum(insumos * rec[p] / total_rec * CALENDARIO_INSUMOS[p][m] / 100 for p in rec)
        parcelas = 0.0
        for d in prod.get("dividas", []):
            if d.get("periodicidade") == "anual":
                parcelas += d["parcela_anual"] if d.get("mes_vencimento") == m + 1 else 0.0
            else:
                parcelas += d["parcela_anual"] / 12
        parcela_nova = float(novo["parcela"].iloc[k]) if novo is not None and k < len(novo) else 0.0
        saidas = gasto_insumos + fixo_mes
        saldo += entradas - saidas - parcelas - parcela_nova
        linhas.append({"mes": f"{MESES_ABREV[m]}/{str(ano)[2:]}", "entradas": entradas,
                       "custos": saidas, "parcelas_atuais": parcelas, "parcela_nova": parcela_nova,
                       "resultado": entradas - saidas - parcelas - parcela_nova, "saldo": saldo})
    return pd.DataFrame(linhas)
