"""Agro Mind Dairy - gestão inteligente da fazenda e do leite (painel web).

Rodar:  streamlit run app.py
"""

import os
from datetime import date

import pandas as pd
import streamlit as st

from lactia import assistente, backup, banco, cambio, demo, fazenda, fechamento, producao
from lactia.relatorio import gerar_pdf, nome_mes
from lactia.formato import brl, descrever, litros, numero
from lactia.importacao import (ParametrosImportacao, cambio_de_empate, comparar,
                               simular_cambio)
from lactia.interpretador import interpretar
from lactia.validacao import verificar
from lactia.tema import FOTO_URL, FUNDOS, aplicar_fundo
from lactia.pagamento import pagamento_produtor
from lactia import visual

NOME = "Agro Mind Dairy"
st.set_page_config(page_title=f"{NOME} · Gestão inteligente da fazenda", page_icon="🌾",
                   layout="wide", initial_sidebar_state="auto")
visual.aplicar_estilo(st)

MODULOS = ["🏠 Início", "🤖 Assistente IA", "🥛 Leite e produtores", "🚜 Fazenda e custos",
           "🌎 Mercado e importação"]
if "modulo" not in st.session_state:
    st.session_state.modulo = MODULOS[0]


def ir_para(modulo: str) -> None:
    st.session_state.modulo = modulo


# ---------------------------------------------------------------- Barra lateral
with st.sidebar:
    st.markdown(visual.marca_html(NOME), unsafe_allow_html=True)
    st.radio("Módulos", MODULOS, key="modulo", label_visibility="collapsed")
    st.divider()
    with st.expander("⚙️ Configurações"):
        fundo = st.selectbox("Fundo do painel", FUNDOS, index=0)
        modo_demo = st.toggle("Usar dados de demonstração",
                              value=(os.getenv("LACTIA_DEMO") == "1"  # no site online:
                                     or os.path.exists(os.path.join(os.path.dirname(__file__), "SITE_DEMO"))),
                              help="Abre um banco separado (demo.db) com 10 produtores e 3 meses "
                                   "de dados fictícios. Seus dados reais não são alterados.")
        if modo_demo and st.button("Recriar dados de demonstração"):
            demo.recriar_demo().close()
            st.rerun()
aplicar_fundo(st, fundo)

if modo_demo:
    con = demo.conectar_demo()
else:
    con = banco.conectar()
    backup.backup_diario(banco.CAMINHO_PADRAO)  # 1 cópia automática por dia

with st.sidebar:
    with st.expander("💾 Backup"):
        if modo_demo:
            st.caption("Backup desligado no modo demonstração.")
        else:
            copias = backup.listar_backups(banco.CAMINHO_PADRAO)
            st.caption(f"{len(copias)} cópia(s) na pasta backups/. "
                       + (f"Última: {copias[-1].stem.split('_', 1)[1].replace('_', ' ')}" if copias else ""))
            if st.button("Fazer backup agora"):
                destino = backup.fazer_backup(banco.CAMINHO_PADRAO)
                st.success(f"Backup salvo: {destino.name}" if destino else "Ainda não há dados para salvar.")
    if modo_demo:
        st.caption("🎬 Modo demonstração: dados fictícios.")


@st.cache_data(ttl=3600, show_spinner=False)
def dolar_hoje():
    """Cotação do dólar no Banco Central, guardada por 1 hora."""
    return cambio.cotacao_atual()


def salvar_registro(registro: dict) -> bool:
    """Salva mostrando erro amigável se o mês estiver fechado."""
    try:
        return banco.salvar(con, registro)
    except fechamento.MesFechadoError as exc:
        st.error(f"🔒 {exc}")
        return False


def avisar_queda(registro: dict) -> None:
    """Tarefa 5: depois de salvar uma coleta, avisa se a produção caiu."""
    itens = registro.get("registros") or [registro]
    nomes = [i["produtor"] for i in itens if i.get("tipo") == "coleta"]
    for a in producao.alertas_queda(con, produtores=nomes) if nomes else []:
        st.warning(f"📉 {a['produtor']} entregou {litros(a['litros'])}, "
                   f"{numero(a['queda_pct'], 0)}% abaixo da média dos últimos 7 dias "
                   f"({litros(a['media'])}).")

