"""Dossiê de crédito em PDF para o comitê do banco ou da cooperativa (fpdf2).

gerar_dossie(prod, precos, analise, parecer="", decisao="", analista="") -> bytes
"""

from __future__ import annotations

from datetime import datetime

from . import AVISO_DECISAO, financas, riscos
from .agroscore import sugestao
from .formato import brl, numero, pct, vezes
from .produtores import PRODUTOS

AZUL = (11, 37, 64)
VERDE = (31, 138, 84)
DOURADO = (214, 163, 52)
CINZA = (95, 105, 115)
CLARO = (238, 243, 240)

_TROCAS = {"—": "-", "–": "-", "•": "-", "≥": ">=", "≤": "<=", "→": "->", "“": '"', "”": '"',
           "’": "'", "‘": "'", "…": "...", "×": "x", " ": " "}


def _t(texto) -> str:
    """Deixa o texto compatível com as fontes padrão do PDF (Latin-1)."""
    s = str(texto)
    for a, b in _TROCAS.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def _titulo(pdf, texto):
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*AZUL)
    pdf.cell(0, 7, _t(texto), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*VERDE)
    pdf.set_line_width(0.6)
    y = pdf.get_y()
    pdf.line(15, y, 195, y)
    pdf.ln(2)
    pdf.set_text_color(0, 0, 0)


def _linha(pdf, rotulo, valor, largura=70):
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*CINZA)
    pdf.cell(largura, 6, _t(rotulo))
    pdf.set_text_color(0, 0, 0)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, _t(valor), new_x="LMARGIN", new_y="NEXT")


