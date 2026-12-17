"""Peças do painel da carteira: alertas, calendário de vencimentos, mapa e recomendações.

Tudo é calculado a partir dos dados dos produtores (da demonstração ou cadastrados);
nada aqui inventa números.
"""

from __future__ import annotations

from datetime import date

from . import agroscore, financas
from .formato import brl, vezes

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# Coordenadas aproximadas (centro da cidade) dos municípios da demonstração.
CIDADES = {
    ("patos de minas", "MG"): (-18.58, -46.52), ("castro", "PR"): (-24.79, -50.01),
    ("sorriso", "MT"): (-12.55, -55.71), ("cuiabá", "MT"): (-15.60, -56.10),
    ("rio verde", "GO"): (-17.79, -50.93), ("chapecó", "SC"): (-27.10, -52.62),
}
# Sem a cidade na lista, o produtor aparece na capital do estado (posição aproximada).
CAPITAIS = {
    "AC": (-9.97, -67.81), "AL": (-9.67, -35.74), "AP": (0.03, -51.07), "AM": (-3.12, -60.02), "BA": (-12.97, -38.50),
    "CE": (-3.73, -38.53), "DF": (-15.79, -47.88), "ES": (-20.32, -40.34), "GO": (-16.69, -49.26), "MA": (-2.53, -44.30),
    "MT": (-15.60, -56.10), "MS": (-20.45, -54.62), "MG": (-19.92, -43.94), "PA": (-1.46, -48.50), "PB": (-7.12, -34.86),
    "PR": (-25.43, -49.27), "PE": (-8.05, -34.88), "PI": (-5.09, -42.80), "RJ": (-22.91, -43.17), "RN": (-5.79, -35.21),
    "RS": (-30.03, -51.23), "RO": (-8.76, -63.90), "RR": (2.82, -60.67), "SC": (-27.60, -48.55), "SP": (-23.55, -46.63),
    "SE": (-10.91, -37.07), "TO": (-10.18, -48.33),
}
CORES_FAIXA_MAPA = {"A": "#1f8a54", "B": "#5e9e2f", "C": "#c98a12", "D": "#d0662e", "E": "#b3261e"}


def coordenadas(produtor: dict) -> tuple[float, float, bool] | None:
    """(lat, lon, exata). exata=False quando usamos a capital do estado."""
    chave = ((produtor.get("municipio") or "").strip().lower(), (produtor.get("uf") or "").strip().upper())
    if chave in CIDADES:
        return (*CIDADES[chave], True)
    if chave[1] in CAPITAIS:
        return (*CAPITAIS[chave[1]], False)
    return None


def linhas_carteira(produtores: list[dict], precos: dict) -> list[dict]:
    linhas = []
    for p in produtores:
        a = agroscore.calcular(p, precos)
        ped = p.get("pedido") or {}
        linhas.append({"id": p["id"], "Produtor": p["nome"], "UF": p["uf"], "Atividade": p["atividade"],
                       "AgroScore": a["score"], "Faixa": a["faixa"], "Pedido (R$)": ped.get("valor", 0),
                       "Cobertura da dívida": a["indicadores"]["dscr"], "Sugestão": agroscore.sugestao(a)[0]})
    return linhas


