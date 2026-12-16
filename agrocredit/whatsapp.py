"""Atendimento pelo WhatsApp: a "cabeça" do bot (sem depender do WhatsApp em si).

A mesma função `responder()` é usada:
  - no simulador de conversa dentro do site (aba WhatsApp), e
  - no servidor real (whatsapp_bot/servidor.py), ligado à API oficial do WhatsApp (Meta).

O que o produtor pode mandar:
  "menu" / "oi"                      -> lista de opções
  "score"                            -> AgroScore e pontos de atenção
  "quanto posso financiar?"          -> capacidade de pagamento
  "simular 300 mil 5 anos 10%"       -> parcela estimada e se cabe no caixa
  "mercado" / "preço do leite"       -> preços de referência
  "dívidas" / "vencimentos"          -> parcelas da fazenda
  "gastei 15 mil com ração"          -> pede confirmação e registra a despesa
  "atendente"                        -> encaminha para uma pessoa
Qualquer outra pergunta vai para a IA (se houver chave) ou recebe o menu.
"""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime

from . import agroscore, financas, mercado, simulador
from .formato import brl, numero, pct, vezes

MENU = ("🌱 *AgroCredit AI* — Inteligência financeira para quem produz.\n\n"
        "Me mande uma destas mensagens:\n"
        "1️⃣ *score* — sua avaliação de risco\n"
        "2️⃣ *quanto posso financiar?*\n"
        "3️⃣ *simular 300 mil 5 anos 10%*\n"
        "4️⃣ *mercado* — preços do leite, soja, milho e boi\n"
        "5️⃣ *dívidas* — suas parcelas\n"
        "6️⃣ *gastei 15 mil com ração* — registrar despesa\n"
        "7️⃣ *atendente* — falar com uma pessoa\n\n"
        "Pode escrever do seu jeito, ou mandar áudio e documentos. 😉")

CATEGORIAS = {"racao": "Ração", "ração": "Ração", "adubo": "Adubo e fertilizante", "fertiliz": "Adubo e fertilizante",
              "semente": "Sementes", "diesel": "Combustível", "combust": "Combustível", "vacina": "Sanidade",
              "remedio": "Sanidade", "veterin": "Sanidade", "salario": "Mão de obra", "funcionar": "Mão de obra",
              "energia": "Energia", "luz": "Energia", "manuten": "Manutenção", "peca": "Manutenção",
              "defensiv": "Defensivos", "silagem": "Silagem e volumoso"}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", (t or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c)).strip()


def ler_valor(texto: str) -> float | None:
    """'300 mil' -> 300000; '1,5 milhão' -> 1500000; 'R$ 15.000,00' -> 15000; '15k' -> 15000."""
    t = _norm(texto)
    m = re.search(r"(\d[\d.]*(?:,\d+)?)\s*(milhoes|milhao|mi\b|mil\b|k\b)?", t.replace("r$", ""))
    if not m:
        return None
    num, mult = m.group(1), m.group(2)
    if "," in num:
        num = num.replace(".", "").replace(",", ".")
    elif num.count(".") >= 1 and len(num.split(".")[-1]) == 3:
        num = num.replace(".", "")
    try:
        v = float(num)
    except ValueError:
        return None
    if mult in ("mil", "k"):
        v *= 1_000
    elif mult in ("milhao", "milhoes", "mi"):
        v *= 1_000_000
    return v


def ler_simulacao(texto: str) -> dict | None:
    t = _norm(texto)
    valor = ler_valor(t)
    if not valor:
        return None
    anos = re.search(r"(\d+)\s*anos?", t)
    meses = re.search(r"(\d+)\s*(meses|mes|x)\b", t)
    taxa = re.search(r"(\d+(?:[.,]\d+)?)\s*%", t)
    prazo = int(anos.group(1)) * 12 if anos else (int(meses.group(1)) if meses else 60)
    taxa_aa = float(taxa.group(1).replace(",", ".")) / 100 if taxa else 0.10
    return {"valor": valor, "prazo_meses": prazo, "taxa_aa": taxa_aa}


def nova_sessao(produtor_id: str | None = None) -> dict:
    return {"produtor_id": produtor_id, "pendente": None, "lancamentos": [], "humano": False}


