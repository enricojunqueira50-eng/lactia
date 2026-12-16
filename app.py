"""AgroCredit AI - inteligência de crédito para o agronegócio (painel web para bancos e cooperativas).

Rodar no computador:  streamlit run app.py
Todos os produtores da demonstração são fictícios.
"""

import altair as alt
import pandas as pd
import streamlit as st

from agrocredit import (AVISO_DECISAO, agroscore, assistente, chat, dossie, expansao, financas, mercado,
                        riscos, simulador, visual, whatsapp)
from agrocredit.formato import brl, numero, pct, vezes
from agrocredit.produtores import ATIVIDADES, Carteira, novo_produtor

st.set_page_config(page_title="AgroCredit AI · Inteligência financeira para quem produz",
                   page_icon="🌾", layout="wide", initial_sidebar_state="auto")


@st.cache_data(show_spinner=False)
def fundo_uri() -> str:
    return visual.fundo_data_uri()


FUNDO = fundo_uri()
st.markdown(visual.css(FUNDO), unsafe_allow_html=True)

MODULOS = ["🏠 Início", "📊 Análise de crédito", "🧮 Simulador", "🚜 Expansão", "📈 Mercado",
           "🤖 Chat IA", "💬 WhatsApp", "🗂️ Carteira e cadastro"]
VERDE, AZUL, DOURADO, VERMELHO = "#1f8a54", "#0b2540", "#d6a334", "#c0392b"

ss = st.session_state
if "modulo" not in ss:
    ss.modulo = MODULOS[0]
if "carteira" not in ss:
    ss.carteira = Carteira()
if "ajustes_preco" not in ss:
    ss.ajustes_preco = {}
carteira: Carteira = ss.carteira
for _chave in ("modulo", "produtor_id"):          # trocas pedidas por telas (aplicadas antes dos widgets)
    if f"_ir_{_chave}" in ss:
        ss[_chave] = ss.pop(f"_ir_{_chave}")


def ir_para(modulo: str) -> None:
    ss.modulo = modulo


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

# ---------------------------------------------------------------- Barra lateral
with st.sidebar:
    st.markdown(visual.marca_html(), unsafe_allow_html=True)
    st.radio("Módulos", MODULOS, key="modulo", label_visibility="collapsed")
    st.divider()
    produtores = carteira.todos()
    nomes = {p["id"]: f"{p['nome']} ({p['uf']})" for p in produtores}
    if ss.get("produtor_id") not in nomes:
        ss.produtor_id = produtores[0]["id"]
    st.selectbox("👤 Produtor em análise", list(nomes), format_func=nomes.get, key="produtor_id")
    st.caption("Carteira de demonstração com dados fictícios.")

PROD = carteira.buscar(ss.produtor_id)
ANALISE = agroscore.calcular(PROD, PRECOS)


def grafico_barras_h(df, campo_x, campo_y, titulo_x, dominio=None, cor=VERDE, formato=",.0f"):
    escala = alt.Scale(domain=dominio) if dominio else alt.Undefined
    base = alt.Chart(df).encode(
        y=alt.Y(f"{campo_y}:N", sort=None, title=None, axis=alt.Axis(labelLimit=260, labelFontSize=12)),
        x=alt.X(f"{campo_x}:Q", title=titulo_x, scale=escala, axis=alt.Axis(grid=True, gridOpacity=.25)),
        tooltip=[alt.Tooltip(f"{campo_y}:N", title="Item"), alt.Tooltip(f"{campo_x}:Q", title=titulo_x, format=formato)])
    barras = base.mark_bar(color=cor, cornerRadiusEnd=4, height=18)
    rotulos = base.mark_text(align="left", dx=5, fontSize=12, color="#24332b").encode(
        text=alt.Text(f"{campo_x}:Q", format=formato))
    return (barras + rotulos).properties(height=38 * len(df) + 20)


