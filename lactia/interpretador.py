"""Interpretador de frases: a parte "IA" que entende o que o usuario escreve.

Transforma frases simples em registros estruturados (dicionarios).

Frases que ja entende:
    "produtor Joao entregou 420 litros"
    "Joao entregou 420 litros ontem" / "... dia 10/12"     (Tarefa 1)
    "Joao 420, Maria 310, Pedro 150 litros"                (Tarefa 2)
    "Joao gordura 3,6 proteina 3,2 ccs 250 cbt 80"
    "gastei 850 de racao"
    "vendi 200 kg de queijo por 9.000"
    "dolar 5,40" / "peso argentino 0,0055" / "euro 6,10"   (Tarefa 3)

TAREFA: veja TAREFAS.md para ensinar novas frases ao interpretador.
"""

import re
import unicodedata
from datetime import date, timedelta

from .numeros import para_float

NUM = r"(\d[\d.,]*\d|\d)"

# (padrao da frase, codigo da moeda). "peso argentino" vem antes de "peso".
MOEDAS = [
    (r"dolar", "USD"),
    (r"peso\s+argentino", "ARS"),
    (r"peso\s+uruguaio", "UYU"),
    (r"euro", "EUR"),
]


def normalizar(frase: str) -> str:
    """Minusculas e sem acentos: 'Ração' -> 'racao'."""
    sem_acento = unicodedata.normalize("NFKD", frase)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(sem_acento.lower().split())


def extrair_data(f: str, hoje: date | None = None) -> str | None:
    """Tarefa 1: entende 'hoje', 'ontem', 'anteontem', 'dia 10/12' e '10/12/2026'."""
    hoje = hoje or date.today()
    if re.search(r"\banteontem\b", f):
        return (hoje - timedelta(days=2)).isoformat()
    if re.search(r"\bontem\b", f):
        return (hoje - timedelta(days=1)).isoformat()
    if re.search(r"\bhoje\b", f):
        return hoje.isoformat()
    m = re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?\b", f)
    if m:
        dia, mes = int(m.group(1)), int(m.group(2))
        ano = int(m.group(3)) if m.group(3) else hoje.year
        if ano < 100:
            ano += 2000
        try:
            d = date(ano, mes, dia)
        except ValueError:
            return None
        # "dia 20/12" dito em janeiro = dezembro do ano passado
        if not m.group(3) and d > hoje:
            d = date(ano - 1, mes, dia)
        return d.isoformat()
    return None


def _sem_data(f: str) -> str:
    """Tira a data da frase para nao confundir com os numeros de litros."""
    f = re.sub(r"\b(?:no\s+)?dia\s+\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", " ", f)
    f = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b", " ", f)
    f = re.sub(r"\b(?:hoje|ontem|anteontem)\b", " ", f)
    return " ".join(f.split())


def interpretar(frase: str, hoje: date | None = None) -> dict:
    f = normalizar(frase)
    data = extrair_data(f, hoje)
    registro = _interpretar(_sem_data(f))
    if registro["tipo"] == "desconhecido":
        registro["frase"] = frase
    if data:
        registro["data"] = data
        for r in registro.get("registros", []):
            r["data"] = data
    return registro


def _interpretar(f: str) -> dict:
    # 1) Coleta de leite: "produtor Joao entregou 420 litros"
    m = re.search(r"(?:produtor\s+)?([a-z]+)\s+entregou\s+" + NUM + r"\s*(?:l|litros?)\b", f)
    if m:
        return {
            "tipo": "coleta",
            "produtor": m.group(1).capitalize(),
            "litros": para_float(m.group(2)),
        }

    # 1b) Tarefa 2 - varios produtores: "Joao 420, Maria 310, Pedro 150 litros"
    if "litro" in f and "," in f:
        pares = re.findall(r"([a-z]+)\s+(\d[\d.]*(?:,\d+)?)(?=\s*(?:l\b|litros?\b|,|$|\s+e\s))", f)
        pares = [(n, v) for n, v in pares if n not in ("e", "litros", "litro")]
        if len(pares) >= 2:
            return {
                "tipo": "lote",
                "registros": [{"tipo": "coleta", "produtor": n.capitalize(),
                               "litros": para_float(v)} for n, v in pares],
            }

    # 2) Qualidade: "Joao gordura 3,6 proteina 3,2 ccs 250 cbt 80"
    if any(p in f for p in ("gordura", "proteina", "ccs", "cbt")):
        produtor = re.match(r"(?:produtor\s+)?([a-z]+)", f)
        registro = {"tipo": "qualidade",
                    "produtor": produtor.group(1).capitalize() if produtor else None}
        for campo in ("gordura", "proteina", "ccs", "cbt"):
            v = re.search(campo + r"\s*:?\s*" + NUM, f)
            if v:
                registro[campo] = para_float(v.group(1))
        return registro

    # 3) Despesa: "gastei 850 de racao"
    m = re.search(r"(?:gastei|paguei)\s+(?:r\$\s*)?" + NUM + r"\s*(?:reais\s*)?(?:de|com|em)?\s*(.*)", f)
    if m:
        return {
            "tipo": "despesa",
            "valor": para_float(m.group(1)),
            "descricao": m.group(2).strip() or "sem descricao",
        }

    # 4) Venda: "vendi 200 kg de queijo por 9.000"
    m = re.search(r"vendi\s+(.*?)\s+por\s+(?:r\$\s*)?" + NUM, f)
    if m:
        return {
            "tipo": "venda",
            "descricao": m.group(1).strip(),
            "valor": para_float(m.group(2)),
        }

    # 5) Cambio manual: "dolar 5,40", "peso argentino 0,0055" (Tarefa 3), "euro 6,10"
    for padrao, moeda in MOEDAS:
        m = re.search(padrao + r"\s+(?:a\s+|em\s+|esta\s+(?:a\s+)?)?(?:r\$\s*)?" + NUM, f)
        if m:
            return {"tipo": "cambio", "moeda": moeda, "valor": para_float(m.group(1))}

    return {"tipo": "desconhecido"}
