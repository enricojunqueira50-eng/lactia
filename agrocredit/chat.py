"""Chat no estilo Claude para a AgroCredit AI: conversas, anexos e respostas em tempo real.

- Cada conversa guarda título, mensagens e anexos lidos (só na sessão do navegador).
- Anexos: PDF, CSV, Excel e TXT viram texto e entram no contexto da pergunta.
- Com a chave da IA, a resposta vem do Claude (streaming). Sem chave, o "modo sem IA"
  responde com as regras de crédito e a base de temas do agro.
"""

from __future__ import annotations

import io
import re
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

from . import assistente

LIMITE_ANEXO = 12_000          # caracteres de cada anexo enviados à IA
TIPOS_ANEXO = ["pdf", "csv", "xlsx", "txt", "md"]

SUGESTOES = [
    ("💰", "Quero conseguir crédito", "O que preciso para conseguir crédito rural e como aumentar minhas chances?"),
    ("📊", "Analisar minhas finanças", "Essa fazenda suporta o financiamento pedido? Analise receita, custos e dívidas."),
    ("📈", "Consultar preços do mercado", "Como estão os preços do leite, soja, milho, boi e o dólar?"),
    ("✂️", "Reduzir meus custos", "Onde dá para reduzir custos e melhorar a margem desta fazenda?"),
    ("🧮", "Simular um financiamento", "Simule um financiamento de R$ 300 mil em 5 anos a 10% ao ano. A parcela cabe no caixa?"),
    ("🌱", "Dúvida do campo", "Como fazer a calagem do solo antes do plantio?"),
]


def saudacao(agora: datetime | None = None) -> str:
    h = (agora or datetime.now(ZoneInfo("America/Sao_Paulo"))).hour
    return "Bom dia" if 5 <= h < 12 else ("Boa tarde" if 12 <= h < 18 else "Boa noite")


def nova_conversa() -> dict:
    return {"id": uuid.uuid4().hex[:8], "titulo": "Nova conversa", "msgs": [],
            "criada": time.time()}


def titulo_de(texto: str, limite: int = 42) -> str:
    t = " ".join((texto or "").split())
    if not t:
        return "Nova conversa"
    return t if len(t) <= limite else t[: limite - 1].rstrip() + "…"


def extrair_anexo(nome: str, dados: bytes) -> str:
    """Texto de um arquivo enviado (PDF, CSV, Excel, TXT). Levanta ValueError se não ler."""
    ext = nome.lower().rsplit(".", 1)[-1] if "." in nome else ""
    if ext == "pdf":
        from pypdf import PdfReader
        leitor = PdfReader(io.BytesIO(dados))
        texto = "\n".join((pg.extract_text() or "") for pg in leitor.pages[:30])
    elif ext in ("csv", "xlsx"):
        import pandas as pd
        df = pd.read_csv(io.BytesIO(dados), sep=None, engine="python") if ext == "csv" \
            else pd.read_excel(io.BytesIO(dados))
        texto = f"Tabela com {len(df)} linhas e colunas {list(df.columns)}:\n" + df.head(200).to_csv(index=False)
    elif ext in ("txt", "md"):
        texto = dados.decode("utf-8", errors="replace")
    else:
        raise ValueError(f"Tipo de arquivo não suportado: .{ext}")
    texto = texto.strip()
    if not texto:
        raise ValueError("Não encontrei texto no arquivo (pode ser um PDF escaneado).")
    return texto[:LIMITE_ANEXO]


def conteudo_para_ia(msg: dict) -> str:
    """Mensagem do usuário com os anexos colados, no formato que vai para a IA."""
    partes = [msg["content"]]
    for a in msg.get("anexos", []):
        partes.append(f"\n\n[Anexo: {a['nome']}]\n{a['texto']}")
    return "".join(partes)


def historico_para_ia(msgs: list[dict]) -> list[dict]:
    return [{"role": m["role"], "content": conteudo_para_ia(m) if m["role"] == "user" else m["content"]}
            for m in msgs]