def alertas(produtores: list[dict], precos: dict) -> list[dict]:
    """Lista de alertas da carteira, do mais grave para o mais leve."""
    saida = []
    for p in produtores:
        nome = p["nome"]
        pedido = financas.analisar_pedido(p, precos)
        ind = financas.indicadores(p, precos, parcela_extra_anual=pedido.get("parcela_anual", 0))
        pg = p.get("pagamentos", {})
        if pg.get("restricao"):
            saida.append({"nivel": 3, "icone": "⛔", "produtor": nome, "texto": "tem restrição ativa no mercado."})
        if ind["dscr"] < 1:
            saida.append({"nivel": 3, "icone": "🔴", "produtor": nome,
                          "texto": f"o caixa não cobre as parcelas com o crédito pedido ({vezes(ind['dscr'])})."})
        elif ind["dscr"] < financas.DSCR_ALVO:
            saida.append({"nivel": 2, "icone": "🟠", "produtor": nome,
                          "texto": f"a parcela aperta o caixa ({vezes(ind['dscr'])}, alvo {vezes(financas.DSCR_ALVO)})."})
        if pg.get("atrasos_12m", 0) > 0:
            saida.append({"nivel": 2, "icone": "🟡", "produtor": nome,
                          "texto": f"{pg['atrasos_12m']} atraso(s) nos últimos 12 meses."})
        fc = financas.fluxo_caixa(p, precos, incluir_pedido=True)
        neg = fc[fc["saldo"] < 0]
        if len(neg):
            saida.append({"nivel": 2, "icone": "📉", "produtor": nome,
                          "texto": f"caixa fica negativo em {neg['mes'].iloc[0]} se o crédito sair como pedido."})
    return sorted(saida, key=lambda a: -a["nivel"])


def vencimentos(produtores: list[dict], hoje: date | None = None, meses: int = 3) -> list[dict]:
    """Parcelas que vencem nos próximos meses (dívidas já existentes de cada produtor)."""
    hoje = hoje or date.today()
    saida = []
    for k in range(meses):
        m = (hoje.month - 1 + k) % 12 + 1
        ano = hoje.year + (hoje.month - 1 + k) // 12
        rotulo = f"{MESES[m - 1]}/{ano}"
        for p in produtores:
            for d in p.get("dividas", []):
                anual = d.get("periodicidade") == "anual"
                if anual and d.get("mes_vencimento") != m:
                    continue
                valor = d.get("parcela_anual", 0) if anual else d.get("parcela_anual", 0) / 12
                if valor <= 0:
                    continue
                saida.append({"ordem": k, "Mês": rotulo, "Produtor": p["nome"], "Credor": d.get("credor", ""),
                              "Tipo": "Parcela anual" if anual else "Parcela mensal", "Valor": valor})
    return saida


def recomendacoes(linhas: list[dict], lista_alertas: list[dict], precos: dict, referencias: dict) -> list[str]:
    """Frases curtas para o quadro 'Recomendações da IA' na visão geral."""
    if not linhas:
        return ["Cadastre um produtor para ver as recomendações."]
    n = len(linhas)
    bons = sum(1 for l in linhas if l["Faixa"] in ("A", "B"))
    frases = [f"**{bons} de {n}** produtores estão em risco baixo (faixas A e B)."]
    graves = [a for a in lista_alertas if a["nivel"] == 3]
    if graves:
        nomes = sorted({a["produtor"] for a in graves})
        frases.append("Revise primeiro: **" + ", ".join(nomes) + "** — o caixa não cobre o crédito pedido ou há restrição.")
    melhor = max(linhas, key=lambda l: l["AgroScore"])
    frases.append(f"Melhor perfil da carteira: **{melhor['Produtor']}** (AgroScore {melhor['AgroScore']}).")
    pedido = sum(l["Pedido (R$)"] for l in linhas)
    frases.append(f"Crédito pedido na carteira: **{brl(pedido)}**.")
    leite = referencias.get("leite")
    if leite:
        frases.append(f"Leite ao produtor: R$ {precos['leite']:.2f}".replace(".", ",")
                      + f"/litro ({leite['fonte']}, {leite['data']}). Custos de ração pesam na margem: acompanhe.")
    return frases


def resumo_kpis(linhas: list[dict]) -> dict:
    n = len(linhas)
    return {
        "n": n,
        "pedido": sum(l["Pedido (R$)"] for l in linhas),
        "score_medio": (sum(l["AgroScore"] for l in linhas) / n) if n else None,
        "risco_baixo": (sum(1 for l in linhas if l["Faixa"] in ("A", "B")) / n) if n else 0,
    }

