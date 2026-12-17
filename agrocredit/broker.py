"""Broker Agro: a mesa de negócios do corretor do agro, do jeito de quem usa.

O broker conecta quem vende e quem compra (grãos, leite, boi, café, açúcar, fertilizantes,
máquinas... o que for) e ganha comissão ou a diferença de preço. Aqui nada vem pronto:
a pessoa preenche as próprias tabelas, o sistema cruza e calcula, e a proposta é escrita por ela.
"""

from __future__ import annotations

import io
import math
import re
import unicodedata
from urllib.parse import quote

import pandas as pd

from .formato import brl, numero

COL_OFERTAS = ["Vendedor", "Produto", "Quantidade", "Unidade", "Preço pedido (R$/un)", "Local", "Disponível em",
               "Observações"]
COL_PROCURAS = ["Comprador", "Produto", "Quantidade", "Unidade", "Preço que paga (R$/un)", "Local", "Pagamento",
                "Observações"]
COL_NEGOCIOS = ["Produto", "Vendedor", "Comprador", "Quantidade", "Unidade", "Preço de compra (R$/un)",
                "Preço de venda (R$/un)", "Comissão (%)", "Frete (R$/un)", "Entrega", "Pagamento", "Status"]
COL_CHECKLIST = ["Feito", "Item"]
STATUS = ["Negociando", "Proposta enviada", "Fechado", "Perdido"]
CHECKLIST_PADRAO = [
    "Contrato por escrito (volume, preço, prazo e multa)",
    "Qualidade e classificação combinadas",
    "Frete: quem paga e onde entrega",
    "Prazo e forma de pagamento",
    "Garantia para o caso de não entregar ou não pagar",
    "Nota fiscal e documentos em dia",
    "Minha comissão combinada por escrito",
    "Consulta de restrições do comprador e do vendedor",
]
ABAS_EXCEL = {"ofertas": "Quem vende", "procuras": "Quem compra", "negocios": "Negócios", "checklist": "Checklist"}
COLUNAS = {"ofertas": COL_OFERTAS, "procuras": COL_PROCURAS, "negocios": COL_NEGOCIOS, "checklist": COL_CHECKLIST}


# ---------------------------------------------------------------- tabelas
# Todas as células são texto livre: a pessoa escreve "1.000", "120,50", "R$ 3.000" ou "2%" e o sistema entende.
def tabela_vazia(colunas: list[str], linhas: int = 3) -> pd.DataFrame:
    """Tabela com algumas linhas em branco, pronta para preencher."""
    dados = {}
    for c in colunas:
        if c == "Feito":
            dados[c] = [False] * linhas
        elif c == "Status":
            dados[c] = [STATUS[0]] * linhas
        else:
            dados[c] = [""] * linhas
    return pd.DataFrame(dados)


def checklist_inicial() -> pd.DataFrame:
    return pd.DataFrame({"Feito": [False] * len(CHECKLIST_PADRAO), "Item": CHECKLIST_PADRAO})


def _txt(v) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    if isinstance(v, float):
        return str(v).replace(".", ",")
    return str(v).strip()


def _num(v) -> float:
    """Lê número escrito do jeito brasileiro ou não: '1.000', '1.234,56', '120,5', 'R$ 3.000', '2%', '600 sc'."""
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return 0.0 if (isinstance(v, float) and math.isnan(v)) else float(v)
    t = _txt(v)
    m = re.search(r"-?\d[\d.,]*", t)
    if not m:
        return 0.0
    n = m.group(0).rstrip(".,")
    if "." in n and "," in n:
        n = n.replace(".", "").replace(",", ".") if n.rfind(",") > n.rfind(".") else n.replace(",", "")
    elif "," in n:
        n = n.replace(".", "").replace(",", ".") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", n) is None else n.replace(",", "")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", n):
        n = n.replace(".", "")
    try:
        return float(n)
    except ValueError:
        return 0.0


def preenchidas(df: pd.DataFrame, chave: str = "Produto") -> pd.DataFrame:
    """Só as linhas em que a pessoa escreveu alguma coisa na coluna-chave."""
    if df is None or not len(df) or chave not in df:
        return pd.DataFrame(columns=list(df.columns) if df is not None else [])
    return df[df[chave].map(_txt) != ""].reset_index(drop=True)


def com_algo(df: pd.DataFrame) -> pd.DataFrame:
    """Linhas em que a pessoa escreveu qualquer coisa (para salvar sem perder nada)."""
    if df is None or not len(df):
        return pd.DataFrame(columns=list(df.columns) if df is not None else [])
    textos = [c for c in df.columns if c not in ("Feito", "Status")]
    return df[df[textos].map(_txt).ne("").any(axis=1)].reset_index(drop=True)