# ---------------------------------------------------------------- Telas
def tela_inicio():
    st.markdown(visual.hero_html(FUNDO), unsafe_allow_html=True)
    b1, b2, b3, _ = st.columns([1.3, 1.2, 1.3, 1])
    b1.button("📊 Analisar produtor", type="primary", on_click=ir_para, args=(MODULOS[1],), width="stretch")
    b2.button("🧮 Simular crédito", on_click=ir_para, args=(MODULOS[2],), width="stretch")
    b3.button("💬 Ver o WhatsApp", on_click=ir_para, args=(MODULOS[6],), width="stretch")

    linhas = []
    for p in carteira.todos():
        a = agroscore.calcular(p, PRECOS)
        ped = p.get("pedido") or {}
        linhas.append({"Produtor": p["nome"], "UF": p["uf"], "Atividade": p["atividade"],
                       "AgroScore": a["score"], "Faixa": a["faixa"], "Pedido (R$)": ped.get("valor", 0),
                       "DSCR com pedido": a["indicadores"]["dscr"], "Sugestão": agroscore.sugestao(a)[0]})
    df = pd.DataFrame(linhas)
    baixo = (df["Faixa"].isin(["A", "B"])).mean() if len(df) else 0
    st.markdown(visual.numeros_html([
        (str(len(df)), "produtores na carteira"),
        (brl(df["Pedido (R$)"].sum()), "em crédito solicitado"),
        (numero(df["AgroScore"].mean()) if len(df) else "—", "AgroScore médio"),
        (pct(baixo), "da carteira em risco baixo (A/B)"),
    ]), unsafe_allow_html=True)

    alertas = df[df["DSCR com pedido"] < financas.DSCR_ALVO]
    if len(alertas):
        st.warning("⚠️ **Atenção:** " + ", ".join(alertas["Produtor"]) +
                   f" ficam abaixo da cobertura de {vezes(financas.DSCR_ALVO)} com o crédito pedido.")

    st.markdown("### Carteira em análise")
    st.dataframe(df.style.format({"Pedido (R$)": lambda v: brl(v), "DSCR com pedido": lambda v: vezes(v)}),
                 hide_index=True, width="stretch")

    st.markdown("### O que a plataforma faz")
    cartoes = [
        ("📊", "Análise de crédito", "AgroScore, fluxo de caixa, endividamento, estresse e dossiê em PDF.", MODULOS[1]),
        ("🧮", "Simulador", "Price ou SAC, carência e se a parcela cabe no caixa da fazenda.", MODULOS[2]),
        ("🚜", "Expansão", "Vale a pena comprar vacas, trator ou pivô? VPL, TIR e payback.", MODULOS[3]),
        ("📈", "Mercado", "Leite, soja, milho, boi, dólar e Selic, e o efeito na carteira.", MODULOS[4]),
        ("🤖", "Chat IA", "Converse como no Claude: perguntas livres, anexos em PDF e planilhas.", MODULOS[5]),
        ("💬", "WhatsApp", "O produtor consulta, simula e lança despesas pelo celular.", MODULOS[6]),
    ]
    cols = st.columns(2)
    for i, (ic, tit, txt, dest) in enumerate(cartoes):
        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(visual.cartao_html(ic, tit, txt), unsafe_allow_html=True)
                st.button("Abrir →", key=f"abrir-{i}", on_click=ir_para, args=(dest,))
    st.markdown(visual.aviso_html(AVISO_DECISAO), unsafe_allow_html=True)


