"""AgroCredit AI - inteligência de crédito para o agronegócio (painel web para bancos e cooperativas).

Rodar no computador:  streamlit run app.py
Todos os produtores da demonstração são fictícios.
"""

import altair as alt
import pandas as pd
import streamlit as st

from agrocredit import (AVISO_DECISAO, agroscore, assistente, bancos, broker, chat, curral, dossie, expansao, fazenda,
                        financas, mercado,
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
    "🌾 Dúvida da fazenda": ("fazenda", None),
    "🐄 Meu curral": ("curral", None),
    "🏦 Sou banco ou financeira": ("bancos", None),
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
        ("🏦", "Para bancos", "Plano Safra, teste de estresse da carteira e checklist de conformidade.", "bancos"),
        ("🐄", "Meu curral", "Pesagens, vacinas, coberturas e partos, com alertas do que fazer.", "curral"),
        ("🤝", "Broker Agro", "Anote quem vende e quem compra, veja seu ganho e escreva sua proposta.", "broker"),
        ("🤖", "Assistente IA", "Pergunte o que quiser e envie PDF ou planilhas para análise.", "chat"),
        ("🌾", "Dúvidas da fazenda", "Lavoura, gado, pasto, solo, pragas, máquinas: pergunte o que quiser do campo.", "fazenda"),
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


# ---------------------------------------------------------------- Dúvidas da fazenda
def _fz_perguntar(texto: str) -> None:
    ss.fz_pendente = texto


def _fz_resposta_base(pergunta: str) -> tuple[str, list[str]]:
    achado = fazenda.responder(pergunta)
    if achado["titulo"]:
        return (f"{achado['resposta']}\n\n_📚 Tema: {achado['titulo']}. {fazenda.AVISO}_", achado["parecidos"])
    areas = " · ".join(f"{ic} {nome}" for ic, nome in fazenda.CATEGORIAS.values())
    return ("Ainda não tenho uma resposta pronta para essa pergunta. 🤔\n\n"
            "**Tente assim:**\n"
            "- Use palavras simples do assunto, por exemplo: *\"vaca mancando\"*, *\"buva na soja\"*, "
            "*\"pasto degradado\"*.\n"
            "- Ou escolha uma área acima e toque numa pergunta pronta.\n\n"
            f"**Assuntos que eu já sei:** {areas}.\n\n"
            "_Com a IA completa ligada no site, eu respondo qualquer pergunta do campo, do jeito que você escrever._", [])


def tela_fazenda():
    """Pergunte qualquer coisa da fazenda: IA completa quando ligada, base de temas do campo quando não."""
    chave = assistente.chave_api(st.secrets if hasattr(st, "secrets") else None)
    ss.setdefault("fz_msgs", [])
    msgs = ss.fz_msgs
    st.markdown(visual.chat_css(), unsafe_allow_html=True)
    st.markdown(visual.titulo_html(
        "🌾 Dúvidas da fazenda",
        "Pergunte o que quiser sobre lavoura, gado, pasto, solo, pragas, máquinas, água, gestão e documentos."),
        unsafe_allow_html=True)
    st.caption("🟢 IA completa ligada: pergunte do seu jeito." if chave else
               f"⚪ Modo básico: respondo com a base de {len(fazenda.TEMAS)} temas do campo. "
               "Com a IA completa ligada no site, respondo qualquer pergunta.")

    pendente = ss.pop("fz_pendente", None)

    with st.container(key="ac_fz_areas"):
        nomes = {f"{ic} {nome}": cat for cat, (ic, nome) in fazenda.CATEGORIAS.items()}
        escolha = st.pills("Escolha uma área", list(nomes), key="fz_cat",
                           help="Toque numa área para ver perguntas prontas.")
        if escolha:
            temas = fazenda.por_categoria()[nomes[escolha]]
            with st.container(key="ac_sugestoes"):
                cols = st.columns(2)
                for k, t in enumerate(temas):
                    perg = fazenda.TEMAS[t]["perguntas"][0]
                    cols[k % 2].button(f"**{t}**  \n{perg}", key=f"fz-sug-{t}", width="stretch",
                                       on_click=_fz_perguntar, args=(perg,))

    for k, m in enumerate(msgs):
        with st.chat_message(m["role"], avatar="🌾" if m["role"] == "assistant" else None):
            st.markdown(m["content"])
            if m["role"] == "assistant" and m.get("parecidos") and k == len(msgs) - 1 and not pendente:
                st.caption("Temas parecidos:")
                cols = st.columns(len(m["parecidos"]))
                for j, t in enumerate(m["parecidos"]):
                    cols[j].button(t, key=f"fz-par-{k}-{j}", type="secondary", width="stretch",
                                   on_click=_fz_perguntar, args=(fazenda.TEMAS[t]["perguntas"][0],))

    entrada = st.chat_input("Pergunte qualquer coisa da fazenda…", key="fz_input")
    if entrada:
        pendente = entrada.strip() or None

    if not pendente:
        if msgs:
            c1, c2, _ = st.columns([1.3, 1.6, 4])
            c1.button("🧹 Nova conversa", type="tertiary", on_click=lambda: ss.update(fz_msgs=[]))
            texto = "\n\n".join(f"**{'Você' if m['role'] == 'user' else 'AgroCredit AI'}:** {m['content']}"
                                  for m in msgs)
            c2.download_button("⬇️ Baixar conversa", texto, file_name="duvidas-da-fazenda.md",
                               mime="text/markdown", type="tertiary")
        with st.expander(f"📚 Todos os temas ({len(fazenda.TEMAS)})"):
            rotulos = {f"{fazenda.CATEGORIAS[d['cat']][0]} {t}": t
                       for cat in fazenda.CATEGORIAS for t, d in fazenda.TEMAS.items() if d["cat"] == cat}
            tema = st.selectbox("Escolha um tema para ler", list(rotulos), index=None,
                                placeholder="Procure um tema…", key="fz_tema")
            if tema:
                t = rotulos[tema]
                st.markdown(fazenda.TEMAS[t]["resposta"])
                st.caption(fazenda.AVISO)
        return

    msgs.append({"role": "user", "content": pendente})
    with st.chat_message("user"):
        st.markdown(pendente)
    with st.chat_message("assistant", avatar="🌾"):
        resposta, parecidos = None, []
        perguntas = sum(1 for m in msgs if m["role"] == "user")
        if chave and perguntas <= assistente.LIMITE_PERGUNTAS:
            try:
                resposta = st.write_stream(assistente.responder_ia(
                    chat.historico_para_ia(msgs), "", chave, sistema_base=fazenda.SISTEMA_FAZENDA))
            except Exception:
                resposta = None
        if not resposta:
            texto, parecidos = _fz_resposta_base(pendente)
            resposta = st.write_stream(chat.digitar(texto))
    msgs.append({"role": "assistant", "content": resposta, "parecidos": parecidos})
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
    """Broker Agro: tabelas livres para quem vende, quem compra e os negócios; resultado e proposta do usuário."""
    if "bk_tab" not in ss:
        ss.bk_tab = {"ofertas": broker.tabela_vazia(broker.COL_OFERTAS),
                     "procuras": broker.tabela_vazia(broker.COL_PROCURAS),
                     "negocios": broker.tabela_vazia(broker.COL_NEGOCIOS),
                     "checklist": broker.checklist_inicial()}
        ss.bk_ver = {k: 0 for k in ss.bk_tab}
        ss.bk_cur = dict(ss.bk_tab)

    def chave(k):
        return f"bk_ed_{k}_{ss.bk_ver[k]}"

    # Valores atuais de cada tabela (com o que a pessoa acabou de digitar). Se a tabela saiu da tela,
    # o último estado guardado vira a base, assim nada se perde ao trocar de seção ou de página.
    for k in ss.bk_tab:
        if chave(k) in ss:
            ss.bk_cur[k] = broker.com_edicoes(ss.bk_tab[k], ss[chave(k)], broker.COLUNAS[k])
        else:
            ss.bk_tab[k] = ss.bk_cur[k]

    def trocar(k, df):
        """Mudança feita pelo sistema (levar encaixe, abrir planilha, limpar)."""
        df = broker.ajustar_colunas(df, broker.COLUNAS[k])
        ss.bk_tab[k] = df
        ss.bk_cur[k] = df
        ss.bk_ver[k] += 1

    def tabela(k, config):
        st.data_editor(ss.bk_tab[k], key=chave(k), num_rows="dynamic", hide_index=True, width="stretch",
                       column_config=config)

    texto = lambda rot, ajuda=None: st.column_config.TextColumn(rot, help=ajuda, default="")  # noqa: E731
    preco = lambda rot: texto(rot, "Escreva como quiser: 120, 120,50 ou R$ 1.200")  # noqa: E731
    qtd = texto("Quantidade", "Ex.: 1000 ou 1.000")

    calc = broker.calcular(ss.bk_cur["negocios"])
    r = broker.resumo(calc)
    st.markdown(visual.passos_html([
        ("📝", "Anote do seu jeito", "Quem vende, quem compra e seus negócios: qualquer produto, qualquer unidade."),
        ("📊", "Veja o resultado", "O sistema cruza vendedor e comprador e calcula a sua comissão e o seu ganho."),
        ("✍️", "Escreva sua proposta", "Com as suas palavras, e mande pelo WhatsApp."),
    ]), unsafe_allow_html=True)
    st.markdown(visual.numeros_html([
        (str(r["n"]), "negócios anotados"),
        (brl(r["aberto"]), "em negociação"),
        (brl(r["fechado"]), "em negócios fechados"),
        (brl(r["ganho_fechado"]), f"seu ganho nos fechados (+ {brl(r['ganho_previsto'])} previsto)",
         "Comissão + margem de revenda. 'Previsto' soma os negócios ainda abertos."),
    ]), unsafe_allow_html=True)

    abas = ["📦 Quem vende", "🛒 Quem compra", "🤝 Negócios e resultado", "✍️ Minha proposta", "✅ Checklist"]
    if ss.get("bk_aba") not in abas:
        ss.bk_aba = abas[0]
    aba = st.segmented_control("Seção", abas, key="bk_aba", label_visibility="collapsed") or abas[0]
    dica = "✏️ Toque numa célula para escrever. Use **+** no fim da tabela para mais linhas e a 🗑️ para apagar."

    if aba == abas[0]:
        st.caption(dica + " Escreva o produto do jeito que quiser (ex.: soja, café arábica, ureia, novilhas).")
        tabela("ofertas", {"Vendedor": texto("Vendedor"), "Produto": texto("Produto"), "Quantidade": qtd,
                           "Unidade": texto("Unidade", "sc, t, L, @, cabeças, kg…"),
                           "Preço pedido (R$/un)": preco("Preço pedido (R$/un)"), "Local": texto("Local"),
                           "Disponível em": texto("Disponível em"), "Observações": texto("Observações")})

    elif aba == abas[1]:
        st.caption(dica)
        tabela("procuras", {"Comprador": texto("Comprador"), "Produto": texto("Produto"), "Quantidade": qtd,
                            "Unidade": texto("Unidade", "sc, t, L, @, cabeças, kg…"),
                            "Preço que paga (R$/un)": preco("Preço que paga (R$/un)"), "Local": texto("Local"),
                            "Pagamento": texto("Pagamento", "Ex.: à vista, 30 dias"),
                            "Observações": texto("Observações")})

    elif aba == abas[2]:
        enc = broker.encaixes(ss.bk_cur["ofertas"], ss.bk_cur["procuras"])

        def levar(e):
            df = ss.bk_cur["negocios"].copy()
            vazias = df.index[df["Produto"].map(lambda v: not str(v or "").strip())]
            linha = broker.encaixe_para_negocio(e)
            if len(vazias):
                for c, v in linha.items():
                    df.at[vazias[0], c] = v
            else:
                df = pd.concat([df, pd.DataFrame([linha])], ignore_index=True)
            trocar("negocios", df)
            st.toast(f"{e['produto']} foi para Meus negócios ✅")

        with st.expander(f"💡 Encaixes entre quem vende e quem compra ({len(enc)})", expanded=bool(enc)):
            if not enc:
                st.caption("Anote em **Quem vende** e **Quem compra** o mesmo produto e os encaixes aparecem aqui.")
            for k, e in enumerate(enc[:15]):
                with st.container(border=True):
                    a, b = st.columns([3, 1.1])
                    lado_v = e["vendedor"] or "vendedor"
                    lado_c = e["comprador"] or "comprador"
                    a.markdown(f"**{e['produto']}** · {lado_v}{' (' + e['local_venda'] + ')' if e['local_venda'] else ''}"
                               f" → **{lado_c}**{' (' + e['local_compra'] + ')' if e['local_compra'] else ''}")
                    info = [f"{numero(e['quantidade'])} {e['unidade']}".strip() if e["quantidade"] else ""]
                    if e["diferenca_un"] is not None:
                        info.append(f"compra R$ {numero(e['preco_compra'], 2)} · venda R$ {numero(e['preco_venda'], 2)}"
                                    f" · diferença {brl(e['diferenca_total'])}")
                    a.caption(" · ".join(i for i in info if i) or "Preencha quantidade e preços para ver a diferença.")
                    if not e["unidades_ok"]:
                        a.caption("⚠️ As unidades são diferentes: confira antes de fechar.")
                    if e["diferenca_un"] is not None and e["diferenca_un"] < 0:
                        a.caption("⚠️ O comprador paga menos do que o vendedor pede.")
                    b.button("➕ Levar para negócios", key=f"bk_levar_{k}", on_click=levar, args=(e,), width="stretch")

        st.markdown("#### Meus negócios")
        st.caption(dica + " Preencha só o que quiser: com **comissão (%)** o sistema calcula sua comissão; "
                   "com **preço de compra e de venda** calcula a margem se você revender.")
        tabela("negocios", {
            "Produto": texto("Produto"), "Vendedor": texto("Vendedor"), "Comprador": texto("Comprador"),
            "Quantidade": qtd, "Unidade": texto("Unidade"),
            "Preço de compra (R$/un)": preco("Preço de compra (R$/un)"),
            "Preço de venda (R$/un)": preco("Preço de venda (R$/un)"),
            "Comissão (%)": texto("Comissão (%)", "Ex.: 1,5 ou 2%"),
            "Frete (R$/un)": preco("Frete (R$/un)"), "Entrega": texto("Entrega"), "Pagamento": texto("Pagamento"),
            "Status": st.column_config.SelectboxColumn("Status", options=broker.STATUS, required=True)})

        st.markdown("#### 📊 Resultado")
        if not len(calc):
            st.info("Preencha pelo menos o **produto** de um negócio para ver o resultado.")
        else:
            ver = calc[["Produto", "Comprador", "Status", "Valor do negócio", "Sua comissão", "Margem de revenda",
                        "Seu ganho"]]
            st.dataframe(ver.style.format({c: lambda v: brl(v) for c in ver.columns[3:]}), hide_index=True,
                         width="stretch")
            graf = calc.groupby(["Produto", "Status"], as_index=False)["Seu ganho"].sum()
            if graf["Seu ganho"].abs().sum() > 0:
                st.altair_chart(alt.Chart(graf).mark_bar(cornerRadiusEnd=4, height=22).encode(
                    x=alt.X("Seu ganho:Q", title="Seu ganho (R$)"), y=alt.Y("Produto:N", title=None, sort="-x"),
                    color=alt.Color("Status:N", scale=alt.Scale(domain=broker.STATUS,
                                                                range=["#2E6FA7", "#C98A12", "#247A52", "#9AA5A0"]),
                                    legend=alt.Legend(orient="top", title=None)),
                    tooltip=["Produto", "Status", alt.Tooltip("Seu ganho:Q", format=",.2f")],
                ).properties(height=max(120, 42 * graf["Produto"].nunique())), width="stretch")
            if r["perdas"]:
                st.warning(f"⚠️ {r['perdas']} negócio(s) com ganho negativo: o frete ou o preço de compra passam o de venda.")

    elif aba == abas[3]:
        negs = broker.preenchidas(ss.bk_cur["negocios"])
        rotulos = {i: f"{row['Produto']}" + (f" → {row['Comprador']}" if str(row['Comprador'] or '').strip() else "")
                   for i, row in negs.iterrows()}

        def inserir():
            i = ss.get("bk_prop_neg")
            campos = ss.get("bk_prop_campos") or []
            if i is None or not campos:
                return
            trecho = broker.linhas_do_negocio(negs.loc[i].to_dict(), campos)
            atual = ss.get("bk_prop_texto", "")
            ss.bk_prop_texto = (atual.rstrip() + "\n\n" if atual.strip() else "") + trecho

        st.caption("Escreva a proposta com as suas palavras. Se quiser, puxe dados de um negócio para dentro do texto.")
        if rotulos:
            c1, c2 = st.columns([1.2, 2])
            c1.selectbox("Puxar dados de (opcional)", list(rotulos), format_func=rotulos.get, index=None,
                         placeholder="Escolha um negócio", key="bk_prop_neg")
            c2.pills("O que colocar", broker.CAMPOS_PROPOSTA, selection_mode="multi", key="bk_prop_campos")
            st.button("➕ Colocar no meu texto", on_click=inserir,
                      disabled=ss.get("bk_prop_neg") is None or not ss.get("bk_prop_campos"))
        st.text_area("Sua proposta", key="bk_prop_texto", height=260,
                     placeholder="Ex.: Bom dia! Tenho uma oportunidade de soja para entrega em março…")
        texto_final = ss.get("bk_prop_texto", "").strip()
        st.caption(f"{len(texto_final)} caracteres")
        if texto_final:
            b1, b2 = st.columns(2)
            b1.link_button("📲 Abrir no WhatsApp", broker.link_whatsapp(texto_final), type="primary", width="stretch")
            b2.download_button("⬇️ Baixar proposta", texto_final, file_name="minha-proposta.txt", width="stretch")
            with st.expander("📋 Copiar o texto"):
                st.code(texto_final, language=None, wrap_lines=True)
            st.caption("O WhatsApp abre com o seu texto escrito; você escolhe o contato e envia.")

    else:
        st.caption("Sua lista de conferência antes de fechar. Mude os itens, acrescente ou apague à vontade.")
        tabela("checklist", {"Feito": st.column_config.CheckboxColumn("Feito", width="small"),
                             "Item": texto("Item")})
        chk = broker.preenchidas(ss.bk_cur["checklist"], "Item")
        if len(chk):
            feitos = int(chk["Feito"].fillna(False).astype(bool).sum())
            st.progress(feitos / len(chk), text=f"{feitos} de {len(chk)} itens conferidos")
            if feitos == len(chk):
                st.success("✅ Tudo conferido.")

    with st.expander("💾 Salvar ou abrir sua planilha"):
        st.caption("Suas tabelas ficam guardadas enquanto o site estiver aberto. Para guardar de vez, baixe a planilha "
                   "e abra de novo quando voltar.")
        s1, s2 = st.columns(2)
        s1.download_button("⬇️ Baixar minhas tabelas (Excel)", broker.exportar_excel(ss.bk_cur),
                           file_name="broker-agro.xlsx", width="stretch",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

        def limpar():
            for k in list(ss.bk_tab):
                trocar(k, broker.checklist_inicial() if k == "checklist" else broker.tabela_vazia(broker.COLUNAS[k]))
            ss.bk_prop_texto = ""
        s2.button("🧹 Começar do zero", on_click=limpar, width="stretch")
        arq = st.file_uploader("Abrir planilha salva", type=["xlsx"], key="bk_arquivo")
        if arq is not None and ss.get("bk_arquivo_lido") != arq.file_id:
            try:
                for k, df in broker.importar_excel(arq.getvalue()).items():
                    trocar(k, df)
                ss.bk_arquivo_lido = arq.file_id
                st.rerun()
            except Exception as erro:
                st.error(f"Não consegui abrir essa planilha: {erro}")
    st.markdown(visual.aviso_html("Contratos, impostos e registro da atividade de corretagem: confirme com seu "
                                  "contador e advogado."), unsafe_allow_html=True)


# ---------------------------------------------------------------- Tabelas que não se perdem ao trocar de página
def tabelas_persistentes(prefixo: str, iniciais: dict, aplicar) -> dict:
    """Guarda tabelas editáveis na sessão. Devolve os valores atuais (com o que a pessoa acabou de digitar)."""
    if f"{prefixo}_tab" not in ss:
        ss[f"{prefixo}_tab"] = dict(iniciais)
        ss[f"{prefixo}_cur"] = dict(iniciais)
        ss[f"{prefixo}_ver"] = {k: 0 for k in iniciais}
    tab, cur, ver = ss[f"{prefixo}_tab"], ss[f"{prefixo}_cur"], ss[f"{prefixo}_ver"]
    for k in tab:
        chave = f"{prefixo}_ed_{k}_{ver[k]}"
        if chave in ss:
            cur[k] = aplicar(k, tab[k], ss[chave])
        else:
            tab[k] = cur[k]
    return cur


def trocar_tabela(prefixo: str, k: str, df: pd.DataFrame) -> None:
    ss[f"{prefixo}_tab"][k] = df
    ss[f"{prefixo}_cur"][k] = df
    ss[f"{prefixo}_ver"][k] += 1


def editor(prefixo: str, k: str, config: dict, **extra) -> None:
    st.data_editor(ss[f"{prefixo}_tab"][k], key=f"{prefixo}_ed_{k}_{ss[f'{prefixo}_ver'][k]}", hide_index=True,
                   width="stretch", column_config=config, **extra)


def brl_curto(v: float) -> str:
    """R$ 12,3 mi / R$ 850 mil: cabe nos quadros de número no celular."""
    if abs(v) >= 1e6:
        return "R$ " + numero(v / 1e6, 1) + " mi"
    if abs(v) >= 1e3:
        return "R$ " + numero(v / 1e3, 0) + " mil"
    return brl(v)


def _txtcol(rot, ajuda=None):
    return st.column_config.TextColumn(rot, help=ajuda, default="")


# ---------------------------------------------------------------- Para bancos e financeiras
def _aplicar_checklist(_k, base, estado):
    df = base.copy()
    for i, mud in (estado or {}).get("edited_rows", {}).items():
        if "OK" in mud and int(i) in df.index:
            df.at[int(i), "OK"] = bool(mud["OK"])
    return df


def tela_bancos():
    """Ferramentas para bancos, cooperativas de crédito e financeiras."""
    st.markdown(visual.numeros_html([
        ("9%", "Pronamp ao ano (médio produtor)", "Taxa máxima do Plano Safra 2026/27."),
        ("12,5%", "custeio empresarial ao ano", "Grande produtor, fora do Pronaf e Pronamp."),
        ("0,5% a 7,5%", "Pronaf ao ano (agricultura familiar)", "Depende da linha e do produto."),
        ("−1 ponto", "no custeio com práticas sustentáveis", bancos.NOTA_SUSTENTAVEL),
    ]), unsafe_allow_html=True)

    abas = ["📋 Linhas do Plano Safra", "🧪 Teste de estresse da carteira", "✅ Conformidade (MCR)"]
    if ss.get("bc_aba") not in abas:
        ss.bc_aba = abas[0]
    aba = st.segmented_control("Seção", abas, key="bc_aba", label_visibility="collapsed") or abas[0]

    if aba == abas[0]:
        st.markdown(visual.titulo_html("Linhas de crédito rural", f"Taxas máximas da safra {bancos.SAFRA}."),
                    unsafe_allow_html=True)
        st.dataframe(bancos.tabela_linhas(), hide_index=True, width="stretch", column_config={
            "Juros máx. (% a.a.)": st.column_config.ProgressColumn("Juros máx. (% a.a.)", format="%.1f%%",
                                                                   min_value=0, max_value=13)})
        st.caption(bancos.NOTA_SUSTENTAVEL)

        st.markdown("#### 🎯 Em qual linha o produtor se encaixa?")
        seletor_produtor()
        receita = financas.indicadores(PROD, PRECOS)["receita"]
        c1, c2 = st.columns([1.3, 1])
        renda = c1.number_input("Renda bruta anual (R$)", 0.0, 1e10, float(round(receita, -3)), 10_000.0,
                                format="%.0f", help="Já vem com a receita estimada do produtor selecionado.")
        caf = c2.toggle("Tem CAF (agricultura familiar)", value=renda <= bancos.PRONAF_RENDA_MAX)
        enq = bancos.enquadramento(renda, caf)
        st.success(f"**{enq['grupo']}** · {enq['texto']}")

        st.markdown("#### 🧮 Simular a parcela e ver se cabe no caixa")
        linhas = enq["linhas"]
        c1, c2 = st.columns(2)
        linha = c1.selectbox("Linha", linhas["Linha"].tolist())
        taxa = float(linhas.loc[linhas["Linha"] == linha, "Juros máx. (% a.a.)"].iloc[0])
        valor = c2.number_input("Valor (R$)", 0.0, 1e9, 300_000.0, 10_000.0, format="%.0f")
        c3, c4 = st.columns(2)
        anos = c3.slider("Prazo (anos)", 1, 12, 5)
        carencia = c4.slider("Carência (anos)", 0, min(3, anos - 1), 0) if anos > 1 else 0
        parcela = bancos.parcela_price(valor, taxa, anos, carencia)
        depois = financas.indicadores(PROD, PRECOS, parcela_extra_anual=parcela)
        cabe = depois["dscr"] >= financas.DSCR_ALVO
        st.markdown(visual.numeros_html([
            (brl(parcela), "parcela por ano (Price)"),
            (f"{taxa:.1f}%", "juros máximos ao ano"),
            (vezes(depois["dscr"]), f"cobertura de {PROD['nome']} com a parcela", "dscr"),
        ]), unsafe_allow_html=True)
        (st.success if cabe else st.warning)(
            "✅ Cabe no caixa com folga." if cabe else
            f"⚠️ Fica apertado: a cobertura ficaria abaixo de {vezes(financas.DSCR_ALVO)}. Teste prazo maior ou valor menor.")
        st.caption("Fontes: " + " · ".join(f"[{n}]({u})" for n, u in bancos.FONTES)
                   + ". Confira sempre a norma vigente antes de contratar.")

    elif aba == abas[1]:
        st.markdown(visual.titulo_html("E se der errado?", "Veja quanto da carteira fica em risco num cenário ruim."),
                    unsafe_allow_html=True)
        nomes_c = list(bancos.CENARIOS)

        def usar_cenario():
            q, s, c, j = bancos.CENARIOS[ss.bc_cen or nomes_c[0]]
            ss.bc_q, ss.bc_s, ss.bc_c, ss.bc_j = q, s, c, j
        for k, v in zip(("bc_q", "bc_s", "bc_c", "bc_j"), (10, 0, 0, 0)):
            ss.setdefault(k, v)
        st.pills("Cenários prontos", nomes_c, key="bc_cen", on_change=usar_cenario)
        c1, c2 = st.columns(2)
        q = c1.slider("Queda no preço dos produtos", 0, 50, key="bc_q", format="%d%%")
        s = c2.slider("Quebra de safra / produção", 0, 50, key="bc_s", format="%d%%")
        c = c1.slider("Alta dos custos", 0, 40, key="bc_c", format="%d%%")
        j = c2.slider("Alta dos juros (pontos)", 0, 8, key="bc_j", format="+%d")
        with st.expander("⚙️ Suposições de risco (editáveis)"):
            st.caption("Chance de não pagar em 12 meses por faixa do AgroScore, e quanto se perde depois das garantias. "
                       "Troque pelos números do seu banco.")
            pdf = pd.DataFrame({"Faixa": list(bancos.PD_PADRAO), "Chance de não pagar (%)": list(bancos.PD_PADRAO.values())})
            pdf = st.data_editor(pdf, hide_index=True, disabled=["Faixa"], key="bc_pd")
            lgd = st.slider("Perda se não pagar (LGD)", 0, 100, int(bancos.LGD_PADRAO), format="%d%%")
        pd_faixa = dict(zip(pdf["Faixa"], pdf["Chance de não pagar (%)"].astype(float)))
        df = bancos.estresse(carteira.todos(), PRECOS, q / 100, s / 100, c / 100, j, pd_faixa, lgd)
        r = bancos.resumo_estresse(df)
        st.markdown(visual.numeros_html([
            (brl_curto(r["exposicao"]), "exposição total da carteira"),
            (brl_curto(r["exposicao_risco"]), "em produtores apertados ou que não pagam"),
            (f"{r['nao_paga']} de {len(df)}", "produtores que não pagam no cenário"),
            (brl_curto(r["perda"]), f"perda esperada ({pct(r['pct_perda'])} da exposição)",
             "Exposição × chance de não pagar × perda se não pagar. É uma estimativa."),
        ]), unsafe_allow_html=True)
        st.dataframe(df.style.format({"Exposição (R$)": brl, "Cobertura hoje": vezes, "Cobertura no cenário": vezes,
                                      "Chance de não pagar": pct, "Perda esperada (R$)": brl}),
                     hide_index=True, width="stretch")
        if len(df):
            g = alt.Chart(df).mark_bar(cornerRadiusEnd=4, height=22).encode(
                x=alt.X("Perda esperada (R$):Q", title="Perda esperada (R$)"),
                y=alt.Y("Produtor:N", sort="-x", title=None),
                color=alt.Color("Situação:N", scale=alt.Scale(domain=["OK", "Apertado", "Não paga"],
                                                              range=[VERDE, DOURADO, VERMELHO])),
                tooltip=["Produtor", "Situação", alt.Tooltip("Perda esperada (R$):Q", format=",.0f")])
            st.altair_chart(g.properties(height=40 * len(df) + 30), width="stretch")
        with st.expander("📊 Comparar todos os cenários prontos"):
            comp = []
            for nome, (cq, cs, cc, cj) in bancos.CENARIOS.items():
                rr = bancos.resumo_estresse(bancos.estresse(carteira.todos(), PRECOS, cq / 100, cs / 100, cc / 100, cj,
                                                            pd_faixa, lgd))
                comp.append({"Cenário": nome, "Não pagam": rr["nao_paga"], "Exposição em risco": brl(rr["exposicao_risco"]),
                             "Perda esperada": brl(rr["perda"]), "% da carteira": pct(rr["pct_perda"])})
            st.dataframe(pd.DataFrame(comp), hide_index=True, width="stretch")
        st.download_button("⬇️ Baixar resultado (CSV)", df.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                           file_name="estresse-carteira.csv", mime="text/csv", type="tertiary")
        st.caption("Modelo simplificado para apoiar a decisão. Não substitui o modelo de risco e a política de crédito do banco.")

    else:
        st.markdown(visual.titulo_html("Conformidade do crédito rural",
                                       "Marque o que já foi conferido. Os 5 primeiros itens são impedimentos do MCR 2-9."),
                    unsafe_allow_html=True)
        seletor_produtor()
        pid = ss.produtor_id
        if "bcc_tab" in ss and pid not in ss.bcc_tab:      # primeiro checklist deste produtor
            ss.bcc_tab[pid] = ss.bcc_cur[pid] = bancos.checklist_df()
            ss.bcc_ver[pid] = 0
        cur = tabelas_persistentes("bcc", {pid: bancos.checklist_df()}, _aplicar_checklist)
        feitos = int(cur[pid]["OK"].sum())
        st.progress(feitos / len(cur[pid]), text=f"{feitos} de {len(cur[pid])} itens conferidos")
        editor("bcc", pid, {"OK": st.column_config.CheckboxColumn("OK", width="small"),
                            "Item": st.column_config.TextColumn("Item", width="large"),
                            "Por quê": st.column_config.TextColumn("Por quê"),
                            "Onde conferir": st.column_config.TextColumn("Onde conferir")},
               disabled=["Item", "Por quê", "Onde conferir"])
        parecer = bancos.parecer_conformidade(cur[pid], PROD["nome"])
        st.code(parecer, language=None, wrap_lines=True)
        st.download_button("⬇️ Baixar parecer (.txt)", parecer, file_name=f"conformidade-{pid}.txt", type="tertiary")
        st.caption("Fontes: " + " · ".join(f"[{n}]({u})" for n, u in bancos.FONTES)
                   + ". A consulta às bases oficiais é feita pelo analista do banco.")


# ---------------------------------------------------------------- Meu curral
def _aplicar_curral(k, base, estado):
    return curral.com_edicoes(base, estado, curral.COLUNAS[k])


def tela_curral():
    """Controle do gado em tabelas livres: animais, pesagens, vacinas e reprodução."""
    iniciais = {k: curral.tabela_vazia(c) for k, c in curral.COLUNAS.items()}
    cur = tabelas_persistentes("cr", iniciais, _aplicar_curral)
    area = ss.get("cr_area", 0.0)
    r = curral.resumo(cur, area_ha=area)
    st.markdown(visual.passos_html([
        ("🐄", "Anote seus animais", "Brinco, categoria e lote, do jeito que você usa."),
        ("⚖️", "Lance pesagens e manejos", "Peso, vacinas, vermífugos e coberturas."),
        ("🔔", "Veja o que fazer", "Ganho de peso, doses atrasadas e partos chegando."),
    ]), unsafe_allow_html=True)
    st.markdown(visual.numeros_html([
        (str(r["animais"]), "animais anotados"),
        (f"{numero(r['gmd_medio'], 2)} kg/dia" if r["gmd_medio"] is not None else "—", "ganho médio de peso",
         "GMD: quanto cada animal ganhou por dia entre a primeira e a última pesagem."),
        (str(r["doses_atrasadas"]), f"doses atrasadas (+ {r['doses_proximas']} chegando)"),
        (str(r["partos_30"]), "partos nos próximos 30 dias"),
    ]), unsafe_allow_html=True)
    avisos = curral.alertas(cur)
    if avisos:
        st.markdown(visual.insight_html("🔔 O que fazer agora", [f"{ic} {t}" for ic, t in avisos[:8]]),
                    unsafe_allow_html=True)

    abas = ["🐄 Animais", "⚖️ Pesagens", "💉 Vacinas e remédios", "🐮 Reprodução", "📊 Resumo"]
    if ss.get("cr_aba") not in abas:
        ss.cr_aba = abas[0]
    aba = st.segmented_control("Seção", abas, key="cr_aba", label_visibility="collapsed") or abas[0]
    dica = "✏️ Toque numa célula para escrever. Use **+** no fim da tabela para mais linhas. Datas: 05/03/2026."
    data = lambda rot: _txtcol(rot, "Ex.: 05/03/2026")  # noqa: E731

    if aba == abas[0]:
        st.caption(dica)
        editor("cr", "animais", {"Brinco": _txtcol("Brinco", "Número do brinco ou como você identifica"),
                                 "Nome": _txtcol("Nome"),
                                 "Categoria": _txtcol("Categoria", "Ex.: " + ", ".join(curral.CATEGORIAS)),
                                 "Raça": _txtcol("Raça"), "Sexo": _txtcol("Sexo", "F ou M"),
                                 "Nascimento": data("Nascimento"), "Lote": _txtcol("Lote"),
                                 "Observações": _txtcol("Observações")}, num_rows="dynamic")
    elif aba == abas[1]:
        st.caption(dica + " Uma linha para cada pesagem de cada animal.")
        editor("cr", "pesagens", {"Brinco": _txtcol("Brinco"), "Data": data("Data"),
                                  "Peso (kg)": _txtcol("Peso (kg)", "Ex.: 350 ou 350,5"),
                                  "Observações": _txtcol("Observações")}, num_rows="dynamic")
        rend = st.slider("Rendimento de carcaça (para calcular arrobas)", 45, 60, 52, format="%d%%") / 100
        gp = curral.ganho_de_peso(cur["pesagens"], rend)
        if len(gp):
            st.markdown("#### Resultado por animal")
            st.dataframe(gp, hide_index=True, width="stretch", column_config={
                "GMD (kg/dia)": st.column_config.NumberColumn(format="%.2f"),
                "Arrobas (@)": st.column_config.NumberColumn(format="%.1f"),
                "Primeiro peso (kg)": st.column_config.NumberColumn(format="%.0f"),
                "Último peso (kg)": st.column_config.NumberColumn(format="%.0f")})
            gg = gp.dropna(subset=["GMD (kg/dia)"])
            if len(gg):
                g = alt.Chart(gg).mark_bar(cornerRadiusEnd=4, height=22, color=VERDE).encode(
                    x=alt.X("GMD (kg/dia):Q", title="Ganho médio diário (kg/dia)"), y=alt.Y("Brinco:N", sort="-x", title=None),
                    tooltip=["Brinco", alt.Tooltip("GMD (kg/dia):Q", format=".2f")])
                st.altair_chart(g.properties(height=40 * len(gg) + 30), width="stretch")
        else:
            st.info("Lance pelo menos duas pesagens do mesmo brinco, em datas diferentes, para ver o ganho de peso.")
    elif aba == abas[2]:
        st.caption(dica + " Em 'Brinco ou lote' pode escrever um animal, um lote ou 'Todos'.")
        editor("cr", "sanidade", {"Brinco ou lote": _txtcol("Brinco ou lote"), "Data": data("Data"),
                                  "Manejo": _txtcol("Manejo", "Vacina, vermífugo, carrapaticida, casqueamento…"),
                                  "Produto": _txtcol("Produto"), "Próxima dose": data("Próxima dose"),
                                  "Observações": _txtcol("Observações")}, num_rows="dynamic")
        ag = curral.agenda_sanidade(cur["sanidade"])
        if len(ag):
            st.markdown("#### 📅 Agenda das próximas doses")
            st.dataframe(ag, hide_index=True, width="stretch")
        st.caption("Doses e produtos: siga a bula e o veterinário. Vacinas obrigatórias seguem o calendário do seu estado.")
    elif aba == abas[3]:
        st.caption(dica + " Diagnóstico: prenhe, vazia ou deixe em branco se ainda não fez o toque/ultrassom.")
        editor("cr", "reproducao", {"Brinco": _txtcol("Brinco"), "Data da cobertura ou IA": data("Data da cobertura ou IA"),
                                    "Touro ou sêmen": _txtcol("Touro ou sêmen"),
                                    "Diagnóstico": _txtcol("Diagnóstico", "Prenhe, vazia ou em branco"),
                                    "Observações": _txtcol("Observações")}, num_rows="dynamic")
        cal = curral.calendario_partos(cur["reproducao"])
        if len(cal):
            st.markdown("#### 🗓️ Calendário de partos")
            st.dataframe(cal, hide_index=True, width="stretch")
            st.caption(f"Parto previsto = cobertura + {curral.GESTACAO_DIAS} dias (média; varia com a raça). "
                       f"Secagem sugerida {curral.SECAGEM_ANTES_DIAS} dias antes do parto (gado de leite).")
    else:
        st.number_input("Área de pasto (hectares)", 0.0, 1e6, step=1.0, key="cr_area",
                        help="Para calcular a lotação em UA por hectare.")
        st.markdown(visual.numeros_html([
            (numero(r["ua"], 1), "unidades animais (UA)", "1 UA = 450 kg de peso vivo, pela última pesagem."),
            (numero(r["lotacao"], 2) + " UA/ha" if r["lotacao"] is not None else "—", "lotação do pasto"),
            (str(r["vazias"]), "vacas/novilhas vazias"),
        ]), unsafe_allow_html=True)
        if r["por_categoria"]:
            dc = pd.DataFrame({"Categoria": list(r["por_categoria"]), "Animais": list(r["por_categoria"].values())})
            g = alt.Chart(dc).mark_bar(cornerRadiusEnd=4, height=22, color=VERDE).encode(
                x=alt.X("Animais:Q", title="Animais"), y=alt.Y("Categoria:N", sort="-x", title=None),
                tooltip=["Categoria", "Animais"])
            st.altair_chart(g.properties(height=40 * len(dc) + 30), width="stretch")
        st.page_link(P["fazenda"], label="Dúvida de manejo? Pergunte em Dúvidas da fazenda", icon="🌾")

    with st.expander("💾 Salvar ou abrir sua planilha"):
        st.download_button("⬇️ Baixar planilha do curral (Excel)", curral.exportar_excel(cur),
                           file_name="meu-curral.xlsx", type="primary",
                           mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        c1, c2 = st.columns(2)
        if c1.button("📋 Ver um exemplo"):
            for k, df in curral.exemplo().items():
                trocar_tabela("cr", k, df)
            st.rerun()
        if c2.button("🧹 Começar do zero"):
            for k, c in curral.COLUNAS.items():
                trocar_tabela("cr", k, curral.tabela_vazia(c))
            st.rerun()
        arq = st.file_uploader("Abrir planilha salva", type=["xlsx"], key="cr_upload")
        if arq is not None and ss.get("cr_arquivo_lido") != (arq.name, arq.size):
            try:
                for k, df in curral.importar_excel(arq.getvalue()).items():
                    trocar_tabela("cr", k, df)
                ss.cr_arquivo_lido = (arq.name, arq.size)
                st.rerun()
            except Exception as e:
                st.error(f"Não consegui abrir a planilha: {e}")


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
    "fazenda": _pagina(tela_fazenda, "Dúvidas da fazenda", ":material/grass:", "duvidas-da-fazenda", cotacoes=False),
    "analise": _pagina(tela_analise, "Análise de crédito", ":material/fact_check:", "analise",
                       "AgroScore, fluxo de caixa, dívidas e cenários do produtor, com dossiê em PDF para o comitê."),
    "simulador": _pagina(tela_simulador, "Simulador de crédito", ":material/calculate:", "simulador",
                         "Veja quanto fica a parcela e se ela cabe no caixa da fazenda."),
    "investimento": _pagina(tela_expansao, "Planejar investimento", ":material/agriculture:", "investimento",
                            "Vale a pena comprar vacas, trator ou pivô? Veja o retorno e o efeito no crédito."),
    "mercado": _pagina(tela_mercado, "Mercado agropecuário", ":material/trending_up:", "mercado",
                       "Preços de referência com fonte e data, dólar e Selic ao vivo, e quem sofre se o preço cair."),
    "bancos": _pagina(tela_bancos, "Para bancos", ":material/account_balance:", "bancos",
                      "Para bancos, cooperativas e financeiras: linhas do Plano Safra, teste de estresse da carteira "
                      "e checklist de conformidade do crédito rural."),
    "curral": _pagina(tela_curral, "Meu curral", ":material/pets:", "curral",
                      "Controle seus animais do seu jeito: pesagens, vacinas, coberturas e partos, com alertas."),
    "broker": _pagina(tela_broker, "Broker Agro", ":material/handshake:", "broker",
                      "Sua mesa de negócios do seu jeito: anote quem vende e quem compra, veja o resultado e "
                      "escreva sua proposta."),
    "produtores": _pagina(tela_carteira, "Produtores", ":material/groups:", "produtores",
                          "Cadastre um produtor para analisar. Só com autorização dele (LGPD)."),
    "whatsapp": _pagina(tela_whatsapp, "WhatsApp", ":material/chat:", "whatsapp",
                        "Simulação: veja como o produtor consulta, simula e lança despesas pelo celular."),
}
SECOES = {
    "Principal": ["inicio", "chat", "fazenda"],
    "Financeiro": ["analise", "simulador", "investimento", "bancos"],
    "Agronegócio": ["mercado", "curral", "broker", "produtores"],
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
if pagina_atual.url_path not in (P["chat"].url_path, P["fazenda"].url_path):
    with st.container(key="ac_fab"):
        st.page_link(P["chat"], label="Pergunte à IA", icon="💬")