def ajustar_colunas(df: pd.DataFrame, colunas: list[str]) -> pd.DataFrame:
    """Garante as colunas esperadas, todas como texto (útil ao abrir uma planilha salva antes)."""
    df = df.copy()
    for c in colunas:
        if c not in df:
            df[c] = False if c == "Feito" else ""
    df = df[colunas].reset_index(drop=True)
    for c in colunas:
        if c == "Feito":
            df[c] = df[c].map(lambda v: (_txt(v).lower() in ("true", "1", "sim", "x", "verdadeiro"))
                              if isinstance(v, str) else (bool(v) and not (isinstance(v, float) and math.isnan(v))))
        elif c == "Status":
            df[c] = df[c].map(lambda v: _txt(v) if _txt(v) in STATUS else STATUS[0])
        else:
            df[c] = df[c].map(_txt).astype("object")
    return df


def com_edicoes(base: pd.DataFrame, estado: dict, colunas: list[str]) -> pd.DataFrame:
    """Aplica o que a pessoa mudou na tabela (linhas editadas, apagadas e novas)."""
    df = base.copy().reset_index(drop=True)
    for i, mud in (estado or {}).get("edited_rows", {}).items():
        for col, val in mud.items():
            if col in df.columns and int(i) in df.index:
                df.at[int(i), col] = val
    apagar = [i for i in (estado or {}).get("deleted_rows", []) if i in df.index]
    if apagar:
        df = df.drop(index=apagar)
    novas = [r for r in (estado or {}).get("added_rows", []) if r]
    if novas:
        df = pd.concat([df, pd.DataFrame(novas)], ignore_index=True)
    return ajustar_colunas(df, colunas)


# ---------------------------------------------------------------- cruzamento
def _norm(texto) -> str:
    t = unicodedata.normalize("NFKD", _txt(texto).lower())
    return " ".join("".join(ch for ch in t if not unicodedata.combining(ch)).split())


def mesmo_produto(a, b) -> bool:
    """'Soja', 'soja em grão' e 'SOJA' combinam; 'milho' e 'soja' não."""
    na, nb = _norm(a), _norm(b)
    if not na or not nb:
        return False
    return na == nb or na in nb or nb in na


def encaixes(ofertas: pd.DataFrame, procuras: pd.DataFrame) -> list[dict]:
    """Cruza quem vende com quem compra pelo nome do produto e mostra a diferença de preço."""
    saida = []
    for _, o in preenchidas(ofertas).iterrows():
        for _, p in preenchidas(procuras).iterrows():
            if not mesmo_produto(o["Produto"], p["Produto"]):
                continue
            qo, qp = _num(o["Quantidade"]), _num(p["Quantidade"])
            qtd = min(qo, qp) if qo and qp else (qo or qp)
            compra, venda = _num(o["Preço pedido (R$/un)"]), _num(p["Preço que paga (R$/un)"])
            dif = venda - compra if compra and venda else None
            uo, up = _txt(o["Unidade"]), _txt(p["Unidade"])
            saida.append({
                "produto": _txt(o["Produto"]), "vendedor": _txt(o["Vendedor"]), "comprador": _txt(p["Comprador"]),
                "quantidade": qtd, "unidade": uo or up, "preco_compra": compra, "preco_venda": venda,
                "diferenca_un": dif, "diferenca_total": dif * qtd if dif is not None else None,
                "unidades_ok": not uo or not up or _norm(uo) == _norm(up),
                "local_venda": _txt(o["Local"]), "local_compra": _txt(p["Local"]),
                "pagamento": _txt(p["Pagamento"]), "disponivel": _txt(o["Disponível em"]),
            })
    return sorted(saida, key=lambda e: -(e["diferenca_total"] or 0))


def encaixe_para_negocio(e: dict) -> dict:
    def n(v, casas=0):
        return numero(v, casas) if v else ""
    return {"Produto": e["produto"], "Vendedor": e["vendedor"], "Comprador": e["comprador"],
            "Quantidade": n(e["quantidade"]), "Unidade": e["unidade"],
            "Preço de compra (R$/un)": n(e["preco_compra"], 2), "Preço de venda (R$/un)": n(e["preco_venda"], 2),
            "Comissão (%)": "", "Frete (R$/un)": "",
            "Entrega": e["local_compra"] or e["local_venda"], "Pagamento": e["pagamento"], "Status": STATUS[0]}