def tela_analise():
    p, a = PROD, ANALISE
    ind, ped_info, ped = a["indicadores"], a["pedido"], PROD.get("pedido") or {}
    st.markdown(f"**{p['nome']}** · {p['municipio']}/{p['uf']} · {p['atividade']} · "
                f"{numero(p['area_ha'])} ha" + (f" · {numero(p['rebanho'])} cabeças" if p.get("rebanho") else ""))
    if ped.get("valor"):
        st.caption(f"Pedido: {brl(ped['valor'])} — {ped.get('finalidade', '')} · {ped['prazo_meses']} meses · "
                   f"{pct(ped['taxa_aa'], 1)} a.a. · carência {ped.get('carencia_meses', 0)} meses · {ped.get('sistema')}")

    abas = st.tabs(["🧾 Parecer", "💵 Fluxo de caixa", "🏦 Endividamento", "🌦️ Riscos e cenários", "📄 Dossiê PDF"])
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
            (brl(ind["geracao_caixa"]), f"geração de caixa (margem {pct(ind['margem'])})"),
            (vezes(ind["dscr"]), f"cobertura da dívida com o pedido (alvo {vezes(financas.DSCR_ALVO)})"),
            (brl(ped_info.get("capacidade", {}).get("credito_max", 0)), "capacidade de crédito estimada"),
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
            (pct(ind["ltv"]), "dívida sobre patrimônio (LTV)"),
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

        st.markdown("#### 🧬 Gêmeo digital financeiro")
        st.caption("Mexa nos controles e veja, na hora, o que acontece com o caixa da fazenda.")
        g1, g2, g3 = st.columns(3)
        vp = g1.slider("Preço dos produtos", -40, 30, 0, 5, format="%d%%")
        vv = g2.slider("Produção (clima, sanidade)", -50, 30, 0, 5, format="%d%%")
        vc = g3.slider("Custos de produção", -20, 40, 0, 5, format="%d%%")
        g = riscos.gemeo_digital(p, PRECOS, vp / 100, vv / 100, vc / 100)
        st.markdown(visual.numeros_html([
            (brl(g["receita"]), "receita anual"),
            (brl(g["geracao_caixa"]), "geração de caixa"),
            (vezes(g["dscr"]), "cobertura da dívida"),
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
    ped = PROD.get("pedido") or {}
    c1, c2, c3 = st.columns(3)
    valor = c1.number_input("Valor do financiamento (R$)", 1_000.0, 100_000_000.0,
                            float(ped.get("valor") or 500_000), 10_000.0, format="%.0f")
    taxa = c2.number_input("Juros ao ano (%)", 0.0, 60.0, float(ped.get("taxa_aa", 0.10)) * 100, 0.5) / 100
    prazo = c3.select_slider("Prazo (meses)", [12, 24, 36, 48, 60, 72, 84, 96, 120, 144, 180],
                             value=ped.get("prazo_meses", 60) if ped.get("prazo_meses") in
                             [12, 24, 36, 48, 60, 72, 84, 96, 120, 144, 180] else 60)
    c4, c5 = st.columns(2)
    carencia = c4.slider("Carência (meses, pagando só juros)", 0, min(36, prazo - 6), min(ped.get("carencia_meses", 0), prazo - 6))
    sistema = c5.radio("Sistema", ["Price", "SAC"], horizontal=True,
                       index=1 if ped.get("sistema") == "SAC" else 0,
                       help="Price: parcelas iguais. SAC: parcelas começam maiores e vão diminuindo.")
    tab = simulador.simular(valor, taxa, prazo, carencia, sistema)
    r = simulador.resumo(tab, carencia)
    st.markdown(visual.numeros_html([
        (brl(r["primeira_parcela"], 2), "primeira parcela" + (" (depois da carência)" if carencia else "")),
        (brl(r["total_pago"]), "total pago"),
        (brl(r["total_juros"]), "total de juros"),
        (brl(r["parcela_carencia"], 2) if carencia else "—", "parcela na carência (só juros)"),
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
    st.caption(f"Simulando para **{PROD['nome']}**. Escolha um projeto-modelo e ajuste os números.")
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
        (brl(av["vpl"]), "VPL (valor criado hoje)"),
        (pct(av["tir"], 1) if av["tir"] is not None else "—", "TIR (retorno ao ano)"),
        (numero(av["payback"], 1) + " anos" if av["payback"] is not None else "não se paga", "payback"),
        (f"{vezes(imp['dscr_antes'])} → {vezes(imp['dscr_depois'])}", "cobertura da dívida antes → depois"),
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
           (f"{numero(selic, 2)}%" if selic else "—", "Selic meta ao ano (Banco Central)")]), unsafe_allow_html=True)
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
        linhas.append({"Produtor": p["nome"], "DSCR hoje": antes, "DSCR com a queda": depois,
                       "Situação": "OK" if depois >= financas.DSCR_ALVO else ("Apertado" if depois >= 1 else "Não paga")})
    df = pd.DataFrame(linhas)
    st.dataframe(df.style.format({"DSCR hoje": vezes, "DSCR com a queda": vezes}), hide_index=True, width="stretch")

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
        usar_dados = st.toggle(f"Usar os números de {PROD['nome']}", value=True, key="chat_usar_dados")
        st.caption("🟢 IA ligada" if chave else "⚪ Modo sem IA (ative a chave para respostas livres)")

    st.markdown(visual.chat_css(), unsafe_allow_html=True)
    pendente = ss.pop("chat_pendente", None)

    if not conv["msgs"] and not pendente:
        st.markdown(visual.boas_vindas_html(chat.saudacao()), unsafe_allow_html=True)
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

    entrada = st.chat_input("Pergunte à AgroCredit AI…", key="chat-input",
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
    esq, dir_ = st.columns([1.15, 1])
    with esq:
        st.markdown(f"**Simulador da conversa** — você está no celular de **{PROD['nome']}**.")
        if "wa" not in ss or ss.get("wa_produtor") != PROD["id"]:
            ss.wa = {"sessao": whatsapp.nova_sessao(PROD["id"]),
                     "msgs": [("bot", f"Olá, {PROD['nome']}! " + whatsapp.MENU)]}
            ss.wa_produtor = PROD["id"]
        caixa = st.container(height=460, border=True)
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
    with dir_:
        st.markdown("#### Como colocar no WhatsApp de verdade")
        st.markdown(
            "1. Criar um app em **Meta for Developers** e adicionar o produto **WhatsApp** (API oficial da Meta).\n"
            "2. Pegar o **token**, o **Phone number ID** e o **App secret**.\n"
            "3. Hospedar o servidor `whatsapp_bot/servidor.py` (ex.: Render ou Railway) com essas chaves como variáveis.\n"
            "4. No painel da Meta, apontar o **webhook** para `https://SEU-SERVIDOR/webhook` com o seu verify token.\n"
            "5. Cadastrar quais telefones são de quais produtores (`AGROCREDIT_TELEFONES`).")
        st.markdown(visual.aviso_html(
            "A Meta cobra pelas mensagens conforme o tipo e o país; confira a tabela vigente no site da Meta. "
            "Peça autorização do produtor antes de enviar mensagens (opt-in) e trate os dados pela LGPD."),
            unsafe_allow_html=True)
        st.caption("Guia completo: arquivo WHATSAPP.md do projeto.")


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
            ss._ir_modulo = MODULOS[1]
            st.rerun()
        except ValueError as e:
            st.error(str(e))

    st.markdown("### Produtores cadastrados")
    if not carteira.cadastrados:
        st.caption("Nenhum ainda. Os da demonstração aparecem na tela Início.")
    for p in carteira.cadastrados:
        c1, c2 = st.columns([4, 1])
        c1.markdown(f"**{p['nome']}** · {p.get('municipio', '')}/{p.get('uf', '')} · {p['atividade']}")
        if c2.button("Remover", key=f"rm-{p['id']}"):
            carteira.remover(p["id"])
            st.rerun()


# ---------------------------------------------------------------- Navegação
TELAS = {MODULOS[0]: tela_inicio, MODULOS[1]: tela_analise, MODULOS[2]: tela_simulador, MODULOS[3]: tela_expansao,
         MODULOS[4]: tela_mercado, MODULOS[5]: tela_assistente, MODULOS[6]: tela_whatsapp, MODULOS[7]: tela_carteira}

if ss.modulo not in (MODULOS[0], MODULOS[5]):
    st.markdown(visual.titulo_html(ss.modulo), unsafe_allow_html=True)
TELAS[ss.modulo]()
