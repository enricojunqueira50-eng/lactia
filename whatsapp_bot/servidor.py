"""Servidor do bot de WhatsApp da AgroCredit AI (API oficial do WhatsApp Cloud, da Meta).

Como funciona:
  1. O produtor manda mensagem para o número da AgroCredit no WhatsApp.
  2. A Meta chama este servidor (webhook POST /webhook) com a mensagem.
  3. O servidor usa agrocredit.whatsapp.responder() e devolve a resposta pela API da Meta.

Rodar no computador (para testar):
    pip install -r whatsapp_bot/requirements.txt
    uvicorn whatsapp_bot.servidor:app --port 8000
Passo a passo completo (conta na Meta, token, hospedagem): veja WHATSAPP.md.

Variáveis de ambiente (NUNCA coloque os valores no código ou no GitHub):
    WHATSAPP_TOKEN          token de acesso da Meta
    WHATSAPP_PHONE_ID       "Phone number ID" do número do bot
    WHATSAPP_VERIFY_TOKEN   uma senha que você inventa e repete no painel da Meta
    WHATSAPP_APP_SECRET     "App secret" do app na Meta (confere a assinatura das mensagens)
    WHATSAPP_API_VERSAO     versão da Graph API mostrada no painel da Meta (ex.: v21.0)
    AGROCREDIT_TELEFONES    JSON ligando telefone ao produtor, ex.: {"5565999990000": "P001"}
    AGROCREDIT_DEMO=1       telefones não cadastrados usam o produtor de demonstração P001
    ANTHROPIC_API_KEY       (opcional) para responder perguntas livres com IA
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys

import requests
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agrocredit import assistente, mercado, whatsapp  # noqa: E402
from agrocredit.produtores import Carteira  # noqa: E402

app = FastAPI(title="AgroCredit AI - WhatsApp")
carteira = Carteira()
SESSOES: dict[str, dict] = {}   # em produção, guarde num banco de dados (ex.: Supabase)


def _cfg(nome: str, padrao: str = "") -> str:
    return os.getenv(nome, padrao)


def produtor_do_telefone(telefone: str) -> dict | None:
    try:
        mapa = json.loads(_cfg("AGROCREDIT_TELEFONES", "{}"))
    except ValueError:
        mapa = {}
    pid = mapa.get(telefone) or ("P001" if _cfg("AGROCREDIT_DEMO") == "1" else None)
    return carteira.buscar(pid) if pid else None


def assinatura_valida(corpo: bytes, cabecalho: str | None) -> bool:
    segredo = _cfg("WHATSAPP_APP_SECRET")
    if not segredo:
        return True  # sem segredo configurado (modo de teste local)
    if not cabecalho or not cabecalho.startswith("sha256="):
        return False
    esperado = hmac.new(segredo.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecalho.split("=", 1)[1])


def enviar_texto(para: str, texto: str) -> None:
    versao = _cfg("WHATSAPP_API_VERSAO", "v21.0")
    url = f"https://graph.facebook.com/{versao}/{_cfg('WHATSAPP_PHONE_ID')}/messages"
    requests.post(url, timeout=15,
                  headers={"Authorization": f"Bearer {_cfg('WHATSAPP_TOKEN')}"},
                  json={"messaging_product": "whatsapp", "to": para, "type": "text",
                        "text": {"body": texto[:4000]}})


def _ia_para(produtor):
    chave = assistente.chave_api()
    if not chave:
        return None
    precos = mercado.precos()

    def perguntar(pergunta: str) -> str:
        from agrocredit import agroscore
        analise = agroscore.calcular(produtor, precos) if produtor else None
        ctx = assistente.montar_contexto(produtor, precos, analise)
        historico = [{"role": "user", "content": pergunta + "\n(Responda curto, no estilo WhatsApp.)"}]
        return "".join(assistente.responder_ia(historico, ctx, chave))
    return perguntar


def tratar_mensagem(msg: dict) -> tuple[str, str] | None:
    """Recebe uma mensagem no formato da Meta e devolve (telefone, resposta)."""
    telefone = msg.get("from")
    if not telefone:
        return None
    sessao = SESSOES.setdefault(telefone, whatsapp.nova_sessao())
    produtor = produtor_do_telefone(telefone)
    tipo = msg.get("type")
    if tipo == "text":
        texto = msg.get("text", {}).get("body", "")
        resposta = whatsapp.responder(texto, sessao, produtor, mercado.precos(), ia=_ia_para(produtor))
    else:
        resposta = whatsapp.responder_midia(tipo)
    return telefone, resposta


@app.get("/webhook")
def verificar(request: Request):
    """A Meta chama este endereço uma vez para confirmar que o webhook é seu."""
    p = request.query_params
    if p.get("hub.mode") == "subscribe" and p.get("hub.verify_token") == _cfg("WHATSAPP_VERIFY_TOKEN"):
        return PlainTextResponse(p.get("hub.challenge", ""))
    raise HTTPException(status_code=403, detail="Token de verificação inválido")


@app.post("/webhook")
async def receber(request: Request):
    corpo = await request.body()
    if not assinatura_valida(corpo, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401, detail="Assinatura inválida")
    dados = json.loads(corpo or b"{}")
    for entrada in dados.get("entry", []):
        for mudanca in entrada.get("changes", []):
            for msg in mudanca.get("value", {}).get("messages", []):
                resultado = tratar_mensagem(msg)
                if resultado and _cfg("WHATSAPP_TOKEN"):
                    enviar_texto(*resultado)
    return {"ok": True}


@app.get("/")
def saude():
    return {"servico": "AgroCredit AI - WhatsApp", "status": "no ar"}
