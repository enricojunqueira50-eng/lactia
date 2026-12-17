"""AgroCredit AI - inteligência de crédito para o agronegócio (painel web para bancos e cooperativas).

Rodar no computador:  streamlit run app.py
Todos os produtores da demonstração são fictícios.
"""

import altair as alt
import pandas as pd
import streamlit as st

from agrocredit import (AVISO_DECISAO, agroscore, assistente, broker, chat, dossie, expansao, financas, mercado,
                        painel, riscos, simulador, visual, whatsapp)
from agrocredit.formato import brl, numero, pct, vezes
from agrocredit.produtores import ATIVIDADES, Carteira, novo_produtor

st.set_page_config(page_title="AgroCredit AI · Inteligência financeira para quem produz",
                   page_icon="🌾", layout="wide", initial_sidebar_state="auto")


@st.cache_data(show_spinner=False)
def fundo_uri() -> str:
    return visual.fundo_data_uri()


FUNDO = fundo_uri()
st.markdown(visual.css(FUNDO), unsafe_allow_html=True)

VERDE, AZUL, DOURADO, VERMELHO = "#247A52", "#2E6FA7", "#C98A12", "#B5452F"

ss = st.session_state
if "carteira" not in ss:
    ss.carteira = Carteira()
if "ajustes_preco" not in ss:
    ss.ajustes_preco = {}
carteira: Carteira = ss.carteira
if "_ir_produtor_id" in ss:                       # troca pedida por uma tela (aplicada antes dos widgets)
    ss.produtor_id = ss.pop("_ir_produtor_id")


@st.cache_data(ttl=3600, show_spinner=False)
def dolar_selic():
    return mercado.dolar(), mercado.selic()


@st.cache_data(ttl=3600, show_spinner=False)
def historico_dolar():
    try:
        from lactia.cambio import buscar_historico
        return buscar_historico(dias=120)
    except Exception:
        return []


PRECOS = mercado.precos(ss.ajustes_preco)
produtores = carteira.todos()
NOMES = {p["id"]: f"{p['nome']} ({p['uf']})" for p in produtores}
if ss.get("produtor_id") not in NOMES:
    ss.produtor_id = produtores[0]["id"]


# ---------------------------------------------------------------- Ajudas de navegação
def ir(destino: str) -> None:
    """Usado em botões (on_click): a troca de página acontece no começo da próxima execução."""
    ss._ir_pagina = destino


def mandar_pergunta(texto: str) -> None:
    """Leva uma pergunta para o Assistente IA (abre conversa nova se a atual já tiver mensagens)."""
    if "conversas" not in ss:
        c = chat.nova_conversa()
        ss.conversas, ss.conversa_id = {c["id"]: c}, c["id"]
    atual = ss.conversas.get(ss.get("conversa_id"))
    if not atual or atual["msgs"]:
        c = chat.nova_conversa()
        ss.conversas[c["id"]] = c
        ss.conversa_id = c["id"]
    ss.chat_pendente = {"texto": texto, "anexos": []}


def seletor_produtor(rotulo: str = "Produtor") -> None:
    """Troca de produtor dentro da página (no celular a barra lateral fica escondida)."""
    def trocar():
        ss.produtor_id = ss["_prod_pagina"]
    ss["_prod_pagina"] = ss.produtor_id
    col, _ = st.columns([1, 1.25])
    col.selectbox(rotulo, list(NOMES), format_func=NOMES.get, key="_prod_pagina", on_change=trocar)


def cabecalho(titulo: str, descricao: str) -> None:
    st.markdown(visual.titulo_html(titulo, descricao), unsafe_allow_html=True)


def barra_cotacoes() -> None:
    dolar, selic = dolar_selic()
    curto = {"leite": ("/L", "Cepea"), "soja": ("/sc", "Cepea/Conab"), "milho": ("/sc", "Esalq/B3"), "boi": ("/@", "Cepea")}
    itens = []
    for k, ref in mercado.REFERENCIAS.items():
        un, fonte = curto[k]
        ajustado = k in ss.ajustes_preco
        itens.append({"nome": ref["nome"].replace(" ao produtor", ""), "valor": f"R$ {numero(PRECOS[k], 2)}{un}",
                      "fonte": "ajustado pelo analista" if ajustado else f"{fonte} · {ref['data']}"})
    var = None
    hist = historico_dolar()
    if len(hist) >= 2 and hist[-2][1]:
        var = hist[-1][1] / hist[-2][1] - 1
    itens.append({"nome": "Dólar", "valor": f"R$ {numero(dolar, 2)}" if dolar else "indisponível",
                  "fonte": "Banco Central", "variacao": var if dolar else None})
    itens.append({"nome": "Selic", "valor": f"{numero(selic, 2)}% a.a." if selic else "indisponível",
                  "fonte": "Banco Central"})
    st.markdown(visual.ticker_html(itens), unsafe_allow_html=True)


# ---------------------------------------------------------------- Tutorial do primeiro acesso
@st.dialog("Bem-vindo à AgroCredit AI 👋", width="large")
def tutorial():
    st.markdown("Tecnologia complexa por trás, **simplicidade na frente**. Em 4 passos:")
    passos = [
        ("1️⃣", "Escolha o produtor", "No menu (ou no topo de cada página) fica o produtor em análise. "
                                    "A demonstração já vem com 6 fazendas fictícias."),
        ("2️⃣", "Veja a análise de crédito", "AgroScore, fluxo de caixa, dívidas e o que acontece se o preço cair ou vier seca."),
        ("3️⃣", "Simule", "Teste valor, prazo, juros e carência e veja se a parcela cabe no caixa."),
        ("4️⃣", "Pergunte à IA", "O botão 💬 fica em todas as páginas. Pergunte o que quiser ou envie um PDF."),
    ]
    for ic, tit, txt in passos:
        st.markdown(visual.cartao_html(ic, tit, txt), unsafe_allow_html=True)
        st.write("")
    st.caption("Dica: passe o mouse (ou toque) no **?** ao lado dos números para ver o que eles significam.")
    if st.button("Começar", type="primary", width="stretch"):
        st.rerun()


def abrir_tutorial():
    ss.tutorial_visto = False
    ss.tutorial_pedido = True


# ---------------------------------------------------------------- Visão geral
ATALHOS = {
    "💰 Quero conseguir crédito": ("chat", "O que preciso para conseguir crédito rural e como aumentar minhas chances?"),
    "📊 Analisar minhas finanças": ("analise", None),
    "📈 Consultar preços": ("mercado", None),
    "✂️ Reduzir meus custos": ("chat", "Onde dá para reduzir custos e melhorar a margem desta fazenda?"),
    "🧮 Simular um financiamento": ("simulador", None),
    "📄 Analisar um documento": ("chat", None),
    "🤝 Ser broker agro": ("broker", None),
}


def usar_atalho():
    escolha = ss.get("home_atalho")
    if not escolha:
        return
    ss.home_atalho = None
    destino, pergunta = ATALHOS[escolha]
    if pergunta:
        mandar_pergunta(pergunta)
    ss._ir_pagina = destino