def _tabela(pdf, cabecalho, linhas, larguras):
    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(*CLARO)
    for c, w in zip(cabecalho, larguras):
        pdf.cell(w, 7, _t(c), border=0, fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", "", 9)
    for lin in linhas:
        for c, w in zip(lin, larguras):
            pdf.cell(w, 6, _t(c))
        pdf.ln()


def gerar_dossie(prod: dict, precos: dict, analise: dict, parecer: str = "",
                 decisao: str = "", analista: str = "") -> bytes:
    from fpdf import FPDF  # importado aqui para o resto do sistema funcionar sem a biblioteca

    ind = analise["indicadores"]
    ped_info = analise["pedido"]
    ped = prod.get("pedido") or {}
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(True, margin=18)
    pdf.set_margins(15, 15, 15)
    pdf.add_page()

    # Cabeçalho
    pdf.set_fill_color(*AZUL)
    pdf.rect(0, 0, 210, 34, "F")
    pdf.set_fill_color(*VERDE)
    pdf.rect(0, 34, 210, 2, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(15, 8)
    pdf.cell(0, 9, _t("AgroCredit AI  |  Dossiê de crédito rural"))
    pdf.set_font("Helvetica", "", 10)
    pdf.set_xy(15, 20)
    pdf.cell(0, 6, _t(f"Gerado em {datetime.now():%d/%m/%Y %H:%M}  -  Inteligência financeira para quem produz"))
    pdf.set_text_color(0, 0, 0)
    pdf.set_y(42)

    # Produtor e pedido
    _titulo(pdf, "1. Produtor e pedido")
    _linha(pdf, "Produtor / propriedade", f"{prod['nome']}  ({prod.get('documento', '')})")
    _linha(pdf, "Local e atividade", f"{prod.get('municipio', '')}/{prod.get('uf', '')} - {prod.get('atividade', '')}")
    _linha(pdf, "Área e rebanho", f"{numero(prod.get('area_ha', 0))} ha  -  {numero(prod.get('rebanho', 0))} cabeças")
    prods = ", ".join(f"{PRODUTOS[i['produto']]['nome']}: {numero(i['volume_anual'])} "
                      f"{PRODUTOS[i['produto']]['unidade']}/ano" for i in prod.get("producao", []))
    _linha(pdf, "Produção anual", prods or "-")
    if ped.get("valor"):
        _linha(pdf, "Crédito solicitado", f"{brl(ped['valor'])} - {ped.get('finalidade', '')}")
        _linha(pdf, "Condições simuladas",
               f"{ped['prazo_meses']} meses, {pct(ped['taxa_aa'], 1)} a.a., carência {ped.get('carencia_meses', 0)} meses, "
               f"{ped.get('sistema', 'Price')}")

    # AgroScore
    _titulo(pdf, "2. AgroScore (experimental)")
    y0 = pdf.get_y()
    pdf.set_fill_color(*AZUL)
    pdf.rect(15, y0, 48, 30, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 26)
    pdf.set_xy(15, y0 + 4)
    pdf.cell(48, 12, str(analise["score"]), align="C")
    pdf.set_font("Helvetica", "", 9)
    pdf.set_xy(15, y0 + 17)
    pdf.cell(48, 5, _t(f"de 1000 - Faixa {analise['faixa']}"), align="C")
    pdf.set_xy(15, y0 + 22)
    pdf.cell(48, 5, _t(analise["faixa_nome"]), align="C")
    pdf.set_text_color(0, 0, 0)
    y = y0
    for nome, valor in analise["pilares"].items():
        pdf.set_xy(70, y)
        pdf.set_font("Helvetica", "", 9)
        pdf.cell(48, 5.5, _t(nome))
        pdf.set_fill_color(*CLARO)
        pdf.rect(120, y + 1, 60, 3.5, "F")
        pdf.set_fill_color(*VERDE)
        pdf.rect(120, y + 1, 60 * valor / 100, 3.5, "F")
        pdf.set_xy(182, y)
        pdf.cell(13, 5.5, numero(valor), align="R")
        y += 6
    pdf.set_y(y0 + 33)

    # Indicadores
    _titulo(pdf, "3. Indicadores financeiros (cenário base, com o crédito pedido)")
    _linha(pdf, "Receita anual estimada", brl(ind["receita"]))
    _linha(pdf, "Custos (insumos + fixos) e retirada", brl(ind["insumos"] + ind["custo_fixo"] + ind["retirada"]))
    _linha(pdf, "Geração de caixa anual", f"{brl(ind['geracao_caixa'])}  (margem {pct(ind['margem'])})")
    _linha(pdf, "Parcelas por ano (atuais + nova)", brl(ind["servico_divida"]))
    _linha(pdf, "Cobertura da dívida (DSCR)", f"{vezes(ind['dscr'])}  (alvo: {numero(financas.DSCR_ALVO, 1)}x)")
    _linha(pdf, "Dívida total atual / patrimônio", f"{brl(ind['divida_total'])} / {brl(ind['patrimonio'])} "
                                                 f"(LTV {pct(ind['ltv'])})")
    cap = ped_info.get("capacidade", {})
    if cap:
        _linha(pdf, "Capacidade de crédito estimada", f"até {brl(cap['credito_max'])} "
                                                     f"(parcela de até {brl(cap['parcela_mensal_max'])}/mês)")

    # Cenários
    _titulo(pdf, "4. Testes de estresse")
    cen = riscos.cenarios(prod, precos)
    _tabela(pdf, ["Cenário", "Geração de caixa", "Parcelas/ano", "DSCR", "Paga?"],
            [[r.cenario, brl(r.geracao_caixa), brl(r.servico_divida), vezes(r.dscr),
              "Sim" if r.paga_dividas else "Não"] for r in cen.itertuples()],
            [72, 34, 30, 22, 20])

    # Pontos
    _titulo(pdf, "5. Pontos fortes e pontos de atenção")
    pdf.set_font("Helvetica", "", 9.5)
    for m in analise["pontos_fortes"]:
        pdf.multi_cell(0, 5.2, _t(f"+  {m}"), new_x="LMARGIN", new_y="NEXT")
    for m in analise["pontos_de_atencao"]:
        pdf.multi_cell(0, 5.2, _t(f"!  {m}"), new_x="LMARGIN", new_y="NEXT")

    # Sugestão e decisão
    rotulo, texto = sugestao(analise)
    _titulo(pdf, "6. Sugestão da IA e decisão humana")
    _linha(pdf, "Sugestão da AgroCredit AI", rotulo)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5.2, _t(texto), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    _linha(pdf, "Parecer do analista", "")
    pdf.set_font("Helvetica", "", 9.5)
    pdf.multi_cell(0, 5.2, _t(parecer or "(a preencher pelo analista)"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1)
    _linha(pdf, "Decisão do comitê", decisao or "(pendente)")
    _linha(pdf, "Responsável", analista or "_______________________________")

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*CINZA)
    pdf.multi_cell(0, 4.2, _t(AVISO_DECISAO + " Valores de mercado são referências e devem ser conferidos. "
                              "Dados tratados com autorização do produtor (LGPD)."))
    return bytes(pdf.output())
