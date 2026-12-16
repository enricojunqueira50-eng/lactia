"""Assistente de chat do LactIA: responde perguntas de importação e fazenda.

Funciona de dois jeitos:

1. COM IA (Claude, da Anthropic): se existir a chave ANTHROPIC_API_KEY
   (variável de ambiente ou .streamlit/secrets.toml), responde qualquer
   pergunta em linguagem natural, usando os dados do LactIA como contexto.
2. SEM IA (modo offline, grátis): responde as perguntas mais comuns
   (dólar, importar compensa, custo por litro, pagamento, quedas de produção)
   com regras simples e os próprios cálculos do sistema.

NUNCA escreva a chave da API dentro do código. Veja ASSISTENTE.md.
"""

from __future__ import annotations

import os
import sqlite3
import unicodedata
from datetime import date

from . import banco, fazenda, producao
from .formato import brl, litros, numero
from .importacao import ParametrosImportacao, cambio_de_empate, comparar
from .pagamento import pagamento_produtor

MODELO_PADRAO = os.getenv("LACTIA_MODELO", "claude-sonnet-5-5")
MAX_TOKENS = 1024
LIMITE_PERGUNTAS = 30   # por sessão, para não gastar créditos à toa no site público

SISTEMA = """Você é o assistente do LactIA, um sistema de gestão para fazendas de leite e laticínios no Brasil.
Responda em português do Brasil, de forma clara, curta e prática, como um consultor do agro conversando com um produtor ou gestor de laticínio.

Você ajuda com:
- Importação de lácteos (leite em pó, queijos, soro): câmbio, frete, impostos (II, IPI, PIS, COFINS, ICMS), Mercosul, documentos e quando importar compensa.
- Gestão da fazenda leiteira: custo por litro, produção, qualidade do leite (gordura, proteína, CCS, CBT), pagamento por qualidade, alimentação, manejo e sanidade do rebanho.
- Uso do próprio LactIA: como lançar frases, fechar o mês, gerar PDFs, ler os alertas.

Regras:
- Use os DADOS DO LACTIA abaixo quando a pergunta for sobre os números do usuário. Cite os valores.
- Impostos e regras de importação mudam: dê a ideia geral e recomende confirmar com despachante aduaneiro ou contador antes de decidir.
- Em saúde animal, dê orientações gerais e recomende o veterinário para diagnóstico e remédios.
- Se não souber ou não tiver o dado, diga isso. Não invente números.
"""


# ----------------------------------------------------------------- contexto

def montar_contexto(con: sqlite3.Connection, dolar: float | None = None,
                    preco_local: float = 2.50, hoje: date | None = None) -> str:
    """Resumo dos dados atuais do LactIA, enviado junto com cada pergunta."""
    hoje = hoje or date.today()
    linhas = [f"Data de hoje: {hoje:%d/%m/%Y}"]

    resumo = banco.resumo_produtores(con)
    if resumo:
        total = sum(pagamento_produtor(r["litros"], r)["total"] for r in resumo)
        linhas.append(f"Produtores com coletas: {len(resumo)}; leite total registrado: "
                      f"{litros(sum(r['litros'] for r in resumo))}; total a pagar (acumulado): {brl(total)}.")
        top = ", ".join(f"{r['produtor']} ({litros(r['litros'])})" for r in resumo[:5])
        linhas.append(f"Maiores produtores: {top}.")
    else:
        linhas.append("Ainda não há coletas lançadas.")

    mes = fazenda.resumo_mensal(con, hoje.strftime("%Y-%m"))
    if mes.get("custo_por_litro") is not None:
        linhas.append(f"Mês atual: despesas {brl(mes['despesas'])}, leite {litros(mes['litros'])}, "
                      f"custo por litro {brl(mes['custo_por_litro'], 4)}.")

    quedas = producao.alertas_queda(con, hoje=hoje)
    if quedas:
        linhas.append("Alertas de queda de produção: " + "; ".join(
            f"{a['produtor']} entregou {litros(a['litros'])}, {numero(a['queda_pct'], 0)}% abaixo da média"
            for a in quedas[:5]) + ".")

    if dolar:
        p = ParametrosImportacao(cambio=dolar)
        c = comparar(p, preco_local)
        linhas.append(
            f"Dólar usado: {brl(dolar, 4)}. Leite em pó importado (exemplo, impostos simplificados): "
            f"{brl(c['importado_litro'], 3)} por litro equivalente; leite local: {brl(preco_local, 2)}/L; "
            f"decisão: {c['decisao']}; dólar de empate: {brl(cambio_de_empate(p, preco_local))}.")
    return "\n".join(linhas)


# ----------------------------------------------------------------- modo offline

