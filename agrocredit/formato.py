"""Formatos brasileiros: R$ 1.234,56 · 12,5% · 1.234."""


def numero(v: float, casas: int = 0) -> str:
    if v is None:
        return "—"
    if v in (float("inf"), float("-inf")):
        return "sem dívida" if v > 0 else "—"
    s = f"{v:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def brl(v: float, casas: int = 0) -> str:
    if v is None:
        return "—"
    sinal = "-" if v < 0 else ""
    return f"{sinal}R$ {numero(abs(v), casas)}"


def pct(v: float, casas: int = 0) -> str:
    return "—" if v is None else f"{numero(v * 100, casas)}%"


def vezes(v: float) -> str:
    """DSCR: 1,45x (ou 'sem dívida')."""
    if v == float("inf"):
        return "sem dívida"
    return f"{numero(v, 2)}x"
