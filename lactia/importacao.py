"""Calculadora: importar ou comprar leite local?

Calcula o custo de um produto lacteo importado (ex.: leite em po)
ja no Brasil e compara com o leite comprado dos produtores.

IMPORTANTE: os impostos e taxas aqui sao SIMPLIFICADOS e os valores
padrao sao apenas EXEMPLOS. Aliquotas mudam e dependem do produto
(NCM), da origem (ex.: Mercosul) e do estado. Confirme sempre com
um despachante aduaneiro ou contador antes de decidir.
"""

from dataclasses import dataclass, asdict


@dataclass
class ParametrosImportacao:
    preco_fob_usd_kg: float = 3.50     # preco do produto no pais de origem (US$/kg)
    frete_usd_kg: float = 0.15         # frete internacional (US$/kg)
    seguro_pct: float = 0.5            # % sobre FOB + frete
    cambio: float = 5.40               # R$ por US$
    ii_pct: float = 0.0                # Imposto de Importacao (ex.: 0% Mercosul - CONFIRMAR)
    ipi_pct: float = 0.0
    pis_pct: float = 2.10
    cofins_pct: float = 9.65
    icms_pct: float = 18.0             # varia por estado
    despesas_brl_kg: float = 0.40      # despachante, porto, armazenagem, frete interno
    litros_por_kg: float = 8.0         # leite em po: ~8 L de leite por kg (ajuste)


def custo_importado(p: ParametrosImportacao) -> dict:
    """Custo por kg do produto importado, posto no Brasil (simplificado)."""
    cif_usd = (p.preco_fob_usd_kg + p.frete_usd_kg) * (1 + p.seguro_pct / 100)
    cif_brl = cif_usd * p.cambio  # valor aduaneiro

    ii = cif_brl * p.ii_pct / 100
    ipi = (cif_brl + ii) * p.ipi_pct / 100
    pis = cif_brl * p.pis_pct / 100
    cofins = cif_brl * p.cofins_pct / 100

    # ICMS "por dentro": o imposto entra na propria base de calculo
    base_sem_icms = cif_brl + ii + ipi + pis + cofins + p.despesas_brl_kg
    icms = base_sem_icms / (1 - p.icms_pct / 100) - base_sem_icms

    total_kg = base_sem_icms + icms
    return {
        "valor_aduaneiro_brl_kg": round(cif_brl, 4),
        "impostos": {
            "II": round(ii, 4), "IPI": round(ipi, 4), "PIS": round(pis, 4),
            "COFINS": round(cofins, 4), "ICMS": round(icms, 4),
        },
        "despesas_brl_kg": p.despesas_brl_kg,
        "custo_total_brl_kg": round(total_kg, 4),
        "custo_litro_equivalente": round(total_kg / p.litros_por_kg, 4),
    }


def comparar(p: ParametrosImportacao, preco_local_litro: float) -> dict:
    """Compara importado x local por litro equivalente."""
    imp = custo_importado(p)
    diferenca = preco_local_litro - imp["custo_litro_equivalente"]
    if diferenca > 0:
        decisao = "IMPORTAR sai mais barato"
    elif diferenca < 0:
        decisao = "COMPRAR LOCAL sai mais barato"
    else:
        decisao = "Empate"
    return {
        "importado_litro": imp["custo_litro_equivalente"],
        "local_litro": preco_local_litro,
        "diferenca_por_litro": round(diferenca, 4),
        "economia_pct": round(diferenca / preco_local_litro * 100, 2) if preco_local_litro else 0,
        "decisao": decisao,
        "detalhe": imp,
    }


def cambio_de_empate(p: ParametrosImportacao, preco_local_litro: float) -> float:
    """Qual cotacao do dolar faz importar e comprar local custarem igual?

    Busca binaria simples - acima desse cambio, comprar local fica melhor.
    """
    baixo, alto = 0.01, 100.0
    for _ in range(60):
        meio = (baixo + alto) / 2
        q = ParametrosImportacao(**{**asdict(p), "cambio": meio})
        if custo_importado(q)["custo_litro_equivalente"] < preco_local_litro:
            baixo = meio
        else:
            alto = meio
    return round((baixo + alto) / 2, 4)


def simular_cambio(p: ParametrosImportacao, preco_local_litro: float,
                   variacoes_pct=(-10, -5, 0, 5, 10)) -> list:
    """Cenarios: 'e se o dolar subir/cair X%?'"""
    linhas = []
    for v in variacoes_pct:
        q = ParametrosImportacao(**{**asdict(p), "cambio": p.cambio * (1 + v / 100)})
        c = comparar(q, preco_local_litro)
        linhas.append({
            "variacao_dolar_pct": v,
            "cambio": round(q.cambio, 4),
            "importado_litro": c["importado_litro"],
            "local_litro": preco_local_litro,
            "decisao": c["decisao"],
        })
    return linhas