# ---------------------------------------------------------------- Assistente (chat)
def tela_assistente():
    st.subheader("🤖 Pergunte ao Agro Mind Dairy")
    chave = assistente.chave_api(st.secrets if hasattr(st, "secrets") else None)
    dolar_chat = dolar_hoje() or banco.ultimo_cambio(con, "USD")
    if chave:
        st.caption("Respostas com inteligência artificial (Claude), usando os dados da sua fazenda. "
                   "Confira valores importantes antes de decidir.")
    else:
        st.caption("Modo sem IA: respondo os números da sua fazenda e mais de 20 temas do agro "
                   "(solo, soja, milho, pasto, silagem, sanidade, crédito...). "
                   "Para perguntas livres, ative a IA (veja ASSISTENTE.md).")

    if "chat" not in st.session_state:
        st.session_state.chat = [{"role": "assistant", "content":
            "Olá! Sou o assistente do **Agro Mind Dairy**. Pode perguntar **qualquer coisa sobre a fazenda**: "
            "lavoura, solo, pasto, gado de leite e de corte, sanidade, custos, crédito rural, "
            "e também sobre **importação** e o mercado."}]

    c_limpar, _ = st.columns([1, 4])
    if c_limpar.button("🧹 Nova conversa"):
        st.session_state.chat = st.session_state.chat[:1]
        st.rerun()

    for m in st.session_state.chat:
        with st.chat_message(m["role"], avatar="🌾" if m["role"] == "assistant" else "🧑‍🌾"):
            st.markdown(m["content"])

    sugestoes = ["Importar leite em pó compensa hoje?", "Como fazer calagem do solo?",
                 "Como controlar carrapato?", "Qual o custo por litro este mês?"]
    escolhida = None
    cols = st.columns(len(sugestoes))
    for col, texto in zip(cols, sugestoes):
        if col.button(texto, key=f"sug-{texto}"):
            escolhida = texto

    pergunta = st.chat_input("Pergunte qualquer coisa sobre a sua fazenda...") or escolhida
    perguntas_feitas = sum(1 for m in st.session_state.chat if m["role"] == "user")
    if pergunta and perguntas_feitas >= assistente.LIMITE_PERGUNTAS:
        st.warning("Limite de perguntas desta conversa atingido. Clique em 'Nova conversa'.")
    elif pergunta:
        st.session_state.chat.append({"role": "user", "content": pergunta})
        with st.chat_message("user", avatar="🧑‍🌾"):
            st.markdown(pergunta)
        with st.chat_message("assistant", avatar="🌾"):
            if chave:
                try:
                    contexto = assistente.montar_contexto(con, dolar_chat)
                    resposta = st.write_stream(assistente.responder_ia(
                        [m for m in st.session_state.chat if m is not st.session_state.chat[0]],
                        contexto, chave))
                except Exception as exc:
                    resposta = ("Não consegui falar com a IA agora (" + type(exc).__name__ +
                                "). Respondendo no modo sem IA:\n\n" +
                                assistente.responder_offline(pergunta, con, dolar_chat))
                    st.markdown(resposta)
            else:
                resposta = assistente.responder_offline(pergunta, con, dolar_chat)
                st.markdown(resposta)
        st.session_state.chat.append({"role": "assistant", "content": resposta})