def responder(texto: str, sessao: dict, produtor: dict | None, precos: dict | None = None,
              ia=None) -> str:
    """Resposta do bot. `ia` (opcional) é uma função pergunta->texto para perguntas livres."""
    precos = precos or mercado.precos()
    t = _norm(texto)
    nome = produtor["nome"] if produtor else "produtor"

    # Confirmação de despesa pendente
    if sessao.get("pendente"):
        pend = sessao["pendente"]
        if t in ("sim", "s", "confirmo", "isso", "ok", "pode"):
            pend["registrado_em"] = datetime.now().strftime("%d/%m/%Y %H:%M")
            sessao["lancamentos"].append(pend)
            sessao["pendente"] = None
            total = sum(x["valor"] for x in sessao["lancamentos"])
            return (f"✅ Registrado: {brl(pend['valor'])} em *{pend['categoria']}*.\n"
                    f"Despesas lançadas por aqui: {brl(total)}.")
        if t in ("nao", "n", "cancelar", "cancela"):
            sessao["pendente"] = None
            return "Tudo bem, não registrei. Se quiser, mande de novo com o valor certo."

    if not t or t in ("oi", "ola", "menu", "ajuda", "bom dia", "boa tarde", "boa noite", "inicio", "comecar"):
        return f"Olá, {nome}! " + MENU

    if re.search(r"atendente|humano|pessoa|gerente|falar com alguem", t):
        sessao["humano"] = True
        return ("👤 Certo! Encaminhei sua conversa para um especialista da AgroCredit. "
                "Ele responde aqui mesmo, em horário comercial.")

    if re.search(r"\b(gastei|paguei|comprei|despesa)\b", t):
        valor = ler_valor(t)
        if not valor:
            return "Quanto foi? Ex.: *gastei 15 mil com ração*."
        cat = next((v for k, v in CATEGORIAS.items() if k in t), "Outras despesas")
        sessao["pendente"] = {"valor": valor, "categoria": cat, "texto": texto}
        return f"📝 Entendi: despesa de *{brl(valor)}* com *{cat}*. Confirma? Responda *sim* ou *não*."

    if re.search(r"mercado|preco|cotac|dolar|arroba", t):
        ref = mercado.REFERENCIAS
        linhas = [f"• {v['nome']}: R$ {numero(precos[k], 2)} ({v['unidade'].replace('R$/', 'por ')}, {v['data']})"
                  for k, v in ref.items()]
        return "📈 *Preços de referência*\n" + "\n".join(linhas) + "\n_Fontes: Cepea/Esalq. Confira antes de negociar._"

    if not produtor:
        return "Ainda não encontrei seu cadastro. Digite *atendente* para falar com a equipe."

    if re.search(r"simul|financiar \d|emprestimo de|parcela de", t) and ler_valor(t):
        s = ler_simulacao(t)
        p = simulador.parcela_price(s["valor"], s["taxa_aa"], s["prazo_meses"])
        ind = financas.indicadores(produtor, precos, parcela_extra_anual=p * 12)
        ok = ind["dscr"] >= financas.DSCR_ALVO
        return (f"🧮 *Simulação* (tabela Price)\nValor: {brl(s['valor'])}\nPrazo: {s['prazo_meses']} meses\n"
                f"Juros: {pct(s['taxa_aa'], 1)} ao ano\nParcela: *{brl(p, 2)}/mês*\n"
                f"Total pago: {brl(p * s['prazo_meses'])}\n\n"
                + (f"✅ Pelo seu caixa, a parcela cabe (cobertura {vezes(ind['dscr'])})."
                   if ok else f"⚠️ A parcela aperta seu caixa (cobertura {vezes(ind['dscr'])}). "
                              "Vale pensar em prazo maior ou valor menor.")
                + "\n_Estimativa sem tarifas, IOF ou seguros. A aprovação é da instituição._")

    if re.search(r"quanto (posso|consigo|da para|da pra)|capacidade|suporta|aguenta", t):
        ped = produtor.get("pedido") or {}
        cap = financas.capacidade_pagamento(produtor, precos, ped.get("taxa_aa", 0.10), ped.get("prazo_meses", 60))
        return (f"💰 Pelo caixa da {nome}, a parcela nova pode ir até *{brl(cap['parcela_mensal_max'])}/mês*.\n"
                f"Isso permite financiar até *{brl(cap['credito_max'])}* em {ped.get('prazo_meses', 60)} meses "
                f"a {pct(ped.get('taxa_aa', 0.10), 1)} ao ano.\n_Estimativa: a decisão final é da instituição._")

    if re.search(r"score|nota|risco|avaliacao", t):
        a = agroscore.calcular(produtor, precos)
        atencao = "\n".join(f"• {m}" for m in a["pontos_de_atencao"][:2]) or "• Nenhum ponto crítico."
        return (f"📊 *AgroScore: {a['score']}/1000* — faixa {a['faixa']} ({a['faixa_nome']})\n\n"
                f"Pontos de atenção:\n{atencao}\n_Pontuação experimental de apoio à análise._")

    if re.search(r"divida|vencimento|parcela|devo", t):
        lst = "\n".join(f"• {d['credor']}: {brl(d['parcela_anual'])}/ano (saldo {brl(d['saldo'])})"
                        for d in produtor.get("dividas", [])) or "• Nenhuma dívida cadastrada."
        return f"📅 *Suas parcelas*\n{lst}"

    if ia is not None:
        try:
            return ia(texto)
        except Exception:
            pass
    return "Não entendi bem. 🤔\n\n" + MENU


def responder_midia(tipo: str) -> str:
    """Resposta para áudio, imagem ou documento recebidos."""
    if tipo == "audio":
        return ("🎙️ Recebi seu áudio! A transcrição automática entra na próxima versão; "
                "por enquanto, pode escrever a mensagem? Ex.: *gastei 15 mil com ração*.")
    if tipo in ("document", "image"):
        return ("📄 Recebi seu arquivo e guardei para o analista. "
                "A leitura automática de notas e extratos entra na próxima versão.")
    return "Recebi sua mensagem. Digite *menu* para ver as opções."
