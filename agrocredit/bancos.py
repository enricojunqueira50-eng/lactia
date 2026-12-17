"""Ferramentas para bancos, cooperativas de crédito e financeiras que atendem o agro.

- Linhas de crédito rural do Plano Safra 2026/27 (taxas máximas oficiais) e qual linha o produtor se encaixa.
- Teste de estresse da carteira (preço, quebra de safra, custos e juros) e perda esperada.
- Checklist de conformidade do crédito rural (impedimentos sociais, ambientais e climáticos do MCR 2-9).

Taxas e regras mudam a cada Plano Safra e por resolução do CMN: confira sempre a fonte oficial antes de operar.
"""

from __future__ import annotations

import pandas as pd

from . import agroscore, financas

SAFRA = "2026/27 (contratações de 1º/07/2026 a 30/06/2027)"
FONTES = [
    ("MAPA – Plano Safra 2026/2027 (taxas máximas)",
     "https://www.gov.br/agricultura/pt-br/assuntos/politica-agricola/plano-safra/2026-2027/filipeta-plano-safra-2026-2027-defeso.pdf"),
    ("FAESP/Senar – Informe técnico 31/26 (enquadramento Pronaf e Pronamp)",
     "https://faespsenar.com.br/wp-content/uploads/2026/09/Informe-tecnico-no-31-26-Plano-Safra-2026-27_compressed.pdf"),
    ("Banco Central – Manual de Crédito Rural (MCR)", "https://www3.bcb.gov.br/mcr"),
]

PRONAF_RENDA_MAX = 500_000
PRONAMP_RENDA_MAX = 3_500_000

# (linha, público, juros máximos % a.a., para quê / observação)
LINHAS = [
    ("Pronaf Custeio – Faixa III", "Pronaf", 1.0, "Sociobiodiversidade, orgânicos e agroecologia"),
    ("Pronaf Custeio – Faixa I", "Pronaf", 2.0, "Alimentos básicos: arroz, feijão, mandioca, trigo, hortaliças, frutas, leite, aves de postura, peixes"),
    ("Pronaf Custeio – Faixa II", "Pronaf", 5.5, "Demais produtos e criações"),
    ("Pronaf Custeio – Faixa IV", "Pronaf", 7.5, "Soja, algodão e gado de corte"),
    ("Pronaf B (microcrédito)", "Pronaf", 0.5, "Renda familiar até R$ 60 mil, com bônus de adimplência"),
    ("Pronaf Mais Alimentos – máquinas", "Pronaf", 5.0, "Tratores, colheitadeiras e implementos"),
    ("Pronaf Jovem", "Pronaf", 2.0, "Jovens de 16 a 29 anos, até R$ 50 mil"),
    ("Pronamp (custeio e investimento)", "Pronamp", 9.0, "Médio produtor; investimento até R$ 600 mil por beneficiário"),
    ("Moderfrota Pronamp", "Pronamp", 11.5, "Máquinas para o médio produtor"),
    ("RenovAgro Ambiental / recuperação de pastagens", "Todos", 8.5, "Recuperar pasto degradado e práticas sustentáveis"),
    ("PCA – armazém até 12 mil t", "Todos", 8.0, "Construir armazém na fazenda"),
    ("RenovAgro e PCA", "Todos", 9.5, "Agricultura de baixo carbono e armazenagem"),
    ("Inovagro", "Todos", 11.5, "Tecnologia e inovação na fazenda"),
    ("Proirriga e Investimento Empresarial", "Todos", 11.5, "Irrigação e investimentos em geral"),
    ("Prodecoop e Procap-Agro", "Cooperativas", 12.0, "Cooperativas: investimento e capital de giro"),
    ("Custeio Empresarial", "Demais", 12.5, "Grande produtor (fora do Pronaf e Pronamp)"),
    ("Moderfrota", "Demais", 12.5, "Máquinas para o grande produtor"),
]
NOTA_SUSTENTAVEL = ("No custeio, a taxa pode cair até 1 ponto percentual por critérios de sustentabilidade "
                    "(inclui até 0,5 ponto para quem tem o CAR regular).")


def tabela_linhas() -> pd.DataFrame:
    return pd.DataFrame(LINHAS, columns=["Linha", "Público", "Juros máx. (% a.a.)", "Para quê"])


