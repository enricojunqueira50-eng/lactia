"""Simulador de financiamento rural: tabela Price (parcelas iguais) ou SAC
(amortização constante), com carência opcional em que só os juros são pagos.

Taxa informada ao ano e convertida em taxa mensal equivalente:
    i_mes = (1 + i_ano) ** (1/12) - 1
Não inclui tarifas, IOF, seguros nem TAC: é uma estimativa para conversa e análise.
"""

from __future__ import annotations

import pandas as pd


def taxa_mensal(taxa_aa: float) -> float:
    return (1 + taxa_aa) ** (1 / 12) - 1


def parcela_price(valor: float, taxa_aa: float, meses: int) -> float:
    i = taxa_mensal(taxa_aa)
    if meses <= 0:
        raise ValueError("Prazo deve ser de pelo menos 1 mês.")
    if i == 0:
        return valor / meses
    return valor * i / (1 - (1 + i) ** -meses)


def valor_presente(parcela_mensal: float, taxa_aa: float, meses: int) -> float:
    """Quanto dá para financiar com uma parcela mensal (tabela Price)."""
    i = taxa_mensal(taxa_aa)
    if meses <= 0 or parcela_mensal <= 0:
        return 0.0
    if i == 0:
        return parcela_mensal * meses
    return parcela_mensal * (1 - (1 + i) ** -meses) / i


def simular(valor: float, taxa_aa: float, prazo_meses: int, carencia_meses: int = 0,
            sistema: str = "Price") -> pd.DataFrame:
    """Tabela mês a mês: parcela, juros, amortização e saldo devedor.

    `prazo_meses` é o prazo total; durante a carência paga-se só os juros e
    a amortização acontece nos meses restantes.
    """
    if valor <= 0:
        raise ValueError("Informe um valor maior que zero.")
    if carencia_meses >= prazo_meses:
        raise ValueError("A carência precisa ser menor que o prazo.")
    i = taxa_mensal(taxa_aa)
    n = prazo_meses - carencia_meses
    saldo = float(valor)
    linhas = []
    for mes in range(1, prazo_meses + 1):
        juros = saldo * i
        if mes <= carencia_meses:
            amort = 0.0
        elif sistema.upper() == "SAC":
            amort = valor / n
        else:
            amort = parcela_price(valor, taxa_aa, n) - juros
        amort = min(amort, saldo)
        saldo -= amort
        linhas.append({"mes": mes, "parcela": juros + amort, "juros": juros,
                       "amortizacao": amort, "saldo": max(saldo, 0.0)})
    return pd.DataFrame(linhas)


def resumo(tabela: pd.DataFrame, carencia_meses: int = 0) -> dict:
    pos = tabela[tabela["mes"] > carencia_meses]
    return {
        "primeira_parcela": float(pos["parcela"].iloc[0]),
        "ultima_parcela": float(pos["parcela"].iloc[-1]),
        "maior_parcela": float(tabela["parcela"].max()),
        "total_pago": float(tabela["parcela"].sum()),
        "total_juros": float(tabela["juros"].sum()),
        "parcela_carencia": float(tabela["parcela"].iloc[0]) if carencia_meses else 0.0,
    }


def parcelas_ano(tabela: pd.DataFrame, ano: int = 1) -> float:
    """Soma das parcelas de um ano do contrato (ano 1 = meses 1..12)."""
    t = tabela[(tabela["mes"] > (ano - 1) * 12) & (tabela["mes"] <= ano * 12)]
    return float(t["parcela"].sum())


def parcela_anual_tipica(tabela: pd.DataFrame, carencia_meses: int = 0) -> float:
    """Maior soma anual de parcelas depois da carência: a que pesa no caixa."""
    anos = (int(tabela["mes"].max()) + 11) // 12
    return max(parcelas_ano(tabela, a) for a in range(1, anos + 1))
