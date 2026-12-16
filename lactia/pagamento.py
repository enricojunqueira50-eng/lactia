"""Pagamento do produtor por qualidade do leite.

Todas as regras ficam em REGRAS_PADRAO para voce ajustar
conforme a politica do laticinio. Os valores sao EXEMPLOS.

Unidades:
    gordura, proteina -> %
    ccs -> mil celulas/mL
    cbt -> mil UFC/mL
"""

REGRAS_PADRAO = {
    "preco_base_litro": 2.50,       # R$ por litro (exemplo)
    "gordura_ref": 3.0,             # acima disso ganha bonus
    "bonus_gordura_por_0_1": 0.02,  # R$/L a cada 0,1 ponto acima da referencia
    "proteina_ref": 2.9,
    "bonus_proteina_por_0_1": 0.02,
    # CCS: (limite, ajuste R$/L) - primeira faixa que servir
    "faixas_ccs": [(200, 0.03), (400, 0.0), (500, -0.02), (float("inf"), -0.05)],
    "faixas_cbt": [(100, 0.03), (300, 0.0), (float("inf"), -0.05)],
}


def _faixa(valor, faixas):
    for limite, ajuste in faixas:
        if valor <= limite:
            return ajuste
    return 0.0


def preco_por_litro(qualidade: dict, regras: dict = REGRAS_PADRAO) -> dict:
    """Calcula o preco final por litro e mostra cada ajuste."""
    ajustes = {}

    g = qualidade.get("gordura")
    if g is not None and g > regras["gordura_ref"]:
        passos = round((g - regras["gordura_ref"]) / 0.1, 6)
        ajustes["gordura"] = int(passos) * regras["bonus_gordura_por_0_1"]

    p = qualidade.get("proteina")
    if p is not None and p > regras["proteina_ref"]:
        passos = round((p - regras["proteina_ref"]) / 0.1, 6)
        ajustes["proteina"] = int(passos) * regras["bonus_proteina_por_0_1"]

    if qualidade.get("ccs") is not None:
        ajustes["ccs"] = _faixa(qualidade["ccs"], regras["faixas_ccs"])
    if qualidade.get("cbt") is not None:
        ajustes["cbt"] = _faixa(qualidade["cbt"], regras["faixas_cbt"])

    preco = regras["preco_base_litro"] + sum(ajustes.values())
    return {
        "preco_base": regras["preco_base_litro"],
        "ajustes": {k: round(v, 4) for k, v in ajustes.items()},
        "preco_final": round(preco, 4),
    }


def pagamento_produtor(litros: float, qualidade: dict, regras: dict = REGRAS_PADRAO) -> dict:
    r = preco_por_litro(qualidade, regras)
    r["litros"] = litros
    r["total"] = round(litros * r["preco_final"], 2)
    return r