def tela_inicio():
    st.markdown(visual.hero_html(FUNDO, chat.saudacao()), unsafe_allow_html=True)

    st.markdown('<div class="ac-pergunte">Como podemos ajudar hoje?</div>'
                '<p class="ac-sub">Pergunte qualquer coisa: crédito, custos, mercado ou o manejo da fazenda.</p>',
                unsafe_allow_html=True)
    with st.container():
        pergunta = st.chat_input("Pergunte qualquer coisa…", key="home_pergunta")
    st.pills("Atalhos", list(ATALHOS), key="home_atalho", on_change=usar_atalho, label_visibility="collapsed")
    if pergunta:
        mandar_pergunta(pergunta)
        st.switch_page(P["chat"])

    linhas = painel.linhas_carteira(produtores, PRECOS)
    k = painel.resumo_kpis(linhas)
    st.markdown(visual.numeros_html([
        (str(k["n"]), "produtores na carteira"),
        (brl(k["pedido"]), "em crédito solicitado"),
        (numero(k["score_medio"]) if k["score_medio"] is not None else "—", "AgroScore médio", "agroscore"),
        (pct(k["risco_baixo"]), "da carteira em risco baixo", "risco_baixo"),
    ]), unsafe_allow_html=True)

    alertas = painel.alertas(produtores, PRECOS)
    st.markdown(visual.insight_html("✨ Recomendações da IA",
                                    painel.recomendacoes(linhas, alertas, PRECOS, mercado.REFERENCIAS)),
                unsafe_allow_html=True)

    aba1, aba2, aba3 = st.tabs(["📋 Carteira", "📅 Vencimentos", "🗺️ Mapa das fazendas"])
    with aba1:
        df = pd.DataFrame(linhas)
        if len(df):
            g = alt.Chart(df).mark_bar(cornerRadiusEnd=5, height=20).encode(
                y=alt.Y("Produtor:N", sort="-x", title=None, axis=alt.Axis(labelLimit=240, labelFontSize=13)),
                x=alt.X("AgroScore:Q", scale=alt.Scale(domain=[0, 1000]), title="AgroScore (0 a 1000)",
                        axis=alt.Axis(gridOpacity=.25)),
                color=alt.Color("Faixa:N", scale=alt.Scale(domain=list(painel.CORES_FAIXA_MAPA),
                                                           range=list(painel.CORES_FAIXA_MAPA.values())),
                                legend=alt.Legend(orient="top", title="Faixa")),
                tooltip=["Produtor", "Atividade", "AgroScore", "Faixa",
                         alt.Tooltip("Pedido (R$):Q", format=",.0f"), "Sugestão"])
            st.altair_chart(g.properties(height=38 * len(df) + 40), width="stretch")
            st.caption("👆 Toque em uma linha da tabela para abrir a análise do produtor.")
            ev = st.dataframe(
                df.style.format({"Pedido (R$)": lambda v: brl(v), "Cobertura da dívida": lambda v: vezes(v)}),
                hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row", key="tabela_carteira",
                column_config={"id": None, "Cobertura da dívida": st.column_config.Column(
                    help=visual.DICAS["dscr"])})
            linhas_sel = ev.selection.rows if ev and hasattr(ev, "selection") else []
            if linhas_sel:
                ss._ir_produtor_id = df.iloc[linhas_sel[0]]["id"]
                ss._ir_pagina = "analise"
                st.rerun()
    with aba2:
        venc = pd.DataFrame(painel.vencimentos(produtores))
        if len(venc):
            por_mes = venc.groupby(["ordem", "Mês"], as_index=False)["Valor"].sum().sort_values("ordem")
            st.markdown(visual.numeros_html([(brl(v), f"vence em {m}") for m, v in zip(por_mes["Mês"], por_mes["Valor"])]),
                        unsafe_allow_html=True)
            mes = st.segmented_control("Mês", list(por_mes["Mês"]), default=por_mes["Mês"].iloc[0], key="venc_mes")
            ver = venc[venc["Mês"] == mes] if mes else venc
            st.dataframe(ver[["Mês", "Produtor", "Credor", "Tipo", "Valor"]].style.format({"Valor": lambda v: brl(v)}),
                         hide_index=True, width="stretch")
            st.caption("Parcelas das dívidas já existentes de cada produtor. Mensais aparecem todo mês; anuais no mês do vencimento.")
        else:
            st.info("Nenhuma parcela nos próximos 3 meses.")
    with aba3:
        pontos = []
        for p, l in zip(produtores, linhas):
            c = painel.coordenadas(p)
            if c:
                pontos.append({"lat": c[0], "lon": c[1], "cor": painel.CORES_FAIXA_MAPA.get(l["Faixa"], "#888888"),
                               "tam": 9000 + (l["Pedido (R$)"] or 0) / 60, "Produtor": p["nome"]})
        if pontos:
            st.map(pd.DataFrame(pontos), latitude="lat", longitude="lon", color="cor", size="tam", zoom=3.4, height=420)
            st.caption("Cor = faixa do AgroScore (verde A → vermelho E). Tamanho = valor do crédito pedido. "
                       "Produtores cadastrados sem cidade conhecida aparecem na capital do estado.")
        else:
            st.info("Cadastre produtores com município e UF para vê-los no mapa.")

    st.markdown("### O que a plataforma faz")
    cartoes = [
        ("📊", "Análise de crédito", "AgroScore, fluxo de caixa, dívidas, riscos e dossiê em PDF.", "analise"),
        ("🧮", "Simulador de crédito", "Veja a parcela (Price ou SAC) e se ela cabe no caixa da fazenda.", "simulador"),
        ("🚜", "Planejar investimento", "Vale a pena comprar vacas, trator ou pivô? Veja o retorno.", "investimento"),
        ("📈", "Mercado agropecuário", "Leite, soja, milho, boi, dólar e Selic, e o efeito na carteira.", "mercado"),
        ("🤝", "Broker Agro", "Conecte quem vende e quem compra, calcule a comissão e mande a proposta.", "broker"),
        ("🤖", "Assistente IA", "Pergunte o que quiser e envie PDF ou planilhas para análise.", "chat"),
        ("💬", "WhatsApp", "Veja como o produtor consulta e simula pelo celular.", "whatsapp"),
    ]
    cols = st.columns(2)
    for i, (ic, tit, txt, dest) in enumerate(cartoes):
        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(visual.cartao_html(ic, tit, txt), unsafe_allow_html=True)
                st.page_link(P[dest], label="Abrir", icon=":material/arrow_forward:")
    st.markdown(visual.aviso_html(AVISO_DECISAO + " Dados da demonstração são fictícios."), unsafe_allow_html=True)


