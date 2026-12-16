"""Viabilidade de expansão: compra de animais, trator, pivô de irrigação, galpão...

Monta o fluxo anual do projeto e calcula:
    VPL (valor presente líquido): quanto o projeto cria de valor hoje, descontado à taxa
        mínima de atratividade. Positivo = vale a pena.
    TIR (taxa interna de retorno): a "rentabilidade" anual do projeto.
    Payback: em quantos anos o investimento volta.
"""

from __future__ import annotations

from . import financas, simulador

PROJETOS_MODELO = {
    "Comprar 40 vacas em lactação": {"investimento": 520_000, "receita_adicional": 470_000,
                                     "custo_adicional": 330_000, "vida_anos": 8},
    "Trator novo (substituir aluguel)": {"investimento": 650_000, "receita_adicional": 0,
                                         "custo_adicional": -140_000, "vida_anos": 10},
    "Pivô central de irrigação (60 ha)": {"investimento": 800_000, "receita_adicional": 420_000,
                                          "custo_adicional": 190_000, "vida_anos": 15},
    "Galpão de confinamento / compost barn": {"investimento": 900_000, "receita_adicional": 520_000,
                                              "custo_adicional": 310_000, "vida_anos": 20},
}


def vpl(fluxos: list[float], taxa: float) -> float:
    return sum(f / (1 + taxa) ** t for t, f in enumerate(fluxos))


def tir(fluxos: list[float]) -> float | None:
    """TIR pelo método da bisseção (entre -90% e +300% ao ano)."""
    lo, hi = -0.9, 3.0
    f_lo, f_hi = vpl(fluxos, lo), vpl(fluxos, hi)
    if f_lo * f_hi > 0:
        return None
    for _ in range(200):
        mid = (lo + hi) / 2
        f_mid = vpl(fluxos, mid)
        if abs(f_mid) < 1e-6:
            break
        if f_lo * f_mid < 0:
            hi = mid
        else:
            lo, f_lo = mid, f_mid
    return (lo + hi) / 2


def payback(fluxos: list[float]) -> float | None:
    acumulado = 0.0
    for t, f in enumerate(fluxos):
        anterior = acumulado
        acumulado += f
        if t > 0 and acumulado >= 0 > anterior:
            return t - 1 + (-anterior / f if f else 0)
    return None


def avaliar(investimento: float, receita_adicional: float, custo_adicional: float,
            vida_anos: int, taxa_desconto: float = 0.12) -> dict:
    ganho_anual = receita_adicional - custo_adicional
    fluxos = [-investimento] + [ganho_anual] * vida_anos
    return {"fluxos": fluxos, "ganho_anual": ganho_anual, "vpl": vpl(fluxos, taxa_desconto),
            "tir": tir(fluxos), "payback": payback(fluxos), "taxa_desconto": taxa_desconto}


def impacto_no_credito(prod: dict, precos: dict, investimento: float, ganho_anual: float,
                       pct_financiado: float, taxa_aa: float, prazo_meses: int,
                       carencia_meses: int = 0) -> dict:
    """DSCR antes e depois do projeto financiado (o ganho do projeto entra no caixa)."""
    antes = financas.indicadores(prod, precos)
    valor = investimento * pct_financiado
    parcela_anual = 0.0
    if valor > 0:
        tab = simulador.simular(valor, taxa_aa, prazo_meses, carencia_meses)
        parcela_anual = simulador.parcela_anual_tipica(tab, carencia_meses)
    geracao = antes["geracao_caixa"] + ganho_anual
    servico = antes["servico_divida"] + parcela_anual
    return {"dscr_antes": antes["dscr"], "dscr_depois": geracao / servico if servico else float("inf"),
            "parcela_anual": parcela_anual, "valor_financiado": valor,
            "entrada_propria": investimento - valor}