def _sem_acento(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def responder_offline(pergunta: str, con: sqlite3.Connection, dolar: float | None = None,
                      preco_local: float = 2.50, hoje: date | None = None) -> str:
    """Respostas por regras, sem IA. Cobre as perguntas mais comuns."""
    hoje = hoje or date.today()
    q = _sem_acento(pergunta)

    if any(p in q for p in ("importar", "importacao", "importa", "compensa", "leite em po")):
        if not dolar:
            return "Não consegui a cotação do dólar agora. Lance uma no painel (ex.: `dolar 5,80`)."
        p = ParametrosImportacao(cambio=dolar)
        c = comparar(p, preco_local)
        empate = cambio_de_empate(p, preco_local)
        return (f"Com o dólar a **{brl(dolar, 4)}**, o leite em pó importado sai por "
                f"**{brl(c['importado_litro'], 3)}** por litro equivalente, contra **{brl(preco_local)}** "
                f"do leite local. Resultado: **{c['decisao']}**.\n\n"
                f"Importar só passa a compensar com o dólar abaixo de **{brl(empate)}**.\n\n"
                "_Impostos simplificados: confirme com um despachante antes de decidir._")

    if any(p in q for p in ("dolar", "cambio", "cotacao")):
        if dolar:
            return f"O dólar está em **{brl(dolar, 4)}** (Banco Central ou último valor lançado)."
        return "Não consegui a cotação agora. Veja a aba **Câmbio** ou lance `dolar 5,80`."

    if "custo" in q:
        r = fazenda.resumo_mensal(con, hoje.strftime("%Y-%m"))
        if r.get("custo_por_litro") is None:
            return "Ainda não há entregas neste mês para calcular o custo por litro."
        return (f"Neste mês: despesas de **{brl(r['despesas'])}** para **{litros(r['litros'])}** de leite, "
                f"um custo de **{brl(r['custo_por_litro'], 4)} por litro**.")

    if any(p in q for p in ("pagar", "pagamento", "recebe", "preco do leite")):
        resumo = banco.resumo_produtores(con)
        if not resumo:
            return "Ainda não há coletas lançadas para calcular pagamentos."
        itens = [(r["produtor"], pagamento_produtor(r["litros"], r)) for r in resumo]
        total = sum(pg["total"] for _, pg in itens)
        top = "\n".join(f"- {n}: {brl(pg['preco_final'], 4)}/L → **{brl(pg['total'])}**" for n, pg in itens[:5])
        return f"Total a pagar (acumulado): **{brl(total)}**.\n\n{top}"

    if any(p in q for p in ("queda", "caiu", "produc", "alerta")):
        quedas = producao.alertas_queda(con, hoje=hoje)
        if not quedas:
            return "Nenhum produtor com queda acima de 20% na última entrega. 👍"
        return "Produtores com queda de produção:\n\n" + "\n".join(
            f"- **{a['produtor']}**: {litros(a['litros'])} em {a['data']}, "
            f"{numero(a['queda_pct'], 0)}% abaixo da média ({litros(a['media'])})" for a in quedas)

    return ("No modo sem IA eu respondo perguntas como:\n\n"
            "- *Importar leite em pó compensa?*\n- *Quanto está o dólar?*\n"
            "- *Qual o custo por litro este mês?*\n- *Quanto vou pagar aos produtores?*\n"
            "- *Algum produtor teve queda de produção?*\n\n"
            "Para perguntas livres, ative a IA (veja **ASSISTENTE.md**).")


# ----------------------------------------------------------------- modo IA

def chave_api(segredos=None) -> str | None:
    """Procura a chave na variável de ambiente ou nos secrets do Streamlit."""
    chave = os.getenv("ANTHROPIC_API_KEY")
    if not chave and segredos is not None:
        try:
            chave = segredos.get("ANTHROPIC_API_KEY")
        except Exception:
            chave = None
    if not chave or "COLE-SUA-CHAVE" in chave:  # ignora o texto do arquivo de exemplo
        return None
    return chave


def responder_ia(historico: list[dict], contexto: str, chave: str,
                 modelo: str = MODELO_PADRAO, cliente=None):
    """Gera a resposta do Claude aos poucos (streaming). `historico` usa o formato
    [{"role": "user"|"assistant", "content": "..."}]. Devolve um gerador de textos."""
    if cliente is None:
        import anthropic  # importado só aqui: o modo offline não precisa da biblioteca
        cliente = anthropic.Anthropic(api_key=chave)
    sistema = SISTEMA + "\n\nDADOS DO LACTIA (atualizados agora):\n" + contexto
    mensagens = [{"role": m["role"], "content": m["content"]} for m in historico[-20:]]
    with cliente.messages.stream(model=modelo, max_tokens=MAX_TOKENS,
                                 system=sistema, messages=mensagens) as stream:
        for texto in stream.text_stream:
            yield texto