def grafico_barras_h(df, campo_x, campo_y, titulo_x, dominio=None, cor=VERDE, formato=",.0f"):
    escala = alt.Scale(domain=dominio) if dominio else alt.Undefined
    base = alt.Chart(df).encode(
        y=alt.Y(f"{campo_y}:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=13)),
        x=alt.X(f"{campo_x}:Q", title=titulo_x, scale=escala, axis=alt.Axis(grid=True, gridOpacity=.25)),
        tooltip=[alt.Tooltip(f"{campo_y}:N", title="Item"), alt.Tooltip(f"{campo_x}:Q", title=titulo_x, format=formato)])
    barras = base.mark_bar(color=cor, cornerRadiusEnd=4, height=18)
    rotulos = base.mark_text(align="left", dx=5, fontSize=13, fontWeight=600).encode(
        text=alt.Text(f"{campo_x}:Q", format=formato))
    return (barras + rotulos).properties(height=38 * len(df) + 20)


def tela_analise():
    seletor_produtor()
    p, a = PROD, ANALISE
    ind, ped_info, ped = a["indicadores"], a["pedido"], PROD.get("pedido") or {}
    st.markdown(f"**{p['nome']}** · {p['municipio']}/{p['uf']} · {p['atividade']} · "
                f"{numero(p['area_ha'])} ha" + (f" · {numero(p['rebanho'])} cabeças" if p.get("rebanho") else ""))
    if ped.get("valor"):
        st.caption(f"Pedido: {brl(ped['valor'])} — {ped.get('finalidade', '')} · {ped['prazo_meses']} meses · "
                   f"{pct(ped['taxa_aa'], 1)} a.a. · carência {ped.get('carencia_meses', 0)} meses · {ped.get('sistema')}")

    abas = st.tabs(["🧾 Resumo e parecer", "💵 Fluxo de caixa", "🏦 Dívidas", "🌦️ E se…? (riscos)", "📄 Dossiê PDF"])
    with abas[0]:
        c1, c2 = st.columns([1, 2.2])
        with c1:
            st.markdown(visual.score_html(a["score"], a["faixa"], a["faixa_nome"]), unsafe_allow_html=True)
            rot, txt = agroscore.sugestao(a)
            st.markdown(f"**Sugestão da IA:** {rot}")
            st.caption(txt)
        with c2:
            dfp = pd.DataFrame({"Pilar": list(a["pilares"]), "Pontos": list(a["pilares"].values())})
            st.altair_chart(grafico_barras_h(dfp, "Pontos", "Pilar", "Pontos (0 a 100)", [0, 100]),
                            width="stretch")
        st.markdown(visual.numeros_html([
            (brl(ind["receita"]), "receita anual estimada"),
            (brl(ind["geracao_caixa"]), f"geração de caixa (margem {pct(ind['margem'])})", "geracao"),
            (vezes(ind["dscr"]), f"cobertura da dívida com o pedido (alvo {vezes(financas.DSCR_ALVO)})", "dscr"),
            (brl(ped_info.get("capacidade", {}).get("credito_max", 0)), "capacidade de crédito estimada", "capacidade"),
        ]), unsafe_allow_html=True)
        f1, f2 = st.columns(2)
        with f1:
            st.markdown("**✅ Pontos fortes**")
            for m in a["pontos_fortes"]:
                st.markdown(f"- {m}")
        with f2:
            st.markdown("**⚠️ Pontos de atenção**")
            for m in a["pontos_de_atencao"] or ["Nenhum ponto crítico encontrado."]:
                st.markdown(f"- {m}")
        st.markdown(visual.aviso_html(AVISO_DECISAO + " O AgroScore é experimental e não usa dados pessoais sensíveis."),
                    unsafe_allow_html=True)

    with abas[1]:
        incluir = st.toggle("Incluir a parcela do crédito pedido", value=True)
        fc = financas.fluxo_caixa(p, PRECOS, incluir_pedido=incluir)
        fc["tipo"] = fc["resultado"].apply(lambda v: "Sobra no mês" if v >= 0 else "Falta no mês")
        barras = alt.Chart(fc).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("mes:N", sort=None, title=None),
            y=alt.Y("resultado:Q", title="R$", axis=alt.Axis(format="~s", gridOpacity=.25)),
            color=alt.Color("tipo:N", scale=alt.Scale(domain=["Sobra no mês", "Falta no mês"], range=[VERDE, VERMELHO]),
                            legend=alt.Legend(title=None, orient="top")),
            tooltip=[alt.Tooltip("mes:N", title="Mês"), alt.Tooltip("entradas:Q", title="Entradas", format=",.0f"),
                     alt.Tooltip("custos:Q", title="Custos", format=",.0f"),
                     alt.Tooltip("parcelas_atuais:Q", title="Parcelas atuais", format=",.0f"),
                     alt.Tooltip("parcela_nova:Q", title="Parcela nova", format=",.0f"),
                     alt.Tooltip("saldo:Q", title="Saldo acumulado", format=",.0f")])
        linha = alt.Chart(fc).mark_line(color=AZUL, strokeWidth=2, point=alt.OverlayMarkDef(size=50, color=AZUL)).encode(
            x=alt.X("mes:N", sort=None), y="saldo:Q",
            tooltip=[alt.Tooltip("mes:N", title="Mês"), alt.Tooltip("saldo:Q", title="Saldo acumulado", format=",.0f")])
        st.altair_chart((barras + linha).properties(height=320), width="stretch")
        st.caption("Barras: resultado de cada mês. Linha azul: saldo acumulado do caixa, partindo de "
                   f"{brl(p.get('caixa_inicial', 0))}.")
        neg = fc[fc["saldo"] < 0]
        if len(neg):
            st.error(f"O caixa fica negativo em {', '.join(neg['mes'])}: vale ajustar a carência ou o calendário das parcelas.")
        else:
            st.success("O caixa fica positivo em todos os meses dos próximos 12.")
        tab = fc[["mes", "entradas", "custos", "parcelas_atuais", "parcela_nova", "resultado", "saldo"]].copy()
        tab.columns = ["Mês", "Entradas", "Custos", "Parcelas atuais", "Parcela nova", "Resultado", "Saldo"]
        st.dataframe(tab.style.format({c: lambda v: brl(v) for c in tab.columns[1:]}), hide_index=True,
                     width="stretch")

    with abas[2]:
        st.markdown(visual.numeros_html([
            (brl(ind["divida_total"]), "dívida total atual"),
            (brl(ind["patrimonio"]), "patrimônio declarado"),
            (pct(ind["ltv"]), "dívida sobre patrimônio (LTV)", "ltv"),
            (numero(ind["anos_para_quitar"], 1) + " anos" if ind["anos_para_quitar"] != float("inf") else "—",
             "para quitar com o caixa atual"),
        ]), unsafe_allow_html=True)
        dv = pd.DataFrame([{"Credor": d["credor"], "Tipo": d["tipo"], "Saldo": d["saldo"],
                            "Juros a.a.": d["taxa_aa"], "Parcela por ano": d["parcela_anual"],
                            "Pagamento": "Mensal" if d.get("periodicidade") != "anual"
                            else f"Anual (mês {d.get('mes_vencimento')})"} for d in p.get("dividas", [])])
        if len(dv):
            st.dataframe(dv.style.format({"Saldo": lambda v: brl(v), "Parcela por ano": lambda v: brl(v),
                                          "Juros a.a.": lambda v: pct(v, 1)}), hide_index=True, width="stretch")
        pg = p.get("pagamentos", {})
        st.markdown(f"**Histórico de pagamentos (12 meses):** {pg.get('atrasos_12m', 0)} atraso(s), "
                    f"maior atraso de {pg.get('maior_atraso_dias', 0)} dias"
                    + (" · ⚠️ restrição ativa" if pg.get("restricao") else " · sem restrição"))
        pat = pd.DataFrame({"Bem": ["Terra", "Máquinas", "Rebanho", "Outros"],
                            "Valor": [p["patrimonio"].get(k, 0) for k in ("terra", "maquinas", "rebanho", "outros")]})
        st.altair_chart(grafico_barras_h(pat, "Valor", "Bem", "Patrimônio (R$)", cor=AZUL), width="stretch")

    with abas[3]:
        cen = riscos.cenarios(p, PRECOS)
        cen["Situação"] = cen["paga_dividas"].map({True: "Paga as parcelas", False: "Não paga tudo"})
        graf = alt.Chart(cen).mark_bar(cornerRadiusEnd=4, height=20).encode(
            y=alt.Y("cenario:N", sort=None, title=None, axis=alt.Axis(labelLimit=320)),
            x=alt.X("dscr:Q", title="Cobertura da dívida (DSCR)", axis=alt.Axis(gridOpacity=.25)),
            color=alt.Color("Situação:N", scale=alt.Scale(domain=["Paga as parcelas", "Não paga tudo"],
                                                          range=[VERDE, VERMELHO]), legend=alt.Legend(orient="top", title=None)),
            tooltip=[alt.Tooltip("cenario:N", title="Cenário"), alt.Tooltip("dscr:Q", title="DSCR", format=".2f"),
                     alt.Tooltip("geracao_caixa:Q", title="Geração de caixa", format=",.0f"),
                     alt.Tooltip("sobra_mensal:Q", title="Sobra por mês", format=",.0f")])
        regra = alt.Chart(pd.DataFrame({"x": [financas.DSCR_ALVO]})).mark_rule(color=DOURADO, strokeDash=[5, 4],
                                                                               strokeWidth=2).encode(x="x:Q")
        st.altair_chart((graf + regra).properties(height=260), width="stretch")
        st.caption(f"Linha dourada: cobertura alvo de {vezes(financas.DSCR_ALVO)}. Abaixo de 1,00x o caixa não paga todas as parcelas.")
        eq = riscos.preco_de_equilibrio(p, PRECOS)
        st.info(f"🎯 Com o crédito pedido, o caixa aguenta uma queda de até **{pct(max(-eq, 0))}** nos preços antes de faltar "
                "dinheiro para as parcelas." if eq < 0 else "🎯 Mesmo com os preços atuais, o caixa já não cobre as parcelas.")

        st.markdown("#### 🧪 Simulador da fazenda: e se…?")
        st.caption("Mexa nos controles e veja, na hora, o que acontece com o caixa da fazenda.")
        g1, g2, g3 = st.columns(3)
        vp = g1.slider("Preço dos produtos", -40, 30, 0, 5, format="%d%%")
        vv = g2.slider("Produção (clima, sanidade)", -50, 30, 0, 5, format="%d%%")
        vc = g3.slider("Custos de produção", -20, 40, 0, 5, format="%d%%")
        g = riscos.gemeo_digital(p, PRECOS, vp / 100, vv / 100, vc / 100)
        st.markdown(visual.numeros_html([
            (brl(g["receita"]), "receita anual"),
            (brl(g["geracao_caixa"]), "geração de caixa"),
            (vezes(g["dscr"]), "cobertura da dívida", "dscr"),
            (brl(g["resultado_mensal"]), "sobra (ou falta) por mês"),
        ]), unsafe_allow_html=True)

    with abas[4]:
        st.markdown("Monte o dossiê para o comitê. A IA sugere; **quem decide é você**.")
        parecer = st.text_area("Parecer do analista", placeholder="Ex.: Produtor com bom histórico; sugerimos carência de 6 meses...")
        c1, c2 = st.columns(2)
        decisao = c1.selectbox("Decisão do comitê", ["(pendente)", "Aprovado", "Aprovado com ajustes", "Recusado",
                                                     "Reavaliar com mais documentos"])
        analista = c2.text_input("Analista responsável")
        pdf = dossie.gerar_dossie(p, PRECOS, a, parecer, "" if decisao == "(pendente)" else decisao, analista)
        st.download_button("⬇️ Baixar dossiê em PDF", pdf, file_name=f"dossie_{p['id']}.pdf",
                           mime="application/pdf", type="primary")


