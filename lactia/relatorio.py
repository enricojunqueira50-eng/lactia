"""Tarefa 19: relatorio de pagamento em PDF (biblioteca fpdf2).

gerar_pdf(itens, mes) -> bytes de um PDF com uma pagina por produtor.
"""

from datetime import date

from .formato import brl, litros, numero

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]

NOMES_AJUSTES = {"gordura": "Bônus de gordura", "proteina": "Bônus de proteína",
                 "ccs": "CCS (células somáticas)", "cbt": "CBT (bactérias)"}


def nome_mes(mes: str) -> str:
    ano, m = mes.split("-")
    return f"{MESES[int(m) - 1]} de {ano}"


def _pagina(pdf, item: dict, mes: str, laticinio: str) -> None:
    verde, cinza = (46, 110, 64), (110, 110, 110)
    pdf.add_page()
    pdf.set_fill_color(*verde)
    pdf.rect(0, 0, 210, 32, "F")
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_xy(15, 9)
    pdf.cell(0, 9, "Agro Mind Dairy - Demonstrativo de Pagamento")
    pdf.set_font("Helvetica", "", 11)
    pdf.set_xy(15, 19)
    pdf.cell(0, 7, f"{laticinio}  |  Referência: {nome_mes(mes)}")

    pdf.set_text_color(0, 0, 0)
    pdf.set_xy(15, 42)
    pdf.set_font("Helvetica", "B", 15)
    pdf.cell(0, 9, f"Produtor: {item['produtor']}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)

    def linha(rotulo, valor, negrito=False):
        pdf.set_font("Helvetica", "B" if negrito else "", 11)
        pdf.cell(110, 8, rotulo, border="B")
        pdf.cell(65, 8, valor, border="B", align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 9, "Entregas e qualidade", new_x="LMARGIN", new_y="NEXT")
    linha("Leite entregue no mês", litros(item["litros"]))
    for campo, rotulo, casas, un in (("gordura", "Gordura", 1, "%"), ("proteina", "Proteína", 1, "%"),
                                     ("ccs", "CCS", 0, " mil/mL"), ("cbt", "CBT", 0, " mil UFC/mL")):
        v = item.get(campo)
        linha(rotulo, "sem análise" if v is None else numero(v, casas) + un)

    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 9, "Cálculo do preço por litro", new_x="LMARGIN", new_y="NEXT")
    linha("Preço base", brl(item["preco_base"], 4))
    for campo, ajuste in (item.get("ajustes") or {}).items():
        if ajuste:
            sinal = "+" if ajuste > 0 else "-"
            linha(NOMES_AJUSTES.get(campo, campo), f"{sinal} {brl(abs(ajuste), 4)}")
    linha("Preço final por litro", brl(item["preco_final"], 4), negrito=True)

    pdf.ln(8)
    pdf.set_fill_color(232, 244, 234)
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(110, 14, "  VALOR A RECEBER", fill=True)
    pdf.cell(65, 14, brl(item["total"]) + "  ", fill=True, align="R", new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(-30)
    pdf.set_font("Helvetica", "", 8)
    pdf.set_text_color(*cinza)
    pdf.multi_cell(0, 4, f"Gerado pelo Agro Mind Dairy em {date.today():%d/%m/%Y}. Valores calculados pelas "
                         "regras de pagamento por qualidade cadastradas no sistema. "
                         "Em caso de dúvida, procure o laticínio.")


def gerar_pdf(itens: list[dict], mes: str, laticinio: str = "Laticínio") -> bytes:
    try:
        from fpdf import FPDF
    except ImportError as exc:
        raise RuntimeError("Falta a biblioteca fpdf2. Feche o painel e rode o INICIAR.bat "
                           "de novo para instalar.") from exc
    pdf = FPDF(format="A4")
    pdf.set_auto_page_break(False)
    pdf.set_margins(15, 15, 15)
    for item in itens:
        _pagina(pdf, item, mes, laticinio)
    return bytes(pdf.output())
