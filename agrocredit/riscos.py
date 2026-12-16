"""Riscos e cenários: o "gêmeo digital financeiro" da fazenda.

Repete a conta da fazenda trocando preço, produção e custos, para ver se o caixa
ainda paga as dívidas quando algo dá errado (preço do leite cai, vem uma seca...).

Sensibilidade à seca (quanto a produção cai numa seca forte, antes de proteções):
valores didáticos de partida - calibre com dados reais da região e do Zarc.
"""

from __future__ import annotations

import pandas as pd

from . import financas

SENSIB_SECA = {"leite": 0.12, "soja": 0.30, "milho": 0.35, "boi": 0.08}
FATOR_REGIAO = {"baixo": 0.6, "medio": 1.0, "alto": 1.4}
GRAOS = {"soja", "milho"}


def perda_seca(prod: dict) -> dict:
    """{produto: variação de volume numa seca forte} (ex.: -0.21 = 21% menos)."""
    prot = prod.get("protecao", {})
    fator = FATOR_REGIAO.get(prot.get("risco_climatico", "medio"), 1.0)
    saida = {}
    for item in prod.get("producao", []):
        p = item["produto"]
        perda = SENSIB_SECA.get(p, 0.15) * fator
        if prot.get("irrigacao"):
            perda *= 0.5
        if prot.get("seguro_rural") and p in GRAOS:
            perda *= 0.6   # parte da perda é coberta pela indenização do seguro
        saida[p] = -perda
    return saida


def _parcela_pedido(prod: dict, precos: dict) -> float:
    a = financas.analisar_pedido(prod, precos)
    return a.get("parcela_anual", 0.0)


def cenarios(prod: dict, precos: dict, com_pedido: bool = True) -> pd.DataFrame:
    extra = _parcela_pedido(prod, precos) if com_pedido else 0.0
    seca = perda_seca(prod)
    lista = [
        ("Cenário base", {}),
        ("Preço dos produtos -15%", {"choque_preco": -0.15}),
        ("Seca forte", {"choque_volume": seca}),
        ("Custos +10%", {"choque_custo": 0.10}),
        ("Combinado (preço -10%, seca, custos +5%)",
         {"choque_preco": -0.10, "choque_volume": seca, "choque_custo": 0.05}),
    ]
    linhas = []
    for nome, choques in lista:
        ind = financas.indicadores(prod, precos, parcela_extra_anual=extra, **choques)
        linhas.append({"cenario": nome, "receita": ind["receita"], "geracao_caixa": ind["geracao_caixa"],
                       "servico_divida": ind["servico_divida"], "dscr": ind["dscr"],
                       "sobra_mensal": ind["sobra_apos_dividas"] / 12,
                       "paga_dividas": ind["dscr"] >= 1.0})
    return pd.DataFrame(linhas)


def gemeo_digital(prod: dict, precos: dict, var_preco: float = 0.0, var_volume: float = 0.0,
                  var_custo: float = 0.0, com_pedido: bool = True) -> dict:
    """Um cenário livre, montado pelo analista com os controles deslizantes."""
    extra = _parcela_pedido(prod, precos) if com_pedido else 0.0
    ind = financas.indicadores(prod, precos, choque_preco=var_preco, choque_volume=var_volume,
                               choque_custo=var_custo, parcela_extra_anual=extra)
    ind["resultado_mensal"] = ind["sobra_apos_dividas"] / 12
    return ind


def preco_de_equilibrio(prod: dict, precos: dict, com_pedido: bool = True) -> float:
    """Queda de preço (em %) que zera a sobra depois das dívidas. Ex.: -0.18 = aguenta 18% de queda."""
    extra = _parcela_pedido(prod, precos) if com_pedido else 0.0
    base = financas.indicadores(prod, precos, parcela_extra_anual=extra)
    if base["receita"] <= 0:
        return 0.0
    return -base["sobra_apos_dividas"] / base["receita"]