def tela_simulador():
    seletor_produtor("Simular para")
    ped = PROD.get("pedido") or {}
    c1, c2, c3 = st.columns(3)
    valor = c1.number_input("Valor do financiamento (R$)", 1_000.0, 100_000_000.0,
                            float(ped.get("valor") or 500_000), 10_000.0, format="%.0f")
    taxa = c2.number_input("Juros ao ano (%)", 0.0, 60.0, float(ped.get("taxa_aa", 0.10)) * 100, 0.5) / 100
    prazo = c3.select_slider("Prazo (meses)", [12, 24, 36, 48, 60, 72, 84, 96, 120, 144, 180],
                             value=ped.get("prazo_meses", 60) if ped.get("prazo_meses") in
                             [12, 24, 36, 48, 60, 72, 84, 96, 120, 144, 180] else 60)
    c4, c5 = st.columns(2)
    carencia = c4.slider("Carência (meses, pagando só juros)", 0, min(36, prazo - 6), min(ped.get("carencia_meses", 0), prazo - 6),
                         help=visual.DICAS["carencia"])
    sistema = c5.radio("Sistema", ["Price", "SAC"], horizontal=True,
                       index=1 if ped.get("sistema") == "SAC" else 0,
                       help="Price: parcelas iguais. SAC: parcelas começam maiores e vão diminuindo.")
    tab = simulador.simular(valor, taxa, prazo, carencia, sistema)
    r = simulador.resumo(tab, carencia)
    st.markdown(visual.numeros_html([
        (brl(r["primeira_parcela"], 2), "primeira parcela" + (" (depois da carência)" if carencia else "")),
        (brl(r["total_pago"]), "total pago"),
        (brl(r["total_juros"]), "total de juros"),
        (brl(r["parcela_carencia"], 2) if carencia else "—", "parcela na carência (só juros)", "carencia"),
    ]), unsafe_allow_html=True)

    anual = simulador.parcela_anual_tipica(tab, carencia)
    ind = financas.indicadores(PROD, PRECOS, parcela_extra_anual=anual)
    if ind["dscr"] >= financas.DSCR_ALVO:
        st.success(f"✅ Para **{PROD['nome']}**, a parcela cabe no caixa: cobertura de {vezes(ind['dscr'])}.")
    elif ind["dscr"] >= 1:
        st.warning(f"⚠️ Para **{PROD['nome']}**, a parcela aperta o caixa: cobertura de {vezes(ind['dscr'])} "
                   f"(alvo {vezes(financas.DSCR_ALVO)}). Tente prazo maior ou carência.")
    else:
        st.error(f"❌ Para **{PROD['nome']}**, o caixa não cobre as parcelas: cobertura de {vezes(ind['dscr'])}.")

    t2 = tab.melt(id_vars="mes", value_vars=["juros", "amortizacao"], var_name="parte", value_name="valor")
    t2["parte"] = t2["parte"].map({"juros": "Juros", "amortizacao": "Amortização"})
    graf = alt.Chart(t2).mark_area(opacity=.85).encode(
        x=alt.X("mes:Q", title="Mês do contrato"), y=alt.Y("valor:Q", stack=True, title="Parcela (R$)", axis=alt.Axis(format="~s")),
        color=alt.Color("parte:N", scale=alt.Scale(domain=["Amortização", "Juros"], range=[VERDE, DOURADO]),
                        legend=alt.Legend(orient="top", title=None)),
        tooltip=[alt.Tooltip("mes:Q", title="Mês"), alt.Tooltip("parte:N", title="Parte"),
                 alt.Tooltip("valor:Q", title="R$", format=",.2f")])
    st.altair_chart(graf.properties(height=260), width="stretch")
    st.caption("Estimativa sem tarifas, IOF, seguros ou TAC. Taxa anual convertida em taxa mensal equivalente.")
    with st.expander("Ver a tabela mês a mês"):
        t = tab.copy()
        t.columns = ["Mês", "Parcela", "Juros", "Amortização", "Saldo devedor"]
        st.dataframe(t.style.format({c: lambda v: brl(v, 2) for c in t.columns[1:]}), hide_index=True,
                     width="stretch")


def tela_expansao():
    seletor_produtor("Planejar para")
    st.caption("Escolha um projeto-modelo e ajuste os números.")
    modelo = st.selectbox("Projeto", list(expansao.PROJETOS_MODELO) + ["Outro (preencher)"])
    base = expansao.PROJETOS_MODELO.get(modelo, {"investimento": 300_000, "receita_adicional": 150_000,
                                                 "custo_adicional": 80_000, "vida_anos": 10})
    c1, c2, c3, c4 = st.columns(4)
    inv = c1.number_input("Investimento (R$)", 0.0, 1e9, float(base["investimento"]), 10_000.0, format="%.0f", key=f"inv{modelo}")
    rec = c2.number_input("Receita a mais por ano", -1e9, 1e9, float(base["receita_adicional"]), 10_000.0, format="%.0f", key=f"rec{modelo}")
    cus = c3.number_input("Custo a mais por ano", -1e9, 1e9, float(base["custo_adicional"]), 10_000.0, format="%.0f",
                          key=f"cus{modelo}", help="Negativo quando o projeto economiza (ex.: deixar de alugar trator).")
    vida = c4.number_input("Vida útil (anos)", 1, 40, int(base["vida_anos"]), key=f"vida{modelo}")
    d1, d2, d3, d4 = st.columns(4)
    tma = d1.number_input("Taxa mínima de retorno (% a.a.)", 0.0, 40.0, 12.0, 0.5) / 100
    pct_fin = d2.slider("Parte financiada", 0, 100, 80, 5, format="%d%%") / 100
    taxa = d3.number_input("Juros do crédito (% a.a.)", 0.0, 40.0, 10.0, 0.5) / 100
    prazo = d4.selectbox("Prazo (meses)", [36, 48, 60, 72, 84, 96, 120], index=2)

    av = expansao.avaliar(inv, rec, cus, int(vida), tma)
    imp = expansao.impacto_no_credito(PROD, PRECOS, inv, av["ganho_anual"], pct_fin, taxa, prazo)
    st.markdown(visual.numeros_html([
        (brl(av["vpl"]), "valor criado hoje (VPL)", "vpl"),
        (pct(av["tir"], 1) if av["tir"] is not None else "—", "retorno ao ano (TIR)", "tir"),
        (numero(av["payback"], 1) + " anos" if av["payback"] is not None else "não se paga", "para o dinheiro voltar", "payback"),
        (f"{vezes(imp['dscr_antes'])} → {vezes(imp['dscr_depois'])}", "cobertura da dívida antes → depois", "dscr"),
    ]), unsafe_allow_html=True)
    if av["vpl"] > 0 and imp["dscr_depois"] >= financas.DSCR_ALVO:
        st.success("✅ O projeto cria valor e o caixa suporta o financiamento.")
    elif av["vpl"] > 0:
        st.warning("⚠️ O projeto cria valor, mas o financiamento aperta o caixa: avalie mais entrada própria, prazo ou carência.")
    else:
        st.error("❌ Com esses números o projeto não paga a taxa mínima de retorno.")
    fl = pd.DataFrame({"Ano": list(range(len(av["fluxos"]))), "Fluxo": av["fluxos"]})
    fl["Acumulado"] = fl["Fluxo"].cumsum()
    graf = alt.Chart(fl).mark_line(color=VERDE, strokeWidth=2.5, point=alt.OverlayMarkDef(size=55, color=VERDE)).encode(
        x=alt.X("Ano:O"), y=alt.Y("Acumulado:Q", title="Fluxo acumulado (R$)", axis=alt.Axis(format="~s", gridOpacity=.25)),
        tooltip=[alt.Tooltip("Ano:O"), alt.Tooltip("Acumulado:Q", format=",.0f")])
    zero = alt.Chart(pd.DataFrame({"y": [0]})).mark_rule(color="#9aa7a0").encode(y="y:Q")
    st.altair_chart((zero + graf).properties(height=240), width="stretch")
    st.caption(f"Entrada própria: {brl(imp['entrada_propria'])} · financiado: {brl(imp['valor_financiado'])} · "
               f"parcelas no ano mais pesado: {brl(imp['parcela_anual'])}.")