def enquadramento(renda_bruta: float, tem_caf: bool) -> dict:
    """Em qual grupo o produtor tende a se encaixar (regra simplificada; o banco confere os demais critérios)."""
    if tem_caf and renda_bruta <= PRONAF_RENDA_MAX:
        grupo, texto = "Pronaf", ("Agricultura familiar: com CAF válido e renda bruta familiar até R$ 500 mil, "
                                  "pode usar as linhas do Pronaf (juros de 0,5% a 7,5% ao ano).")
    elif renda_bruta <= PRONAMP_RENDA_MAX:
        grupo, texto = "Pronamp", ("Médio produtor: renda bruta anual até R$ 3,5 milhões (com pelo menos 80% vindo "
                                   "do agro) pode usar o Pronamp, a 9% ao ano.")
    else:
        grupo, texto = "Demais", ("Grande produtor: usa custeio empresarial (12,5% ao ano), as linhas de "
                                  "investimento (8% a 12,5%) ou recursos livres e CPR.")
    publicos = {"Pronaf": {"Pronaf", "Todos"}, "Pronamp": {"Pronamp", "Todos"}, "Demais": {"Demais", "Todos"}}[grupo]
    linhas = [l for l in LINHAS if l[1] in publicos]
    return {"grupo": grupo, "texto": texto, "linhas": pd.DataFrame(linhas, columns=["Linha", "Público",
                                                                                   "Juros máx. (% a.a.)", "Para quê"])}


def parcela_price(valor: float, taxa_aa: float, anos: int, carencia_anos: int = 0) -> float:
    """Parcela anual (Price) depois da carência, com juros capitalizados na carência."""
    i = taxa_aa / 100
    saldo = valor * (1 + i) ** carencia_anos
    n = max(1, anos - carencia_anos)
    return saldo / n if i == 0 else saldo * i / (1 - (1 + i) ** -n)


# ---------------------------------------------------------------- estresse da carteira
PD_PADRAO = {"A": 1.0, "B": 3.0, "C": 7.0, "D": 15.0, "E": 30.0}   # % de chance de não pagar em 12 meses (suposição)
LGD_PADRAO = 45.0                                                  # % perdida se não pagar, depois das garantias


def estresse(produtores: list[dict], precos: dict, queda_preco: float = 0.0, quebra_safra: float = 0.0,
             alta_custo: float = 0.0, juros_pp: float = 0.0, pd_faixa: dict | None = None,
             lgd: float = LGD_PADRAO) -> pd.DataFrame:
    """Cobertura das dívidas de cada produtor hoje e no cenário ruim, e a perda esperada."""
    pd_faixa = pd_faixa or PD_PADRAO
    linhas = []
    for p in produtores:
        ped = financas.analisar_pedido(p, precos)
        extra = ped.get("parcela_anual", 0)
        divida = financas.divida_total(p) + ((p.get("pedido") or {}).get("valor") or 0)
        antes = financas.indicadores(p, precos, parcela_extra_anual=extra)
        juros_extra = divida * juros_pp / 100
        depois = financas.indicadores(p, precos, choque_preco=-queda_preco, choque_volume=-quebra_safra,
                                      choque_custo=alta_custo, parcela_extra_anual=extra + juros_extra)
        letra = agroscore.calcular(p, precos)["faixa"]
        d1 = depois["dscr"]
        if d1 >= financas.DSCR_ALVO:
            situ = "OK"
        elif d1 >= 1:
            situ = "Apertado"
        else:
            situ = "Não paga"
        prob = pd_faixa.get(letra, 10.0) / 100
        if situ == "Não paga":
            prob = min(1.0, prob * 3)
        elif situ == "Apertado":
            prob = min(1.0, prob * 1.5)
        linhas.append({"Produtor": p["nome"], "Faixa": letra, "Exposição (R$)": divida,
                       "Cobertura hoje": antes["dscr"], "Cobertura no cenário": d1, "Situação": situ,
                       "Chance de não pagar": prob, "Perda esperada (R$)": divida * prob * lgd / 100})
    return pd.DataFrame(linhas)


