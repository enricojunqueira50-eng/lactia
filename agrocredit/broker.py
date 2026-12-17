"""Broker Agro: a mesa de negócios da AgroCredit AI.

Ideia: o broker (corretor) conecta quem vende e quem compra no agro - grãos, leite, boi,
café, açúcar, fertilizantes - sem comprar fazenda e sem manter estoque. Ganha uma comissão
combinada por negócio fechado.

O que a AgroCredit acrescenta a isso é o que nenhum corretor tem na mão: o RISCO de cada
lado. Cada oferta vem com o AgroScore do produtor (vai entregar?), e cada negócio passa por
um checklist de "negócio seguro" antes de virar proposta.

Compradores da demonstração são FICTÍCIOS. Preços ofertados na demonstração são calculados
a partir do preço de referência (Cepea/Esalq) só para mostrar o funcionamento.
"""

from __future__ import annotations

from urllib.parse import quote

from . import agroscore
from .formato import brl, numero
from .produtores import SAZONALIDADE

MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]

# Produtos que o broker pode negociar. Os 4 primeiros têm preço de referência no sistema;
# os demais o usuário informa o preço combinado.
PRODUTOS_BROKER = {
    "soja": {"nome": "Soja", "unidade": "sc", "unidade_longa": "sacas de 60 kg"},
    "milho": {"nome": "Milho", "unidade": "sc", "unidade_longa": "sacas de 60 kg"},
    "leite": {"nome": "Leite", "unidade": "L", "unidade_longa": "litros"},
    "boi": {"nome": "Boi gordo", "unidade": "@", "unidade_longa": "arrobas"},
    "cafe": {"nome": "Café", "unidade": "sc", "unidade_longa": "sacas de 60 kg"},
    "acucar": {"nome": "Açúcar", "unidade": "sc", "unidade_longa": "sacas de 50 kg"},
    "fertilizante": {"nome": "Fertilizantes", "unidade": "t", "unidade_longa": "toneladas"},
}

REGIOES = {
    "Norte": {"AC", "AP", "AM", "PA", "RO", "RR", "TO"},
    "Nordeste": {"AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"},
    "Centro-Oeste": {"DF", "GO", "MT", "MS"},
    "Sudeste": {"ES", "MG", "RJ", "SP"},
    "Sul": {"PR", "RS", "SC"},
}

# Compradores fictícios da demonstração (premio = quanto pagam acima/abaixo da referência).
COMPRADORES_DEMO = [
    {"id": "C01", "nome": "Trading Cerrado Grãos", "uf": "GO", "produto": "soja", "volume": 60_000,
     "premio": 0.012, "prazo_pagamento_dias": 30, "tipo": "Trading"},
    {"id": "C02", "nome": "Cooperativa Sul Grãos", "uf": "PR", "produto": "milho", "volume": 40_000,
     "premio": 0.005, "prazo_pagamento_dias": 15, "tipo": "Cooperativa"},
    {"id": "C03", "nome": "Laticínio Serra Leite", "uf": "MG", "produto": "leite", "volume": 3_000_000,
     "premio": 0.02, "prazo_pagamento_dias": 30, "tipo": "Laticínio"},
    {"id": "C04", "nome": "Frigorífico Vale do Boi", "uf": "MT", "produto": "boi", "volume": 15_000,
     "premio": -0.005, "prazo_pagamento_dias": 7, "tipo": "Frigorífico"},
    {"id": "C05", "nome": "Laticínio Planalto Sul", "uf": "SC", "produto": "leite", "volume": 1_200_000,
     "premio": 0.01, "prazo_pagamento_dias": 45, "tipo": "Laticínio"},
    {"id": "C06", "nome": "Exportadora Porto Grãos", "uf": "MT", "produto": "milho", "volume": 120_000,
     "premio": 0.0, "prazo_pagamento_dias": 30, "tipo": "Exportadora"},
]

CHECKLIST = [
    ("contrato", "Contrato de compra e venda por escrito (volume, preço, prazo e multa)"),
    ("qualidade", "Qualidade e classificação combinadas (umidade, impurezas, padrão do produto)"),
    ("frete", "Frete definido: quem paga e onde entrega (na fazenda ou no destino)"),
    ("pagamento", "Prazo e forma de pagamento acertados"),
    ("garantia", "Garantia para o caso de não entregar ou não pagar (ex.: CPR, aval, seguro)"),
    ("documentos", "Nota fiscal do produtor e documentos em dia"),
    ("comissao", "Sua comissão de broker combinada por escrito com quem vai pagar"),
    ("restricao", "Consulta de restrições do comprador e do vendedor"),
]


def regiao(uf: str) -> str | None:
    uf = (uf or "").upper()
    return next((r for r, ufs in REGIOES.items() if uf in ufs), None)


def janela_de_venda(produto: str) -> str:
    """Meses em que o produto costuma estar disponível (pela sazonalidade da produção)."""
    saz = SAZONALIDADE.get(produto)
    if not saz:
        return "o ano todo"
    if min(saz) > 0 and max(saz) / max(min(saz), 1e-9) < 1.6:
        return "o ano todo"
    picos = [i for i, v in enumerate(saz) if v >= max(saz) * 0.5]
    if not picos or len(picos) == 12:
        return "o ano todo"
    return f"{MESES[picos[0]]} a {MESES[picos[-1]]}"