# ---------------------------------------------------------------- resultado
def calcular(negocios: pd.DataFrame) -> pd.DataFrame:
    """Acrescenta as contas: valor do negócio, comissão, margem de revenda e o seu ganho."""
    df = preenchidas(negocios).copy()
    if not len(df):
        return df.assign(**{"Valor do negócio": [], "Sua comissão": [], "Margem de revenda": [], "Seu ganho": []})
    qtd = df["Quantidade"].map(_num)
    venda = df["Preço de venda (R$/un)"].map(_num)
    compra = df["Preço de compra (R$/un)"].map(_num)
    frete = df["Frete (R$/un)"].map(_num)
    com = df["Comissão (%)"].map(_num)
    df["Valor do negócio"] = qtd * venda
    df["Sua comissão"] = df["Valor do negócio"] * com / 100
    tem_revenda = (compra > 0) & (venda > 0)
    df["Margem de revenda"] = ((venda - compra - frete) * qtd).where(tem_revenda, 0.0)
    df["Seu ganho"] = df["Sua comissão"] + df["Margem de revenda"]
    df["Status"] = df["Status"].map(lambda s: _txt(s) or STATUS[0])
    return df


def resumo(calc: pd.DataFrame) -> dict:
    if not len(calc):
        return {"n": 0, "aberto": 0.0, "fechado": 0.0, "ganho_fechado": 0.0, "ganho_previsto": 0.0, "perdas": 0}
    fechado = calc["Status"] == "Fechado"
    aberto = ~calc["Status"].isin(["Fechado", "Perdido"])
    return {"n": len(calc),
            "aberto": float(calc.loc[aberto, "Valor do negócio"].sum()),
            "fechado": float(calc.loc[fechado, "Valor do negócio"].sum()),
            "ganho_fechado": float(calc.loc[fechado, "Seu ganho"].sum()),
            "ganho_previsto": float(calc.loc[aberto, "Seu ganho"].sum()),
            "perdas": int((calc["Seu ganho"] < 0).sum())}


# ---------------------------------------------------------------- proposta
CAMPOS_PROPOSTA = ["Produto", "Quantidade", "Preço", "Valor total", "Entrega", "Pagamento"]


def linhas_do_negocio(neg: dict, campos: list[str]) -> str:
    """Só as informações que a pessoa escolheu, uma por linha, para ela encaixar no texto dela."""
    un = _txt(neg.get("Unidade"))
    qtd, preco = _num(neg.get("Quantidade")), _num(neg.get("Preço de venda (R$/un)"))
    partes = {
        "Produto": f"Produto: {_txt(neg.get('Produto'))}" if _txt(neg.get("Produto")) else "",
        "Quantidade": f"Quantidade: {numero(qtd)} {un}".strip() if qtd else "",
        "Preço": f"Preço: R$ {numero(preco, 2)}" + (f" por {un}" if un else "") if preco else "",
        "Valor total": f"Valor total: {brl(qtd * preco)}" if qtd and preco else "",
        "Entrega": f"Entrega: {_txt(neg.get('Entrega'))}" if _txt(neg.get("Entrega")) else "",
        "Pagamento": f"Pagamento: {_txt(neg.get('Pagamento'))}" if _txt(neg.get("Pagamento")) else "",
    }
    return "\n".join(partes[c] for c in campos if partes.get(c))


def link_whatsapp(texto: str) -> str:
    """Abre o WhatsApp com o texto escrito; a pessoa escolhe o contato e envia."""
    return "https://wa.me/?text=" + quote(texto)


# ---------------------------------------------------------------- salvar / abrir
def exportar_excel(tabelas: dict[str, pd.DataFrame]) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for chave, aba in ABAS_EXCEL.items():
            df = tabelas.get(chave)
            if df is None:
                continue
            com_algo(df).to_excel(w, sheet_name=aba, index=False)
    return buf.getvalue()


def importar_excel(conteudo: bytes) -> dict[str, pd.DataFrame]:
    """Abre uma planilha salva pelo site (ou feita pela pessoa com as mesmas abas)."""
    abas = pd.read_excel(io.BytesIO(conteudo), sheet_name=None, dtype=str, keep_default_na=False)
    saida = {}
    for chave, nome in ABAS_EXCEL.items():
        if nome in abas:
            saida[chave] = ajustar_colunas(abas[nome], COLUNAS[chave])
    if not saida:
        raise ValueError("Não achei as abas Quem vende, Quem compra, Negócios ou Checklist na planilha.")
    return saida
