"""Assistente de IA da AgroCredit: conversa sobre crédito rural com os números do produtor.

- Com a chave ANTHROPIC_API_KEY (variável de ambiente ou Secrets do Streamlit), usa o Claude.
- Sem chave, responde em "modo sem IA" com regras para as perguntas mais comuns.
"""

from __future__ import annotations

import os
import re
import unicodedata

from . import financas, riscos
from .agroscore import sugestao
from .formato import brl, pct, vezes
from .produtores import PRODUTOS

MODELO_PADRAO = os.getenv("AGROCREDIT_MODELO", "claude-sonnet-5-5")
MAX_TOKENS = 1500
LIMITE_PERGUNTAS = 30

SISTEMA = """Você é a AgroCredit AI, assistente de inteligência de crédito rural para bancos, cooperativas,
fintechs e produtores no Brasil. Slogan: "Inteligência financeira para quem produz."

Como responder:
- Português do Brasil, direto e claro, como um analista de crédito rural experiente explicando para alguém do campo.
- Use os DADOS DO PRODUTOR abaixo quando a pergunta for sobre ele; mostre as contas principais (receita, geração de caixa,
  parcelas, DSCR) de forma curta.
- DSCR = geração de caixa / parcelas do ano; alvo 1,3. LTV = dívida / patrimônio.
- Você APOIA a análise: nunca diga que o crédito está aprovado ou negado. A decisão é do analista/comitê.
- Não use nem peça dados pessoais sensíveis (idade, sexo, cor, religião, saúde) para avaliar crédito.
- Preços de mercado são referências com data; diga isso quando usar.
- Para temas jurídicos, tributários ou regras específicas de linhas oficiais (Pronaf, Pronamp, Moderfrota, Plano Safra),
  explique o conceito e recomende confirmar as condições vigentes com a instituição.
- Responda QUALQUER pergunta do usuário, sobre qualquer assunto (agro e campo, finanças, gestão, tecnologia,
  dúvidas do dia a dia), como um assistente completo e útil; quando fizer sentido, conecte ao campo.
- Use linguagem simples, sem jargão: se usar um termo técnico (DSCR, LTV, VPL), explique em uma frase.
- Broker Agro (corretor do agro): quem conecta vendedor e comprador de grãos, leite, boi, café, açúcar ou
  fertilizantes, sem estoque e sem fazenda, e ganha comissão combinada. Ao falar disso, explique o passo a passo,
  os cuidados (contrato escrito, qualidade e classificação, frete, prazo de pagamento, garantias como CPR, nota
  fiscal, comissão por escrito, consulta de restrições) e cite a página Broker Agro do site. Nunca prometa ganhos.
- Bancos, cooperativas e financeiras: ajude analistas com enquadramento (Pronaf até R$ 500 mil de renda com CAF;
  Pronamp até R$ 3,5 milhões, 9% a.a.; custeio empresarial 12,5% a.a. no Plano Safra 2026/27), capacidade de
  pagamento, garantias (CPR, alienação fiduciária, hipoteca), teste de estresse da carteira e os impedimentos
  socioambientais do MCR 2-9 (CAR ativo, embargo do Ibama, PRODES, terras indígenas e UCs, lista suja do trabalho
  escravo). Indique a página Para bancos do site e lembre que taxas e normas mudam: confirmar na fonte oficial.
- Curral e gado: oriente manejo calmo, pesagens (ganho médio diário), calendário sanitário, reprodução (parto
  previsto ≈ cobertura + 283 dias) e GTA; indique a página Meu curral. Doses de remédios e vacinas: só bula e veterinário.
- Use markdown (títulos curtos, listas e tabelas) quando ajudar.
- Quando a mensagem trouxer [Anexo: ...], leia o conteúdo, resuma o que importa para crédito e aponte números,
  riscos e documentos faltantes.
"""