def tela_mercado():
    dolar, selic = dolar_selic()
    ref = mercado.REFERENCIAS
    st.markdown(visual.numeros_html(
        [(f"R$ {numero(PRECOS[k], 2)}", f"{v['nome']} ({v['unidade'].replace('R$/', 'por ')})") for k, v in ref.items()]
        + [(f"R$ {numero(dolar, 2)}" if dolar else "—", "dólar hoje (Banco Central)"),
           (f"{numero(selic, 2)}%" if selic else "—", "Selic meta ao ano (Banco Central)", "selic")]), unsafe_allow_html=True)
    st.caption("Leite, soja, milho e boi: " + " · ".join(f"{v['nome']}: {v['fonte']}, {v['data']}" for v in ref.values())
               + ". Dólar e Selic: API pública do Banco Central, atualizados ao abrir.")

    with st.expander("✏️ Corrigir preços de referência (vale para toda a análise)"):
        cols = st.columns(4)
        novos = {}
        for c, (k, v) in zip(cols, ref.items()):
            novos[k] = c.number_input(v["nome"], 0.0, 100_000.0, float(PRECOS[k]), 0.01 if k == "leite" else 1.0, key=f"preco-{k}")
        a1, a2 = st.columns(2)
        if a1.button("Aplicar preços", type="primary"):
            ss.ajustes_preco = {k: v for k, v in novos.items() if abs(v - ref[k]["preco"]) > 1e-9}
            st.rerun()
        if a2.button("Voltar às referências"):
            ss.ajustes_preco = {}
            st.rerun()

    st.markdown("### 📉 Se o preço do principal produto cair, quem sofre na carteira?")
    queda = st.slider("Queda de preço", 0, 40, 15, 5, format="%d%%") / 100
    linhas = []
    for p in carteira.todos():
        pedido = financas.analisar_pedido(p, PRECOS)
        extra = pedido.get("parcela_anual", 0)
        antes = financas.indicadores(p, PRECOS, parcela_extra_anual=extra)["dscr"]
        depois = financas.indicadores(p, PRECOS, choque_preco=-queda, parcela_extra_anual=extra)["dscr"]
        linhas.append({"Produtor": p["nome"], "Cobertura hoje": antes, "Cobertura com a queda": depois,
                       "Situação": "OK" if depois >= financas.DSCR_ALVO else ("Apertado" if depois >= 1 else "Não paga")})
    df = pd.DataFrame(linhas)
    st.dataframe(df.style.format({"Cobertura hoje": vezes, "Cobertura com a queda": vezes}), hide_index=True, width="stretch",
                 column_config={"Cobertura hoje": st.column_config.Column(help=visual.DICAS["dscr"])})

    hist = historico_dolar()
    if hist:
        dh = pd.DataFrame(hist, columns=["Data", "Dólar"])
        dh["Data"] = pd.to_datetime(dh["Data"], format="%d/%m/%Y")
        st.markdown("### 💵 Dólar nos últimos 4 meses")
        g = alt.Chart(dh).mark_line(color=AZUL, strokeWidth=2).encode(
            x=alt.X("Data:T", title=None), y=alt.Y("Dólar:Q", scale=alt.Scale(zero=False), title="R$"),
            tooltip=[alt.Tooltip("Data:T", format="%d/%m/%Y"), alt.Tooltip("Dólar:Q", format=".4f")])
        st.altair_chart(g.properties(height=220), width="stretch")


def tela_assistente():
    """Chat no estilo Claude: conversas na barra lateral, boas-vindas, anexos e streaming."""
    chave = assistente.chave_api(st.secrets if hasattr(st, "secrets") else None)
    if "conversas" not in ss:
        primeira = chat.nova_conversa()
        ss.conversas, ss.conversa_id = {primeira["id"]: primeira}, primeira["id"]
    conv = ss.conversas.get(ss.get("conversa_id")) or next(iter(ss.conversas.values()))
    ss.conversa_id = conv["id"]

    def nova():
        c = chat.nova_conversa()
        ss.conversas[c["id"]] = c
        ss.conversa_id = c["id"]

    def abrir(cid):
        ss.conversa_id = cid

    def apagar(cid):
        ss.conversas.pop(cid, None)
        if not ss.conversas:
            nova()
        ss.conversa_id = sorted(ss.conversas.values(), key=lambda c: -c["criada"])[0]["id"]

    with st.sidebar:
        st.divider()
        st.button("＋ Nova conversa", on_click=nova, width="stretch", type="primary")
        st.caption("CONVERSAS")
        for c in sorted(ss.conversas.values(), key=lambda c: -c["criada"]):
            atual = c["id"] == conv["id"]
            st.button(("▸ " if atual else "") + c["titulo"], key=f"conv-{c['id']}", on_click=abrir,
                      args=(c["id"],), width="stretch", type="tertiary")
        if conv["msgs"]:
            st.button("🗑️ Apagar esta conversa", on_click=apagar, args=(conv["id"],), type="tertiary")
        usar_dados = st.toggle("Usar os números do produtor selecionado", value=True, key="chat_usar_dados",
                               help=f"Agora: {PROD['nome']}. Desligue para perguntas gerais.")
        st.caption("🟢 IA completa ligada: pergunte o que quiser." if chave else
                   "⚪ Modo básico: respondo sobre crédito e temas do campo. A IA completa ainda não foi ligada no site.")

    st.markdown(visual.chat_css(), unsafe_allow_html=True)
    pendente = ss.pop("chat_pendente", None)

    if not conv["msgs"] and not pendente:
        st.markdown(visual.boas_vindas_html(chat.saudacao()), unsafe_allow_html=True)
        with st.container(key="ac_sugestoes"):
            cols = st.columns(2)
            for k, (ic, tit, perg) in enumerate(chat.SUGESTOES):
                with cols[k % 2]:
                    if st.button(f"{ic} **{tit}**  \n{perg}", key=f"sug-{k}", width="stretch"):
                        ss.chat_pendente = {"texto": perg, "anexos": []}
                        st.rerun()

    for k, m in enumerate(conv["msgs"]):
        with st.chat_message(m["role"], avatar="🌾" if m["role"] == "assistant" else None):
            for a in m.get("anexos", []):
                st.caption(f"📎 {a['nome']}")
            st.markdown(m["content"])
            if m["role"] == "assistant":
                ultima = k == len(conv["msgs"]) - 1
                c1, c2, _ = st.columns([1.1, 1.4, 5])
                with c1:
                    st.feedback("thumbs", key=f"fb-{conv['id']}-{k}")
                if ultima and c2.button("🔄 Refazer", key=f"refazer-{conv['id']}-{k}", type="tertiary"):
                    conv["msgs"].pop()
                    ss.chat_pendente = {"refazer": True}
                    st.rerun()

    entrada = st.chat_input("Pergunte qualquer coisa…", key="chat-input",
                            accept_file="multiple", file_type=chat.TIPOS_ANEXO)
    if entrada:
        anexos, erros = [], []
        for f in (entrada.files or []):
            try:
                anexos.append({"nome": f.name, "texto": chat.extrair_anexo(f.name, f.getvalue())})
            except Exception as e:
                erros.append(f"{f.name}: {e}")
        for e in erros:
            st.warning(f"Não consegui ler {e}")
        texto = (entrada.text or "").strip() or (
            "Resuma o anexo e aponte o que importa para crédito." if anexos else "")
        if texto:
            pendente = {"texto": texto, "anexos": anexos}

    if not pendente:
        if conv["msgs"]:
            st.download_button("⬇️ Baixar conversa", chat.exportar_markdown(conv),
                               file_name="conversa-agrocredit.md", mime="text/markdown", type="tertiary")
        return

    if not pendente.get("refazer"):
        msg = {"role": "user", "content": pendente["texto"], "anexos": pendente.get("anexos", [])}
        conv["msgs"].append(msg)
        if conv["titulo"] == "Nova conversa":
            conv["titulo"] = chat.titulo_de(msg["content"])
        with st.chat_message("user"):
            for a in msg["anexos"]:
                st.caption(f"📎 {a['nome']}")
            st.markdown(msg["content"])
    ultima_user = next(m for m in reversed(conv["msgs"]) if m["role"] == "user")

    with st.chat_message("assistant", avatar="🌾"):
        perguntas = sum(1 for c in ss.conversas.values() for m in c["msgs"] if m["role"] == "user")
        prod = PROD if usar_dados else None
        analise = ANALISE if usar_dados else None
        resposta = None
        if chave and perguntas <= assistente.LIMITE_PERGUNTAS:
            try:
                ctx = assistente.montar_contexto(prod, PRECOS, analise) if prod else "Sem produtor selecionado."
                resposta = st.write_stream(assistente.responder_ia(chat.historico_para_ia(conv["msgs"]), ctx, chave))
            except Exception:
                resposta = None
        if not resposta:
            texto = chat.resposta_offline(ultima_user["content"], prod, PRECOS, analise, ultima_user.get("anexos"))
            resposta = st.write_stream(chat.digitar(texto))
    conv["msgs"].append({"role": "assistant", "content": resposta})
    st.rerun()