# ---------------------------------------------------------------- Lançar
def tela_lancar():
    st.subheader("Escreva do jeito que você fala")
    st.markdown(
        "- `produtor Joao entregou 420 litros ontem`\n"
        "- `Joao 420, Maria 310, Pedro 150 litros`\n"
        "- `Joao gordura 3,6 proteina 3,2 ccs 250 cbt 80`\n"
        "- `gastei 850 de racao`\n"
        "- `vendi 200 kg de queijo por 9.000`\n"
        "- `dolar 5,40` ou `peso argentino 0,0055`")
    frase = st.text_input("Frase")
    if st.button("Lançar") and frase:
        st.session_state.pop("lancamento_pendente", None)
        reg = interpretar(frase)
        datas = [r.get("data") or date.today().isoformat()
                 for r in (reg.get("registros") or [reg])]
        if reg.get("tipo") in ("coleta", "lote", "qualidade", "despesa", "venda") and any(
                fechamento.mes_fechado(con, d) for d in datas):
            st.error(f"🔒 O mês {datas[0][:7]} já foi fechado. Reabra na aba Fechamento para lançar.")
            reg = {"tipo": "bloqueado"}
        registros_produtor = (reg.get("registros", []) if reg.get("tipo") == "lote"
                              else [reg] if reg.get("tipo") in ("coleta", "qualidade") else [])
        sugestoes = []
        for indice, item in enumerate(registros_produtor):
            nome = item.get("produtor")
            sugestao = banco.sugerir_produtor(con, nome) if nome else None
            if sugestao:
                sugestoes.append((indice, nome, sugestao))
        alertas = verificar(con, reg)  # Tarefa 17: valores absurdos
        if reg["tipo"] == "bloqueado":
            pass
        elif sugestoes or alertas:
            st.session_state["lancamento_pendente"] = {
                "registro": reg,
                "sugestoes": sugestoes,
                "alertas": alertas,
                "frase": frase,
            }
        elif salvar_registro(reg):
            st.success(f"✅ Entendi e salvei — {descrever(reg)}")
            avisar_queda(reg)
        else:
            st.warning("Não entendi essa frase. Ensine o interpretador (veja TAREFAS.md).")

    pendente = st.session_state.get("lancamento_pendente")
    if pendente and pendente["frase"] != frase:
        st.info("Há uma sugestão pendente para outra frase. Clique em Lançar para atualizá-la.")
    elif pendente and not pendente["sugestoes"]:
        # Só alertas de valor: confirmar ou cancelar
        st.error("⚠️ Confira antes de salvar:\n\n" +
                 "\n".join(f"- {a}" for a in pendente["alertas"]))
        salvar_assim, cancelar = st.columns(2)
        with salvar_assim:
            if st.button("Está certo, salvar mesmo assim", key="salvar_alerta"):
                registro = pendente["registro"]
                if salvar_registro(registro):
                    st.session_state.pop("lancamento_pendente", None)
                    st.success(f"✅ Registro salvo — {descrever(registro)}")
                    avisar_queda(registro)
        with cancelar:
            if st.button("Cancelar e corrigir a frase", key="cancelar_alerta"):
                st.session_state.pop("lancamento_pendente", None)
                st.info("Lançamento cancelado. Corrija a frase e clique em Lançar.")
    elif pendente:
        sugestoes = pendente["sugestoes"]
        if pendente.get("alertas"):
            st.error("⚠️ Confira antes de salvar:\n\n" +
                     "\n".join(f"- {a}" for a in pendente["alertas"]))
        texto = "; ".join(f"{nome} → {sugestao}" for _, nome, sugestao in sugestoes)
        st.warning(f"Produtor não cadastrado. Você quis dizer: {texto}?")
        corrigir, manter = st.columns(2)
        with corrigir:
            if st.button("Corrigir para a sugestão e lançar", key="corrigir_produtor"):
                registro = pendente["registro"]
                alvos = (registro.get("registros", []) if registro.get("tipo") == "lote"
                         else [registro])
                for indice, _, sugestao in sugestoes:
                    alvos[indice]["produtor"] = sugestao
                if salvar_registro(registro):
                    st.session_state.pop("lancamento_pendente", None)
                    st.success(f"✅ Registro corrigido e salvo — {descrever(registro)}")
                    avisar_queda(registro)
                else:
                    st.error("Não foi possível salvar o registro corrigido.")
        with manter:
            if st.button("Salvar com o nome informado", key="manter_produtor"):
                registro = pendente["registro"]
                if salvar_registro(registro):
                    st.session_state.pop("lancamento_pendente", None)
                    st.success(f"✅ Registro salvo — {descrever(registro)}")
                    avisar_queda(registro)
                else:
                    st.warning("Não entendi essa frase. Ensine o interpretador (veja TAREFAS.md).")

# ---------------------------------------------------------------- Fazenda
def tela_fazenda():
    st.subheader("Custo médio da fazenda por litro")
    mes_selecionado = st.date_input("Mês de referência", value=date.today())
    resumo_mes = fazenda.resumo_mensal(con, mes_selecionado.strftime("%Y-%m"))
    c1, c2, c3 = st.columns(3)
    c1.metric("Despesas do mês", brl(resumo_mes['despesas']))
    c2.metric("Leite entregue no mês", litros(resumo_mes['litros']))
    custo = resumo_mes["custo_por_litro"]
    c3.metric("Custo por litro", brl(custo, 4) + "/L" if custo is not None else "Sem entregas")
    if custo is None:
        st.info("Lance as coletas do mês para calcular o custo por litro.")

    st.subheader("📉 Alertas de queda de produção")
    st.caption("Última entrega de cada produtor comparada com a média dos 7 dias anteriores.")
    quedas = producao.alertas_queda(con)
    if quedas:
        st.dataframe(pd.DataFrame([{
            "Produtor": a["produtor"], "Data": a["data"], "Entregou": litros(a["litros"]),
            "Média 7 dias": litros(a["media"]), "Queda": f"{numero(a['queda_pct'], 0)}%"}
            for a in quedas]), width="stretch", hide_index=True)
    else:
        st.success("Nenhuma queda acima de 20%. 👍")