def resumo_estresse(df: pd.DataFrame) -> dict:
    if not len(df):
        return {"exposicao": 0, "perda": 0, "nao_paga": 0, "apertado": 0, "exposicao_risco": 0, "pct_perda": 0}
    risco = df[df["Situação"] != "OK"]
    exp = float(df["Exposição (R$)"].sum())
    perda = float(df["Perda esperada (R$)"].sum())
    return {"exposicao": exp, "perda": perda, "pct_perda": perda / exp if exp else 0,
            "nao_paga": int((df["Situação"] == "Não paga").sum()), "apertado": int((df["Situação"] == "Apertado").sum()),
            "exposicao_risco": float(risco["Exposição (R$)"].sum())}


CENARIOS = {
    "Sem choque": (0, 0, 0, 0),
    "Preço cai 10%": (10, 0, 0, 0),
    "Seca (quebra de 20%)": (0, 20, 0, 0),
    "Juros sobem 3 pontos": (0, 0, 0, 3),
    "Tempestade perfeita": (10, 15, 5, 2),
}


# ---------------------------------------------------------------- conformidade
CHECKLIST = [
    ("CAR ativo (não cancelado nem suspenso)", "MCR 2-9: sem CAR válido não há crédito rural.", "SICAR / consulta pública do CAR"),
    ("Sem embargo ambiental do Ibama na área", "Imóvel com embargo por desmatamento ilegal fica impedido (há exceções previstas no MCR).",
     "Ibama – consulta de áreas embargadas"),
    ("Sem desmatamento recente não autorizado (PRODES)", "Desde 2/1/2026 o banco deve verificar supressão de vegetação nativa na área.",
     "MMA/INPE – PRODES; Bureau do BC"),
    ("Fora de terra indígena, quilombola e unidade de conservação de proteção integral", "Áreas sobrepostas são vedadas, com exceções para os próprios povos.",
     "Funai, Incra, ICMBio"),
    ("Empregador fora da 'lista suja' do trabalho escravo", "Inscritos no Cadastro de Empregadores ficam impedidos.",
     "Ministério do Trabalho – Cadastro de Empregadores"),
    ("Plantio dentro do zoneamento (ZARC)", "Exigido para Proagro e seguro com subvenção; reduz o risco climático.",
     "MAPA – Painel de Indicação de Riscos / app Plantio Certo"),
    ("Documentos do imóvel em dia (matrícula, CCIR, ITR)", "Base para garantia real e para comprovar a posse.",
     "Cartório, Incra (SNCR) e Receita Federal"),
    ("Enquadramento conferido (CAF para Pronaf / renda para Pronamp)", "Pronaf: CAF e renda até R$ 500 mil. Pronamp: renda até R$ 3,5 milhões.",
     "CAF (MDA) e declaração de renda"),
    ("Capacidade de pagamento com folga (cobertura ≥ 1,3)", "Caixa da fazenda cobre as parcelas com margem de segurança.",
     "Análise de crédito deste site"),
    ("Garantias registradas (CPR, penhor, alienação, hipoteca)", "Garantia formalizada e registrada reduz a perda se der errado.",
     "Cartório de Registro de Imóveis / registradora de CPR"),
    ("Seguro rural ou Proagro contratado", "Protege o banco e o produtor contra seca, geada e granizo.",
     "Seguradoras habilitadas / Proagro"),
]


def checklist_df(marcados: dict | None = None) -> pd.DataFrame:
    marcados = marcados or {}
    return pd.DataFrame([{"OK": bool(marcados.get(i, False)), "Item": t, "Por quê": pq, "Onde conferir": onde}
                         for i, (t, pq, onde) in enumerate(CHECKLIST)])


def parecer_conformidade(df: pd.DataFrame, nome: str) -> str:
    ok = df[df["OK"]]["Item"].tolist()
    falta = df[~df["OK"]]["Item"].tolist()
    criticos = [t for t in falta if any(k in t for k in ("CAR", "embargo", "PRODES", "indígena", "lista suja"))]
    linhas = [f"Checklist de conformidade – {nome}", f"Itens conferidos: {len(ok)} de {len(df)}."]
    if criticos:
        linhas.append("ATENÇÃO – impedimentos do MCR 2-9 ainda não conferidos: " + "; ".join(criticos) + ".")
    if falta:
        linhas.append("Pendências: " + "; ".join(falta) + ".")
    else:
        linhas.append("Todos os itens conferidos.")
    linhas.append("Conferência feita pelo analista. Regras sujeitas a atualização do MCR/Banco Central.")
    return "\n".join(linhas)