def tela_whatsapp():
    seletor_produtor("Você está no celular de")
    if "wa" not in ss or ss.get("wa_produtor") != PROD["id"]:
        ss.wa = {"sessao": whatsapp.nova_sessao(PROD["id"]),
                 "msgs": [("bot", f"Olá, {PROD['nome']}! " + whatsapp.MENU)]}
        ss.wa_produtor = PROD["id"]
    caixa = st.container(height=520, border=True)
    with caixa:
        for quem, texto in ss.wa["msgs"]:
            with st.chat_message("user" if quem == "eu" else "assistant", avatar="🧑‍🌾" if quem == "eu" else "🌾"):
                st.markdown(texto.replace("\n", "  \n"))
    rapidas = ["score", "quanto posso financiar?", "simular 300 mil 5 anos 10%", "gastei 15 mil com ração", "mercado"]
    cols = st.columns(len(rapidas))
    clicada = None
    for c, r in zip(cols, rapidas):
        if c.button(r, key=f"wa-{r}", width="stretch"):
            clicada = r
    msg = st.chat_input("Mensagem do produtor no WhatsApp...", key="wa-input") or clicada
    if msg:
        ss.wa["msgs"].append(("eu", msg))
        ss.wa["msgs"].append(("bot", whatsapp.responder(msg, ss.wa["sessao"], PROD, PRECOS)))
        st.rerun()
    if ss.wa["sessao"]["lancamentos"]:
        st.caption("Despesas registradas pelo WhatsApp: " + ", ".join(
            f"{brl(x['valor'])} ({x['categoria']})" for x in ss.wa["sessao"]["lancamentos"]))


def tela_carteira():
    st.markdown("Cadastre um produtor para analisar. Só com **autorização do produtor** (LGPD).")
    with st.form("cadastro", clear_on_submit=False):
        c1, c2, c3 = st.columns([2, 1, .6])
        nome = c1.text_input("Nome da fazenda / produtor *")
        municipio = c2.text_input("Município")
        uf = c3.text_input("UF", max_chars=2)
        c4, c5, c6 = st.columns(3)
        atividade = c4.selectbox("Atividade", ATIVIDADES)
        area = c5.number_input("Área (ha)", 0.0, 1e6, 100.0)
        rebanho = c6.number_input("Rebanho (cabeças)", 0, 1_000_000, 0)
        st.markdown("**Produção anual** (preencha só o que a fazenda produz)")
        p1, p2, p3, p4 = st.columns(4)
        vols = {"leite": p1.number_input("Leite (litros/ano)", 0.0, 1e9, 0.0, 10_000.0),
                "soja": p2.number_input("Soja (sacas/ano)", 0.0, 1e8, 0.0, 100.0),
                "milho": p3.number_input("Milho (sacas/ano)", 0.0, 1e8, 0.0, 100.0),
                "boi": p4.number_input("Boi (arrobas/ano)", 0.0, 1e8, 0.0, 100.0)}
        cresc = st.slider("Produção em relação a 2 anos atrás", -40, 60, 0, 5, format="%d%%")
        st.markdown("**Custos e dívidas por ano**")
        k1, k2, k3, k4 = st.columns(4)
        insumos = k1.number_input("Insumos (R$/ano)", 0.0, 1e9, 0.0, 10_000.0)
        fixo = k2.number_input("Custos fixos (R$/ano)", 0.0, 1e9, 0.0, 10_000.0)
        retirada = k3.number_input("Retirada da família (R$/ano)", 0.0, 1e8, 0.0, 5_000.0)
        caixa = k4.number_input("Caixa hoje (R$)", -1e8, 1e9, 0.0, 5_000.0)
        d1, d2, d3 = st.columns(3)
        saldo = d1.number_input("Dívidas: saldo total (R$)", 0.0, 1e9, 0.0, 10_000.0)
        parcela = d2.number_input("Dívidas: parcelas por ano (R$)", 0.0, 1e9, 0.0, 5_000.0)
        patrimonio = d3.number_input("Patrimônio total (R$)", 0.0, 1e10, 0.0, 50_000.0)
        h1, h2, h3, h4, h5 = st.columns(5)
        atrasos = h1.number_input("Atrasos em 12 meses", 0, 24, 0)
        dias = h2.number_input("Maior atraso (dias)", 0, 365, 0)
        restricao = h3.checkbox("Restrição ativa")
        seguro = h4.checkbox("Seguro rural")
        irrig = h5.checkbox("Irrigação")
        clima = st.select_slider("Risco climático da região", ["baixo", "medio", "alto"], value="medio")
        st.markdown("**Pedido de crédito**")
        q1, q2, q3, q4 = st.columns(4)
        valor = q1.number_input("Valor (R$)", 0.0, 1e9, 200_000.0, 10_000.0)
        prazo = q2.number_input("Prazo (meses)", 6, 240, 60)
        taxa = q3.number_input("Juros (% a.a.)", 0.0, 60.0, 10.0, 0.5)
        carencia = q4.number_input("Carência (meses)", 0, 36, 0)
        finalidade = st.text_input("Finalidade do crédito")
        consent = st.checkbox("O produtor autorizou o uso destes dados para análise de crédito (LGPD) *")
        enviar = st.form_submit_button("Salvar e analisar", type="primary")
    if enviar:
        producao = [{"produto": k, "volume_anual": v, "historico": [v / (1 + cresc / 100), None, v]}
                    for k, v in vols.items() if v > 0]
        for item in producao:
            item["historico"] = [item["historico"][0], (item["historico"][0] + item["volume_anual"]) / 2, item["volume_anual"]]
        novo = novo_produtor(
            nome=nome, municipio=municipio, uf=uf.upper(), atividade=atividade, area_ha=area, rebanho=rebanho,
            producao=producao, custos={"insumos_anual": insumos, "fixo_anual": fixo, "retirada_anual": retirada},
            dividas=[{"credor": "Dívidas atuais (informadas)", "tipo": "Diversas", "saldo": saldo, "taxa_aa": 0.0,
                      "parcela_anual": parcela, "periodicidade": "mensal", "mes_vencimento": None}] if saldo or parcela else [],
            patrimonio={"terra": patrimonio, "maquinas": 0, "rebanho": 0, "outros": 0},
            pagamentos={"atrasos_12m": atrasos, "maior_atraso_dias": dias, "restricao": restricao},
            protecao={"seguro_rural": seguro, "irrigacao": irrig, "risco_climatico": clima}, caixa_inicial=caixa,
            pedido={"valor": valor, "finalidade": finalidade, "prazo_meses": int(prazo), "taxa_aa": taxa / 100,
                    "carencia_meses": int(min(carencia, prazo - 1)), "sistema": "Price"},
            documento="(não informado)", consentimento_lgpd=consent)
        try:
            if not producao:
                raise ValueError("Informe pelo menos um produto com volume anual.")
            salvo = carteira.adicionar(novo)
            ss._ir_produtor_id = salvo["id"]
            ss._ir_pagina = "analise"
            st.rerun()
        except ValueError as e:
            st.error(str(e))

    st.markdown("### Produtores cadastrados")
    if not carteira.cadastrados:
        st.caption("Nenhum ainda. Os da demonstração aparecem na Visão geral.")
    for p in carteira.cadastrados:
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"**{p['nome']}** · {p.get('municipio', '')}/{p.get('uf', '')} · {p['atividade']}")
        if c2.button("Remover", key=f"rm-{p['id']}"):
            carteira.remover(p["id"])
            st.rerun()


