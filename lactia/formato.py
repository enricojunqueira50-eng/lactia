"""Formatacao no padrao brasileiro: R$ 2.291,00 e 1.250 L."""


def numero(valor: float, casas: int = 2) -> str:
    texto = f"{valor:,.{casas}f}"          # 2,291.00 (padrao americano)
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def brl(valor: float, casas: int = 2) -> str:
    return "R$ " + numero(valor, casas)


def litros(valor: float) -> str:
    return numero(valor, 0) + " L"


def descrever(reg: dict) -> str:
    """Frase amigavel para o que o interpretador entendeu."""
    quando = f" ({reg['data']})" if reg.get("data") else ""
    t = reg.get("tipo")
    if t == "coleta":
        return f"Coleta: {reg['produtor']} entregou {litros(reg['litros'])}{quando}"
    if t == "lote":
        partes = ", ".join(f"{r['produtor']} {litros(r['litros'])}" for r in reg["registros"])
        return f"{len(reg['registros'])} coletas: {partes}{quando}"
    if t == "qualidade":
        campos = [f"{c} {numero(reg[c], 1 if c in ('gordura', 'proteina') else 0)}"
                  for c in ("gordura", "proteina", "ccs", "cbt") if reg.get(c) is not None]
        return f"Análise de {reg['produtor']}: " + ", ".join(campos) + quando
    if t == "despesa":
        return f"Despesa: {brl(reg['valor'])} com {reg['descricao']}{quando}"
    if t == "venda":
        return f"Venda: {reg['descricao']} por {brl(reg['valor'])}{quando}"
    if t == "cambio":
        return f"Câmbio: 1 {reg['moeda']} = {brl(reg['valor'], 4)}{quando}"
    return str(reg)