def ofertas_da_carteira(produtores: list[dict], precos: dict) -> list[dict]:
    """Cada produto produzido vira uma oferta de venda, com o risco do vendedor."""
    ofertas = []
    for p in produtores:
        a = agroscore.calcular(p, precos)
        for item in p.get("producao", []):
            prod, vol = item["produto"], item.get("volume_anual", 0)
            if vol <= 0 or prod not in precos:
                continue
            ofertas.append({
                "produtor_id": p["id"], "vendedor": p["nome"], "uf": p.get("uf", ""), "produto": prod,
                "volume": vol, "preco_ref": precos[prod], "valor_ref": vol * precos[prod],
                "agroscore": a["score"], "faixa": a["faixa"], "janela": janela_de_venda(prod),
                "restricao": bool(p.get("pagamentos", {}).get("restricao")),
            })
    return ofertas


def nota_match(oferta: dict, comprador: dict) -> dict:
    """Nota de 0 a 100 para o encaixe oferta x comprador, com os motivos."""
    if oferta["produto"] != comprador["produto"]:
        return {"nota": 0, "motivos": ["produtos diferentes"]}
    motivos = []
    cobertura = min(oferta["volume"], comprador["volume"]) / comprador["volume"]
    p_volume = 30 * cobertura
    motivos.append(f"cobre {cobertura * 100:.0f}% do volume que o comprador quer".replace(".", ","))
    if oferta["uf"].upper() == comprador["uf"].upper():
        p_regiao, txt = 25, "mesmo estado (frete menor)"
    elif regiao(oferta["uf"]) and regiao(oferta["uf"]) == regiao(comprador["uf"]):
        p_regiao, txt = 18, "mesma região"
    else:
        p_regiao, txt = 6, "regiões diferentes (frete maior)"
    motivos.append(txt)
    p_preco = max(0.0, min(20.0, 10 + comprador["premio"] * 500))
    motivos.append("paga acima da referência" if comprador["premio"] > 0 else
                   ("paga a referência" if comprador["premio"] == 0 else "paga abaixo da referência"))
    p_risco = {"A": 25, "B": 20, "C": 13, "D": 6, "E": 0}.get(oferta["faixa"], 10)
    motivos.append(f"vendedor faixa {oferta['faixa']} no AgroScore")
    nota = p_volume + p_regiao + p_preco + p_risco
    if oferta.get("restricao"):
        nota *= 0.5
        motivos.append("⚠️ vendedor com restrição ativa")
    return {"nota": round(min(nota, 100)), "motivos": motivos}


def oportunidades(ofertas: list[dict], compradores: list[dict], minimo: int = 1) -> list[dict]:
    """Todos os pares possíveis, do melhor para o pior."""
    saida = []
    for o in ofertas:
        for c in compradores:
            m = nota_match(o, c)
            if m["nota"] < minimo:
                continue
            volume = min(o["volume"], c["volume"])
            preco = o["preco_ref"] * (1 + c["premio"])
            saida.append({**m, "oferta": o, "comprador": c, "volume": volume, "preco": preco,
                          "valor": volume * preco})
    return sorted(saida, key=lambda x: (-x["nota"], -x["valor"]))


def calcular_negocio(volume: float, preco: float, comissao_pct: float = 0.0, comissao_fixa_unidade: float = 0.0,
                     frete_unidade: float = 0.0, preco_ref: float | None = None,
                     comissao_paga_por: str = "comprador") -> dict:
    """Contas do negócio: valor total, comissão do broker, frete e líquido para o vendedor.

    O frete aqui é descontado do vendedor (entrega no destino). Se a comissão for paga pelo
    vendedor, ela também sai do líquido dele; se for paga pelo comprador, é somada ao custo dele.
    """
    if volume < 0 or preco < 0:
        raise ValueError("Volume e preço não podem ser negativos.")
    bruto = volume * preco
    comissao = bruto * comissao_pct + volume * comissao_fixa_unidade
    frete = volume * frete_unidade
    paga_vendedor = comissao_paga_por == "vendedor"
    r = {"bruto": bruto, "comissao": comissao, "frete": frete,
         "liquido_vendedor": bruto - frete - (comissao if paga_vendedor else 0.0),
         "custo_comprador": bruto + (0.0 if paga_vendedor else comissao),
         "comissao_por_unidade": comissao / volume if volume else 0.0}
    if preco_ref:
        r["vs_referencia"] = preco / preco_ref - 1
    return r


def proposta_texto(produto: str, volume: float, preco: float, uf_origem: str, janela: str = "",
                   prazo_pagamento_dias: int | None = None, para: str = "") -> str:
    """Mensagem pronta para mandar pelo WhatsApp (sem nome do produtor: só depois do interesse)."""
    info = PRODUTOS_BROKER.get(produto, {"nome": produto, "unidade_longa": "unidades", "unidade": ""})
    linhas = [f"Olá{', ' + para if para else ''}! Tudo bem?",
              f"Tenho uma oportunidade de *{info['nome']}*:",
              f"• Volume: {numero(volume)} {info['unidade_longa']}",
              f"• Preço: R$ {numero(preco, 2)} por {info['unidade']}" if info.get("unidade") else f"• Preço: R$ {numero(preco, 2)}",
              f"• Origem: {uf_origem}"]
    if janela:
        linhas.append(f"• Disponível: {janela}")
    if prazo_pagamento_dias:
        linhas.append(f"• Pagamento: {prazo_pagamento_dias} dias")
    linhas.append(f"• Valor do lote: {brl(volume * preco)}")
    linhas.append("Tem interesse? Mando os detalhes de qualidade, frete e contrato.")
    return "\n".join(linhas)


def link_whatsapp(texto: str) -> str:
    """Abre o WhatsApp com a mensagem pronta; a pessoa escolhe o contato e envia."""
    return "https://wa.me/?text=" + quote(texto)