BROKER_TEXTO = """**Broker Agro: como funciona**

O broker é quem **conecta quem vende e quem compra** no agro (grãos, leite, boi, café, açúcar, fertilizantes)
e ganha uma **comissão combinada** por negócio fechado. Não precisa ter fazenda nem estoque.

**Passo a passo**
1. Ache o negócio: quem tem produto para vender e quem quer comprar (volume, região, preço).
2. Calcule: valor do lote, sua comissão, frete e quanto sobra para o produtor.
3. Confira o risco: o vendedor vai entregar? O comprador vai pagar? (o AgroScore ajuda aqui)
4. Feche por escrito: contrato, qualidade/classificação, frete, prazo, garantias (ex.: CPR), nota fiscal e a sua comissão.

👉 Na página **Broker Agro** do site você anota, do seu jeito, quem vende e quem compra; o sistema cruza
os dois, calcula sua comissão e seu ganho, e você escreve a sua proposta e manda pelo WhatsApp.
Nenhum ganho é garantido: depende dos negócios que você fechar."""


def _precos_texto(precos: dict) -> str:
    from .mercado import REFERENCIAS
    linhas = [f"- **{v['nome']}:** R$ {precos.get(k, v['preco']):.2f} {v['unidade'].replace('R$/', 'por ')} "
              f"({v['fonte']}, {v['data']})".replace(".", ",", 1) for k, v in REFERENCIAS.items()]
    return ("**Preços de referência usados na análise:**\n\n" + "\n".join(linhas)
            + "\n\nDólar e Selic ao vivo do Banco Central estão na barra de cotações e na página **Mercado agropecuário**.")


def resposta_offline(pergunta: str, prod, precos, analise, anexos: list[dict] | None = None) -> str:
    """Resposta sem IA: regras de crédito, depois a base de temas do campo."""
    q = assistente._norm(pergunta)
    if re.search(r"broker|corretag|corretor|intermedia", q):
        return BROKER_TEXTO
    if re.search(r"(preco|cotac|mercado)", q) and not re.search(r"cair|queda|caiu|baix", q):
        return _precos_texto(precos)
    base = (assistente.responder_offline(pergunta, prod, precos, analise) if prod else
            "No modo sem IA eu respondo sobre os temas do campo (solo, pasto, gado, sanidade, crédito rural...) "
            "e, com **Usar os números do produtor selecionado** ligado, sobre a análise de crédito. "
            "Para responder qualquer pergunta, a IA completa precisa estar ligada no site.")
    if "modo sem IA" not in base:
        resposta = base
    else:
        from . import fazenda
        achado = fazenda.responder(pergunta)
        if achado["titulo"]:
            resposta = f"{achado['resposta']}\n\n_📚 Tema: {achado['titulo']}_"
            if achado["parecidos"]:
                resposta += "\n\n_Veja também: " + " · ".join(achado["parecidos"]) + "_"
        else:
            resposta = base
    if anexos:
        nomes = ", ".join(a["nome"] for a in anexos)
        resposta += (f"\n\n📎 Recebi {nomes}. A leitura e o resumo de documentos precisam da IA ligada "
                     "(chave ANTHROPIC_API_KEY nos Secrets do site).")
    return resposta


def digitar(texto: str, pausa: float = 0.012):
    """Gera o texto aos poucos, para o modo sem IA ter o mesmo efeito de 'digitando'."""
    for palavra in texto.split(" "):
        yield palavra + " "
        time.sleep(pausa)


def exportar_markdown(conversa: dict) -> str:
    linhas = [f"# {conversa['titulo']}", ""]
    for m in conversa["msgs"]:
        quem = "Você" if m["role"] == "user" else "AgroCredit AI"
        linhas.append(f"**{quem}:**\n\n{m['content']}\n")
        for a in m.get("anexos", []):
            linhas.append(f"_(anexo: {a['nome']})_\n")
    return "\n".join(linhas)