# ---------------------------------------------------------------- Pagamento
def tela_pagamento():
    st.subheader("Pagamento por qualidade")
    resumo = banco.resumo_produtores(con)
    if not resumo:
        st.info("Lance coletas e análises na aba 'Lançar'.")
    else:
        linhas = []
        for r in resumo:
            pg = pagamento_produtor(r["litros"], r)
            linhas.append({
                "Produtor": r["produtor"], "Litros": r["litros"],
                "Gordura %": r["gordura"], "Proteína %": r["proteina"],
                "CCS": r["ccs"], "CBT": r["cbt"],
                "R$/L": pg["preco_final"], "Total R$": pg["total"]})
        df = pd.DataFrame(linhas)
        st.dataframe(df, width="stretch")
        st.metric("Total a pagar", brl(df['Total R$'].sum()))

# ---------------------------------------------------------------- Fechamento
def tela_fechamento():
    st.subheader("📅 Fechamento do mês")
    st.caption("Calcula o pagamento de todos os produtores, gera o PDF de cada um e trava "
               "os lançamentos do mês.")
    meses = [r[0] for r in con.execute(
        "SELECT DISTINCT substr(data, 1, 7) FROM coletas ORDER BY 1 DESC")]
    if not meses:
        st.info("Lance coletas para poder fechar um mês.")
    else:
        mes_sel = st.selectbox("Mês", meses, format_func=nome_mes)
        if fechamento.mes_fechado(con, mes_sel):
            itens = fechamento.itens_fechados(con, mes_sel)
            st.success(f"🔒 {nome_mes(mes_sel).capitalize()} está fechado.")
        else:
            itens = fechamento.calcular_mes(con, mes_sel)
            st.warning("Prévia — este mês ainda está aberto.")

        df_f = pd.DataFrame([{
            "Produtor": i["produtor"], "Litros": litros(i["litros"]),
            "R$/L": brl(i["preco_final"], 4), "Total": brl(i["total"])} for i in itens])
        st.dataframe(df_f, width="stretch", hide_index=True)
        c1, c2 = st.columns(2)
        c1.metric("Leite no mês", litros(sum(i["litros"] for i in itens)))
        c2.metric("Total a pagar", brl(sum(i["total"] for i in itens)))

        if fechamento.mes_fechado(con, mes_sel):
            st.markdown("**📄 Demonstrativos em PDF**")
            laticinio = st.text_input("Nome do laticínio no PDF", value="Laticínio Agro Mind Dairy")
            try:
                st.download_button("Baixar PDF de todos os produtores",
                                   gerar_pdf(itens, mes_sel, laticinio),
                                   file_name=f"pagamentos_{mes_sel}.pdf", mime="application/pdf")
                escolhido = st.selectbox("Ou um produtor só", [i["produtor"] for i in itens])
                item = next(i for i in itens if i["produtor"] == escolhido)
                st.download_button(f"Baixar PDF de {escolhido}", gerar_pdf([item], mes_sel, laticinio),
                                   file_name=f"pagamento_{mes_sel}_{escolhido}.pdf",
                                   mime="application/pdf")
            except RuntimeError as exc:
                st.error(str(exc))
            with st.expander("Reabrir o mês"):
                st.caption("Use só para corrigir erros. O mês volta a aceitar lançamentos.")
                if st.checkbox("Confirmo que quero reabrir este mês", key="conf-reabrir") and \
                        st.button("Reabrir mês"):
                    fechamento.reabrir_mes(con, mes_sel)
                    st.rerun()
        else:
            confirma = st.checkbox(f"Confirmo os valores de {nome_mes(mes_sel)} e quero fechar o mês",
                                   key="conf-fechar")
            if st.button("🔒 Fechar mês", disabled=not confirma, type="primary"):
                try:
                    r = fechamento.fechar_mes(con, mes_sel)
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    st.success(f"Mês fechado: {litros(r['litros'])}, total {brl(r['total'])}.")
                    st.rerun()