def tela_broker():
    """Broker Agro: conectar quem vende e quem compra, com o risco de cada lado."""
    if "broker_compradores" not in ss:
        ss.broker_compradores = [dict(c) for c in broker.COMPRADORES_DEMO]
    st.markdown(visual.passos_html([
        ("🔎", "Ache o negócio", "A IA cruza o que a carteira produz com quem quer comprar."),
        ("🧮", "Calcule a comissão", "Veja quanto você ganha e quanto sobra para o produtor."),
        ("✅", "Feche com segurança", "Checklist e risco de cada lado antes de mandar a proposta."),
    ]), unsafe_allow_html=True)

    abas = ["🔎 Oportunidades", "🧮 Calculadora e proposta", "✅ Negócio seguro", "🏢 Compradores"]
    if ss.get("broker_aba") not in abas:
        ss.broker_aba = abas[0]
    aba = st.segmented_control("Seção", abas, key="broker_aba", label_visibility="collapsed")
    aba = aba or abas[0]

    def montar(op):
        o, c = op["oferta"], op["comprador"]
        ss.bk_produto = o["produto"]
        ss.bk_volume = float(round(op["volume"]))
        ss.bk_preco = float(round(op["preco"], 2))
        ss.bk_uf = o["uf"]
        ss.bk_janela = o["janela"]
        ss.bk_prazo = int(c["prazo_pagamento_dias"])
        ss.bk_para = c["nome"]
        ss.bk_vendedor = {"nome": o["vendedor"], "agroscore": o["agroscore"], "faixa": o["faixa"],
                          "restricao": o["restricao"]}
        ss.bk_comprador = c["nome"]
        ss.pop("bk_texto", None)
        ss.broker_aba = abas[1]

    if aba == abas[0]:
        ofertas = broker.ofertas_da_carteira(produtores, PRECOS)
        ops = broker.oportunidades(ofertas, ss.broker_compradores, minimo=40)
        c1, c2 = st.columns([1.4, 1])
        filtro = c1.pills("Produtos", sorted({o["oferta"]["produto"] for o in ops}),
                          format_func=lambda k: broker.PRODUTOS_BROKER[k]["nome"], selection_mode="multi",
                          key="bk_filtro", label_visibility="collapsed")
        comissao = c2.slider("Sua comissão (%)", 0.1, 3.0, 1.0, 0.1, key="bk_com_lista",
                             help="Use o percentual que você combinar. Serve só para estimar.") / 100
        sem_restricao = st.toggle("Esconder vendedores com restrição", value=True, key="bk_sem_restr")
        if filtro:
            ops = [o for o in ops if o["oferta"]["produto"] in filtro]
        if sem_restricao:
            ops = [o for o in ops if not o["oferta"]["restricao"]]
        melhores, vistos = [], set()
        for op in ops:                                  # cada oferta conta uma vez (com o melhor comprador)
            chave = (op["oferta"]["produtor_id"], op["oferta"]["produto"])
            if chave not in vistos:
                vistos.add(chave)
                melhores.append(op)
        na_mesa = sum(o["valor"] for o in melhores)
        st.markdown(visual.numeros_html([
            (str(len(ops)), "encaixes encontrados"),
            (brl(na_mesa), "em negócios na mesa", "Soma de cada oferta com o seu melhor comprador (sem contar duas vezes)."),
            (brl(na_mesa * comissao), f"comissão possível a {pct(comissao, 1)}"),
            (f"{ops[0]['nota']}/100" if ops else "—", "melhor encaixe", "Nota de 0 a 100: volume, região, preço e "
             "AgroScore do vendedor."),
        ]), unsafe_allow_html=True)
        if not ops:
            st.info("Nenhum negócio com esses filtros. Cadastre compradores na aba 🏢 ou produtores na página Produtores.")
        for k, op in enumerate(ops[:12]):
            o, c = op["oferta"], op["comprador"]
            info = broker.PRODUTOS_BROKER[o["produto"]]
            with st.container(border=True):
                a, b = st.columns([3, 1.1])
                a.markdown(f"**{info['nome']}** · {o['vendedor']} ({o['uf']}) → **{c['nome']}** ({c['uf']})")
                a.caption(f"{numero(op['volume'])} {info['unidade']} a R$ {numero(op['preco'], 2)} · lote de "
                          f"{brl(op['valor'])} · sua comissão ≈ {brl(op['valor'] * comissao)} · disponível {o['janela']}")
                a.caption("Por quê: " + "; ".join(op["motivos"]) + ".")
                b.markdown(visual.nota_html(op["nota"]), unsafe_allow_html=True)
                b.button("Montar proposta", key=f"bk_op_{k}", on_click=montar, args=(op,), width="stretch",
                         type="primary" if k == 0 else "secondary")
        st.markdown(visual.aviso_html("Compradores e preços ofertados da demonstração são fictícios, calculados a "
                                      "partir do preço de referência. Volumes dos produtores = produção anual informada."),
                    unsafe_allow_html=True)

    elif aba == abas[1]:
        nomes = list(broker.PRODUTOS_BROKER)
        if ss.get("bk_produto") not in nomes:
            ss.bk_produto = "soja"
        def trocar_produto():
            ss.bk_preco = float(PRECOS.get(ss.bk_produto, 0.0))
            for k in ("bk_para", "bk_uf", "bk_janela", "bk_prazo", "bk_vendedor", "bk_comprador"):
                ss.pop(k, None)

        if "bk_volume" not in ss:
            ss.bk_volume = 10_000.0
        if "bk_preco" not in ss:
            ss.bk_preco = float(PRECOS.get(ss.bk_produto, 0.0))
        c1, c2, c3 = st.columns(3)
        produto = c1.selectbox("Produto", nomes, key="bk_produto", on_change=trocar_produto,
                               format_func=lambda k: broker.PRODUTOS_BROKER[k]["nome"])
        info = broker.PRODUTOS_BROKER[produto]
        ref = PRECOS.get(produto)
        volume = c2.number_input(f"Volume ({info['unidade_longa']})", 0.0, 1e9, step=1000.0, format="%.0f", key="bk_volume")
        preco = c3.number_input(f"Preço por {info['unidade']} (R$)", 0.0, 1e7, step=0.5, format="%.2f", key="bk_preco",
                                help=("Referência: R$ " + numero(ref, 2)) if ref else "Sem referência no sistema: use o preço combinado.")
        d1, d2, d3, d4 = st.columns(4)
        com_pct = d1.number_input("Comissão (%)", 0.0, 20.0, 1.0, 0.1, key="bk_com_pct") / 100
        com_fixa = d2.number_input(f"ou R$ por {info['unidade']}", 0.0, 1e5, 0.0, 0.1, key="bk_com_fixa")
        frete = d3.number_input(f"Frete R$/{info['unidade']}", 0.0, 1e5, 0.0, 0.5, key="bk_frete",
                                help="Deixe 0 se o comprador busca na fazenda.")
        quem = d4.radio("Quem paga a comissão", ["comprador", "vendedor"], key="bk_quem", horizontal=True)
        r = broker.calcular_negocio(volume, preco, com_pct, com_fixa, frete, ref, quem)
        itens = [(brl(r["bruto"]), "valor do lote"),
                 (brl(r["comissao"]), "sua comissão de broker"),
                 (brl(r["liquido_vendedor"]), "fica para o produtor"),
                 ((("+" if r["vs_referencia"] >= 0 else "") + pct(r["vs_referencia"], 1)) if "vs_referencia" in r else "—",
                  "preço contra a referência Cepea")]
        st.markdown(visual.numeros_html(itens), unsafe_allow_html=True)
        if "vs_referencia" in r and r["vs_referencia"] < -0.05:
            st.warning("⚠️ Preço mais de 5% abaixo da referência: confira qualidade, frete e prazo antes de oferecer.")
        st.markdown("#### 📲 Proposta pronta")
        texto_padrao = broker.proposta_texto(produto, volume, preco, ss.get("bk_uf", "") or "—", ss.get("bk_janela", ""),
                                             ss.get("bk_prazo"), ss.get("bk_para", ""))
        texto = st.text_area("Mensagem (pode editar)", texto_padrao, height=230, key=f"bk_texto_{hash(texto_padrao)}")
        b1, b2 = st.columns(2)
        b1.link_button("📲 Abrir no WhatsApp", broker.link_whatsapp(texto), type="primary", width="stretch")
        b2.download_button("⬇️ Baixar proposta", texto, file_name="proposta-broker-agro.txt", width="stretch")
        st.caption("O WhatsApp abre com a mensagem escrita; você escolhe o contato e envia. "
                   "O nome do produtor só vai depois que o comprador mostrar interesse.")

    elif aba == abas[2]:
        vend = ss.get("bk_vendedor")
        if vend:
            st.markdown(f"**Negócio:** {vend['nome']} → {ss.get('bk_comprador', '')}")
            st.markdown(visual.numeros_html([
                (str(vend["agroscore"]), f"AgroScore do vendedor (faixa {vend['faixa']})", "agroscore"),
                ("⚠️ sim" if vend["restricao"] else "não", "restrição ativa"),
            ]), unsafe_allow_html=True)
        else:
            st.caption("Escolha um negócio em 🔎 Oportunidades para ver o risco do vendedor aqui.")
        feitos = 0
        for chave, texto in broker.CHECKLIST:
            if st.checkbox(texto, key=f"bk_chk_{chave}"):
                feitos += 1
        st.progress(feitos / len(broker.CHECKLIST), text=f"{feitos} de {len(broker.CHECKLIST)} itens conferidos")
        if feitos == len(broker.CHECKLIST):
            st.success("✅ Tudo conferido. Negócio pronto para fechar.")
        st.markdown(visual.aviso_html("Contratos, impostos e registro da atividade de corretagem: confirme com seu "
                                      "contador e advogado. A AgroCredit apoia a análise; quem decide é você."),
                    unsafe_allow_html=True)

    else:
        df = pd.DataFrame([{"Comprador": c["nome"], "Tipo": c.get("tipo", ""), "UF": c["uf"],
                            "Produto": broker.PRODUTOS_BROKER[c["produto"]]["nome"], "Quer comprar": c["volume"],
                            "Paga sobre a referência": c["premio"], "Pagamento (dias)": c["prazo_pagamento_dias"]}
                           for c in ss.broker_compradores])
        st.dataframe(df.style.format({"Quer comprar": lambda v: numero(v), "Paga sobre a referência": lambda v: pct(v, 1)}),
                     hide_index=True, width="stretch")
        st.caption("Os 6 primeiros são fictícios (demonstração). Os que você cadastrar ficam só nesta sessão.")
        with st.form("novo_comprador", clear_on_submit=True):
            st.markdown("**Cadastrar comprador**")
            f1, f2, f3 = st.columns([2, .7, 1.2])
            nome = f1.text_input("Nome do comprador *")
            uf = f2.text_input("UF", max_chars=2)
            prod = f3.selectbox("Produto", list(broker.PRODUTOS_BROKER),
                                format_func=lambda k: broker.PRODUTOS_BROKER[k]["nome"])
            g1, g2, g3 = st.columns(3)
            vol = g1.number_input("Quer comprar (volume)", 0.0, 1e9, 10_000.0, 1000.0, format="%.0f")
            premio = g2.number_input("Paga sobre a referência (%)", -30.0, 30.0, 0.0, 0.5)
            prazo = g3.number_input("Pagamento (dias)", 0, 365, 30)
            if st.form_submit_button("Adicionar", type="primary"):
                if not nome.strip() or len(uf.strip()) != 2:
                    st.error("Informe o nome e a UF (2 letras).")
                else:
                    ss.broker_compradores.append({"id": f"U{len(ss.broker_compradores) + 1:02d}", "nome": nome.strip(),
                                                  "uf": uf.strip().upper(), "produto": prod, "volume": vol,
                                                  "premio": premio / 100, "prazo_pagamento_dias": int(prazo),
                                                  "tipo": "Cadastrado"})
                    st.success(f"{nome.strip()} adicionado. Veja os encaixes em 🔎 Oportunidades.")