def montar_contexto(prod: dict | None, precos: dict, analise: dict | None = None) -> str:
    if not prod:
        return "Nenhum produtor selecionado."
    a = analise or {}
    ind = a.get("indicadores") or financas.indicadores(prod, precos)
    ped = prod.get("pedido") or {}
    linhas = [
        f"Produtor: {prod['nome']} - {prod.get('municipio', '')}/{prod.get('uf', '')} - {prod.get('atividade', '')}",
        "Produção: " + "; ".join(f"{PRODUTOS[i['produto']]['nome']} {i['volume_anual']:.0f} "
                                 f"{PRODUTOS[i['produto']]['unidade']}/ano (histórico {i.get('historico')})"
                                 for i in prod.get("producao", [])),
        "Preços de referência: " + ", ".join(f"{k} R$ {v}" for k, v in precos.items()),
        f"Receita anual: {brl(ind['receita'])}; geração de caixa: {brl(ind['geracao_caixa'])} "
        f"(margem {pct(ind['margem'])}); parcelas/ano: {brl(ind['servico_divida'])}; DSCR: {vezes(ind['dscr'])}",
        f"Dívida total: {brl(ind['divida_total'])}; patrimônio: {brl(ind['patrimonio'])}; LTV {pct(ind['ltv'])}",
        "Dívidas: " + "; ".join(f"{d['credor']} ({d['tipo']}) saldo {brl(d['saldo'])}, "
                                f"parcela anual {brl(d['parcela_anual'])}" for d in prod.get("dividas", [])),
        f"Pagamentos: {prod.get('pagamentos')}; proteção: {prod.get('protecao')}",
    ]
    if ped.get("valor"):
        linhas.append(f"Pedido: {brl(ped['valor'])} para {ped.get('finalidade')}, {ped['prazo_meses']} meses, "
                      f"{pct(ped['taxa_aa'], 1)} a.a., carência {ped.get('carencia_meses', 0)}, {ped.get('sistema')}")
    if a:
        linhas.append(f"AgroScore experimental: {a['score']}/1000 faixa {a['faixa']} ({a['faixa_nome']}); "
                      f"pilares {a['pilares']}; sugestão: {sugestao(a)[0]}")
        cap = a.get("pedido", {}).get("capacidade")
        if cap:
            linhas.append(f"Capacidade estimada: crédito até {brl(cap['credito_max'])}, "
                          f"parcela até {brl(cap['parcela_mensal_max'])}/mês")
    cen = riscos.cenarios(prod, precos)
    linhas.append("Cenários: " + "; ".join(f"{r.cenario}: DSCR {vezes(r.dscr)}" for r in cen.itertuples()))
    return "\n".join(linhas)


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t.lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def responder_offline(pergunta: str, prod: dict | None, precos: dict, analise: dict | None) -> str:
    q = _norm(pergunta)
    if not prod or not analise:
        return "Escolha um produtor na barra lateral para eu analisar os números dele."
    ind, ped = analise["indicadores"], analise["pedido"]
    cap = ped.get("capacidade", {})
    if re.search(r"suporta|aguenta|cabe|consegue pagar|capacidade|quanto (pode|posso|consegue)", q):
        txt = (f"**{prod['nome']}** gera cerca de **{brl(ind['geracao_caixa'])} por ano** de caixa e já paga "
               f"{brl(financas.servico_divida(prod))}/ano em parcelas.")
        if cap:
            txt += (f" Mantendo a cobertura da dívida em {vezes(financas.DSCR_ALVO)}, a capacidade estimada é de "
                    f"**até {brl(cap['credito_max'])}** (parcela de até {brl(cap['parcela_mensal_max'])}/mês).")
        if ped:
            txt += (f" Com o pedido atual, o DSCR fica em **{vezes(ped['dscr_depois'])}** — "
                    + ("cabe no caixa." if ped["cabe"] else "abaixo do alvo, então pede ajuste de valor, prazo ou carência."))
        return txt
    if re.search(r"score|nota|pontua|risco", q):
        fortes = "\n".join(f"- {m}" for m in analise["pontos_fortes"][:3])
        atencao = "\n".join(f"- {m}" for m in analise["pontos_de_atencao"][:3])
        return (f"AgroScore experimental: **{analise['score']}/1000 — faixa {analise['faixa']} "
                f"({analise['faixa_nome']})**.\n\nPontos fortes:\n{fortes or '- —'}\n\nPontos de atenção:\n{atencao or '- —'}")
    if re.search(r"preco|cair|queda|caiu|baixar", q):
        eq = riscos.preco_de_equilibrio(prod, precos)
        cen = riscos.cenarios(prod, precos)
        r = cen.iloc[1]
        return (f"Se os preços caírem 15%, a geração de caixa vai a **{brl(r.geracao_caixa)}** e o DSCR a "
                f"**{vezes(r.dscr)}**. O caixa (com o pedido) aguenta uma queda de até cerca de **{pct(max(eq * -1, 0))}** "
                "antes de faltar dinheiro para as parcelas.")
    if re.search(r"seca|chuva|clima", q):
        r = riscos.cenarios(prod, precos).iloc[2]
        return (f"Numa seca forte (pela região e proteções da fazenda), a receita iria a **{brl(r.receita)}** e o DSCR a "
                f"**{vezes(r.dscr)}**. {'Ainda paga as parcelas.' if r.paga_dividas else 'Não pagaria todas as parcelas.'}"
                " Seguro rural e irrigação reduzem esse risco.")
    if re.search(r"custo|margem|lucro", q):
        return (f"Receita de {brl(ind['receita'])}, custos de {brl(ind['insumos'] + ind['custo_fixo'])} e retirada de "
                f"{brl(ind['retirada'])}: sobram **{brl(ind['geracao_caixa'])}** por ano (margem de {pct(ind['margem'])}).")
    if re.search(r"divida|endivid|deve", q):
        lst = "\n".join(f"- {d['credor']} ({d['tipo']}): saldo {brl(d['saldo'])}, {brl(d['parcela_anual'])}/ano"
                        for d in prod.get("dividas", []))
        return (f"Dívida total de **{brl(ind['divida_total'])}** ({pct(ind['ltv'])} do patrimônio):\n{lst}")
    return ("No modo sem IA eu respondo sobre: **capacidade de pagamento**, **AgroScore**, **queda de preço**, "
            "**seca**, **custos e margem** e **dívidas** do produtor selecionado. "
            "Para perguntas livres, ative a IA (veja AGROCREDIT.md).")


def chave_api(segredos=None) -> str | None:
    chave = os.getenv("ANTHROPIC_API_KEY")
    if not chave and segredos is not None:
        try:
            chave = segredos.get("ANTHROPIC_API_KEY")
        except Exception:
            chave = None
    if not chave or "COLE-SUA-CHAVE" in chave:
        return None
    return chave


def responder_ia(historico: list[dict], contexto: str, chave: str, modelo: str = MODELO_PADRAO, cliente=None,
                 sistema_base: str | None = None):
    """Gera a resposta do Claude aos poucos (streaming). `sistema_base` troca a personalidade (ex.: consultor do campo)."""
    if cliente is None:
        import anthropic
        cliente = anthropic.Anthropic(api_key=chave)
    sistema = (sistema_base or SISTEMA) + ("\n\nDADOS DO PRODUTOR (atualizados agora):\n" + contexto if contexto else "")
    mensagens = [{"role": m["role"], "content": m["content"]} for m in historico[-20:]]
    with cliente.messages.stream(model=modelo, max_tokens=MAX_TOKENS, system=sistema,
                                 messages=mensagens) as stream:
        for texto in stream.text_stream:
            yield texto