# ---------------------------------------------------------------- Importação
def tela_importacao():
    st.subheader("Leite em pó importado x leite local")
    st.warning("Impostos simplificados e valores de EXEMPLO. Confirme alíquotas "
               "com despachante/contador antes de decidir.")

    cambio_bcb = dolar_hoje()
    if cambio_bcb:
        cambio_padrao, origem = cambio_bcb, "Banco Central (hoje)"
    elif banco.ultimo_cambio(con, "USD"):
        cambio_padrao, origem = banco.ultimo_cambio(con, "USD"), "último valor lançado"
    else:
        cambio_padrao, origem = 5.40, "valor de exemplo (sem internet)"
    st.caption(f"Dólar inicial: {brl(cambio_padrao, 4)} — fonte: {origem}")
    c1, c2, c3 = st.columns(3)
    with c1:
        fob = st.number_input("Preço FOB (US$/kg)", value=3.50, step=0.05)
        frete = st.number_input("Frete (US$/kg)", value=0.15, step=0.01)
        seguro = st.number_input("Seguro (%)", value=0.5, step=0.1)
        dolar = st.number_input("Dólar (R$)", value=float(cambio_padrao), step=0.01)
    with c2:
        ii = st.number_input("Imposto de Importação (%)", value=0.0, step=0.5)
        ipi = st.number_input("IPI (%)", value=0.0, step=0.5)
        pis = st.number_input("PIS (%)", value=2.10, step=0.05)
        cofins = st.number_input("COFINS (%)", value=9.65, step=0.05)
    with c3:
        icms = st.number_input("ICMS (%)", value=18.0, step=0.5)
        desp = st.number_input("Despesas no Brasil (R$/kg)", value=0.40, step=0.05)
        lpk = st.number_input("Litros de leite por kg de pó", value=8.0, step=0.1)
        local = st.number_input("Preço do leite local (R$/L)", value=2.50, step=0.05)

    p = ParametrosImportacao(fob, frete, seguro, dolar, ii, ipi, pis, cofins, icms, desp, lpk)
    res = comparar(p, local)

    m1, m2, m3 = st.columns(3)
    m1.metric("Importado (R$/L equiv.)", brl(res['importado_litro'], 3))
    m2.metric("Local (R$/L)", brl(res['local_litro'], 3))
    empate = cambio_de_empate(p, local)
    m3.metric("Dólar de empate", brl(empate))
    st.success(f"**{res['decisao']}** — diferença de {brl(abs(res['diferenca_por_litro']), 3)}/L")

    # Tarefa 10: alerta de oportunidade
    folga = (empate - dolar) / dolar * 100
    if dolar < empate:
        st.warning(f"⚠️ Atenção: importar está compensando. O dólar está {numero(folga, 1)}% "
                   f"abaixo do dólar de empate ({brl(empate)}).")
    else:
        st.info(f"Importar só compensa se o dólar cair para {brl(empate)} "
                f"(queda de {numero(-folga, 1)}%).")

    st.markdown("**E se o dólar mudar?**")
    st.dataframe(pd.DataFrame(simular_cambio(p, local)), width="stretch")

    with st.expander("Detalhe dos impostos por kg"):
        st.json(res["detalhe"])

# ---------------------------------------------------------------- Câmbio
def tela_cambio():
    st.subheader("Dólar — Banco Central")
    dias = st.slider("Dias de histórico", 30, 365, 90)
    try:
        hist = cambio.buscar_historico(dias)
        df = pd.DataFrame(hist, columns=["data", "dolar"])
        df["data"] = pd.to_datetime(df["data"], dayfirst=True)
        st.line_chart(df.set_index("data"))
        prev = cambio.prever(df["dolar"].tolist(), 30)
        st.metric("Previsão em 30 dias úteis (tendência)", brl(prev['previsao']),
                  help="Modelo simples, só para estudo.")
        st.caption(f"Faixa provável: {brl(prev['faixa_min'])} a {brl(prev['faixa_max'])} "
                   f"• tendência {prev['direcao']}")
    except Exception as e:
        st.error(f"Não consegui buscar o câmbio ({e}). Lance manualmente: 'dolar 5,40'.")