# ---------------------------------------------------------------- Páginas e menu por categorias
def _pagina(funcao, titulo, icone, url, descricao="", default=False, cotacoes=True):
    def rodar():
        if cotacoes:
            barra_cotacoes()
        if descricao:
            cabecalho(titulo, descricao)
        funcao()
    rodar.__name__ = f"pagina_{url}"
    if default:
        return st.Page(rodar, title=titulo, icon=icone, default=True)
    return st.Page(rodar, title=titulo, icon=icone, url_path=url)


P = {
    "inicio": _pagina(tela_inicio, "Visão geral", ":material/space_dashboard:", "visao-geral", default=True),
    "chat": _pagina(tela_assistente, "Assistente IA", ":material/forum:", "assistente", cotacoes=False),
    "analise": _pagina(tela_analise, "Análise de crédito", ":material/fact_check:", "analise",
                       "AgroScore, fluxo de caixa, dívidas e cenários do produtor, com dossiê em PDF para o comitê."),
    "simulador": _pagina(tela_simulador, "Simulador de crédito", ":material/calculate:", "simulador",
                         "Veja quanto fica a parcela e se ela cabe no caixa da fazenda."),
    "investimento": _pagina(tela_expansao, "Planejar investimento", ":material/agriculture:", "investimento",
                            "Vale a pena comprar vacas, trator ou pivô? Veja o retorno e o efeito no crédito."),
    "mercado": _pagina(tela_mercado, "Mercado agropecuário", ":material/trending_up:", "mercado",
                       "Preços de referência com fonte e data, dólar e Selic ao vivo, e quem sofre se o preço cair."),
    "broker": _pagina(tela_broker, "Broker Agro", ":material/handshake:", "broker",
                      "Conecte quem vende e quem compra no agro, sem estoque e sem fazenda: ache o negócio, calcule "
                      "sua comissão e mande a proposta pelo WhatsApp."),
    "produtores": _pagina(tela_carteira, "Produtores", ":material/groups:", "produtores",
                          "Cadastre um produtor para analisar. Só com autorização dele (LGPD)."),
    "whatsapp": _pagina(tela_whatsapp, "WhatsApp", ":material/chat:", "whatsapp",
                        "Simulação: veja como o produtor consulta, simula e lança despesas pelo celular."),
}
SECOES = {
    "Principal": ["inicio", "chat"],
    "Financeiro": ["analise", "simulador", "investimento"],
    "Agronegócio": ["mercado", "broker", "produtores"],
    "Suporte": ["whatsapp"],
}
pagina_atual = st.navigation({s: [P[k] for k in ks] for s, ks in SECOES.items()}, position="hidden")

if "_ir_pagina" in ss:
    st.switch_page(P[ss.pop("_ir_pagina")])

PROD = carteira.buscar(ss.produtor_id)
ANALISE = agroscore.calcular(PROD, PRECOS)

# ---------------------------------------------------------------- Busca global
BUSCA = {f"📄 {pg.title}": ("pagina", k) for k, pg in P.items()}
BUSCA.update({f"👤 {nome}": ("produtor", pid) for pid, nome in NOMES.items()})


def buscar():
    escolha = ss.get("busca")
    ss.busca = None
    if escolha not in BUSCA:
        return
    tipo, alvo = BUSCA[escolha]
    if tipo == "produtor":
        ss.produtor_id = alvo
        ss._ir_pagina = "analise"
    else:
        ss._ir_pagina = alvo


# ---------------------------------------------------------------- Barra lateral
with st.sidebar:
    st.markdown(visual.marca_html(), unsafe_allow_html=True)
    st.selectbox("Buscar", list(BUSCA), index=None, key="busca", on_change=buscar,
                 placeholder="🔎 Buscar página ou produtor…", label_visibility="collapsed")
    for secao, chaves in SECOES.items():
        st.markdown(visual.secao_html(secao), unsafe_allow_html=True)
        for k in chaves:
            st.page_link(P[k])
    st.divider()
    st.selectbox("👤 Produtor em análise", list(NOMES), format_func=NOMES.get, key="produtor_id")
    alertas_sb = painel.alertas(produtores, PRECOS)
    with st.popover(f"🔔 Alertas da carteira ({len(alertas_sb)})", width="stretch"):
        if not alertas_sb:
            st.markdown("Nenhum alerta. 🎉")
        for al in alertas_sb:
            st.markdown(f"{al['icone']} **{al['produtor']}**: {al['texto']}")
    st.button("❔ Como usar o site", on_click=abrir_tutorial, type="tertiary")
    st.caption("Carteira de demonstração com dados fictícios. Modo claro/escuro: menu ⋮ → Settings.")

if not ss.get("tutorial_visto") and (pagina_atual.url_path == P["inicio"].url_path or ss.get("tutorial_pedido")):
    ss.tutorial_visto = True
    ss.tutorial_pedido = False
    tutorial()

pagina_atual.run()

# Botão flutuante para perguntar à IA de qualquer página
if pagina_atual.url_path != P["chat"].url_path:
    with st.container(key="ac_fab"):
        st.page_link(P["chat"], label="Pergunte à IA", icon="💬")