# -------------------------------------------------------------- Histórico
def tela_historico():
    st.subheader("Histórico de coletas, análises e despesas")
    registros = banco.listar_historico(con)
    if not registros:
        st.info("Ainda não há coletas, análises ou despesas para mostrar.")
    else:
        nomes_tipos = {
            "coleta": "Coleta",
            "qualidade": "Análise de qualidade",
            "despesa": "Despesa",
        }
        colunas = {
            "tipo": "Tipo", "id": "ID", "data": "Data", "produtor": "Produtor",
            "litros": "Litros", "gordura": "Gordura %", "proteina": "Proteína %",
            "ccs": "CCS", "cbt": "CBT", "descricao": "Descrição", "valor": "Valor (R$)",
        }
        df_historico = pd.DataFrame(registros).rename(columns=colunas)
        df_historico["Tipo"] = df_historico["Tipo"].map(nomes_tipos)
        st.dataframe(df_historico, hide_index=True, width="stretch")

        por_chave = {f"{r['tipo']}:{r['id']}": r for r in registros}

        def rotulo_registro(chave):
            registro = por_chave[chave]
            detalhe = registro.get("produtor") or registro.get("descricao") or ""
            return (f"{nomes_tipos[registro['tipo']]} · #{registro['id']} · "
                    f"{registro['data']} · {detalhe}")

        selecionado = st.selectbox(
            "Selecione um registro para corrigir ou apagar",
            options=list(por_chave),
            format_func=rotulo_registro,
        )
        registro = por_chave[selecionado]
        campos_por_tipo = {
            "coleta": ("data", "produtor", "litros"),
            "qualidade": ("data", "produtor", "gordura", "proteina", "ccs", "cbt"),
            "despesa": ("data", "descricao", "valor"),
        }
        campos = campos_por_tipo[registro["tipo"]]
        valores_iniciais = {campo: registro[campo] for campo in campos}
        config_editor = {
            "data": st.column_config.TextColumn("Data (AAAA-MM-DD)", required=True),
            "produtor": st.column_config.TextColumn("Produtor"),
            "descricao": st.column_config.TextColumn("Descrição"),
            "litros": st.column_config.NumberColumn("Litros", min_value=0.0001),
            "gordura": st.column_config.NumberColumn("Gordura %"),
            "proteina": st.column_config.NumberColumn("Proteína %"),
            "ccs": st.column_config.NumberColumn("CCS"),
            "cbt": st.column_config.NumberColumn("CBT"),
            "valor": st.column_config.NumberColumn("Valor (R$)", min_value=0),
        }

        with st.form(key=f"form-historico-{selecionado}"):
            editado = st.data_editor(
                pd.DataFrame([valores_iniciais]),
                hide_index=True,
                num_rows="fixed",
                column_config={campo: config_editor[campo] for campo in campos},
                width="stretch",
            )
            salvar_edicao = st.form_submit_button("Salvar alterações")

        if salvar_edicao:
            dados = {}
            for campo in campos:
                valor = editado.iloc[0][campo]
                if pd.isna(valor):
                    valor = None
                elif isinstance(valor, pd.Timestamp):
                    valor = valor.date().isoformat()
                dados[campo] = valor
            try:
                atualizado = banco.atualizar(con, registro["tipo"], registro["id"], dados)
            except ValueError as exc:
                st.error(str(exc))
            else:
                if atualizado:
                    st.success("Registro atualizado.")
                    st.rerun()
                else:
                    st.error("O registro não foi encontrado; atualize o histórico e tente novamente.")

        confirmar = st.checkbox(
                "Confirmo que quero apagar este registro permanentemente.",
                key=f"confirmar-apagar-{selecionado}",
        )
        if st.button("Apagar registro", disabled=not confirmar):
                try:
                    apagado = banco.apagar(con, registro["tipo"], registro["id"])
                except ValueError as exc:
                    st.error(str(exc))
                else:
                    if apagado:
                        st.success("Registro apagado.")
                        st.rerun()
                    else:
                        st.error("O registro não foi encontrado; atualize o histórico e tente novamente.")

# ------------------------------------------------------------- Produtores
def tela_produtores():
    st.subheader("Cadastro de produtores")
    with st.form("form-produtor"):
        nome_produtor = st.text_input("Nome do produtor")
        telefone_produtor = st.text_input("Telefone")
        fazenda_produtor = st.text_input("Fazenda")
        rota_produtor = st.text_input("Rota de coleta")
        salvar_cadastro = st.form_submit_button("Cadastrar ou atualizar produtor")
    if salvar_cadastro:
        try:
            banco.salvar_produtor(
                con, nome_produtor, telefone_produtor, fazenda_produtor,
                rota_coleta=rota_produtor)
        except ValueError as exc:
            st.error(str(exc))
        else:
            st.success(f"Cadastro de {nome_produtor.strip()} salvo.")

    produtores = banco.listar_produtores(con)
    if produtores:
        df_produtores = pd.DataFrame(produtores).rename(columns={
            "nome": "Nome", "telefone": "Telefone",
            "fazenda": "Fazenda", "rota_coleta": "Rota de coleta",
        })
        st.dataframe(df_produtores, hide_index=True, width="stretch")
    else:
        st.info("Cadastre os produtores para receber sugestões ao lançar registros.")


# ---------------------------------------------------------------- Início
def tela_inicio():
    hoje = date.today()
    mes = fazenda.resumo_mensal(con, hoje.strftime("%Y-%m"))
    resumo = banco.resumo_produtores(con)
    itens_mes = fechamento.calcular_mes(con, hoje.strftime("%Y-%m"))
    dolar = dolar_hoje() or banco.ultimo_cambio(con, "USD")

    st.markdown(visual.hero_html(NOME, FOTO_URL), unsafe_allow_html=True)
    b1, b2, _ = st.columns([1.2, 1.2, 2])
    b1.button("🤖 Perguntar à IA", type="primary", on_click=ir_para, args=(MODULOS[1],),
              use_container_width=True)
    b2.button("🥛 Lançar coleta", on_click=ir_para, args=(MODULOS[2],), use_container_width=True)

    st.markdown(visual.numeros_html([
        (str(len(resumo)), "produtores ativos"),
        (litros(mes["litros"]), "de leite no mês"),
        (brl(sum(i["total"] for i in itens_mes), 0), "a pagar no mês"),
        (brl(dolar, 2) if dolar else "—", "dólar hoje"),
    ]), unsafe_allow_html=True)

    quedas = producao.alertas_queda(con)
    if quedas:
        st.warning("📉 **Atenção:** " + ", ".join(
            f"{a['produtor']} (−{numero(a['queda_pct'], 0)}%)" for a in quedas[:3])
            + (" entregou" if len(quedas) == 1 else " entregaram")
            + " bem menos leite que a média da semana.")

    st.markdown("### Módulos")
    cartoes = [
        ("🤖", "Assistente IA", "Tire dúvidas sobre lavoura, pecuária, custos, crédito e importação.", MODULOS[1]),
        ("🥛", "Leite e produtores", "Coletas por frase, qualidade, pagamento, fechamento do mês e PDFs.", MODULOS[2]),
        ("🚜", "Fazenda e custos", "Custo por litro, alertas de produção e histórico de lançamentos.", MODULOS[3]),
        ("🌎", "Mercado e importação", "Dólar do dia, importar ou comprar local e dólar de empate.", MODULOS[4]),
    ]
    cols = st.columns(2)
    for i, (icone, titulo, texto, destino) in enumerate(cartoes):
        with cols[i % 2]:
            with st.container(border=True):
                st.markdown(visual.cartao_html(icone, titulo, texto), unsafe_allow_html=True)
                st.button("Abrir →", key=f"abrir-{i}", on_click=ir_para, args=(destino,))


# ---------------------------------------------------------------- Navegação
SUBTELAS = {
    MODULOS[0]: [("", tela_inicio)],
    MODULOS[1]: [("", tela_assistente)],
    MODULOS[2]: [("💬 Lançar", tela_lancar), ("💰 Pagamento", tela_pagamento),
                 ("📅 Fechamento", tela_fechamento), ("🧑‍🌾 Produtores", tela_produtores)],
    MODULOS[3]: [("🚜 Custos e alertas", tela_fazenda), ("🗂️ Histórico", tela_historico)],
    MODULOS[4]: [("🌎 Importar ou comprar local", tela_importacao), ("💵 Câmbio", tela_cambio)],
}

modulo = st.session_state.modulo
if modulo != MODULOS[0]:
    st.markdown(visual.titulo_modulo_html(modulo), unsafe_allow_html=True)
telas = SUBTELAS[modulo]
if len(telas) == 1:
    telas[0][1]()
else:
    for aba, (_, funcao) in zip(st.tabs([nome for nome, _ in telas]), telas):
        with aba:
            funcao()
