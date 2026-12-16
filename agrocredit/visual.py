"""Identidade visual da AgroCredit AI: cores, fontes e o fundo desenhado em código.

O fundo junta os três mundos da empresa numa só cena (SVG gerado aqui, sem foto):
    mercado financeiro - grade de cotações, candles e a linha dourada de tendência
    banco              - fachada clássica com colunas, à esquerda
    agronegócio        - morros de lavoura com linhas de plantio, silos e o sol nascendo

Paleta:
    azul-noite #0b2540 · verde #1f8a54 · verde-claro #4fd18b · dourado #d6a334 · creme #f6f8f4
"""

from __future__ import annotations

import base64
import random
from html import escape

AZUL = "#0b2540"
VERDE = "#1f8a54"
VERDE_CLARO = "#4fd18b"
DOURADO = "#d6a334"


def fundo_svg(largura: int = 1600, altura: int = 900, semente: int = 7) -> str:
    rnd = random.Random(semente)
    W, H = largura, altura
    sol_x, horizonte = 960, 610
    p = []
    p.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice">')
    p.append("""<defs>
<linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#06121f"/><stop offset=".45" stop-color="#0b2a40"/>
 <stop offset=".68" stop-color="#16485a"/><stop offset="1" stop-color="#2b6a55"/></linearGradient>
<radialGradient id="sol" cx=".5" cy=".5" r=".5">
 <stop offset="0" stop-color="#ffe7a3" stop-opacity=".95"/><stop offset=".25" stop-color="#f2c14e" stop-opacity=".55"/>
 <stop offset="1" stop-color="#f2c14e" stop-opacity="0"/></radialGradient>
<linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
 <stop offset="0" stop-color="#f2c14e" stop-opacity=".22"/><stop offset="1" stop-color="#f2c14e" stop-opacity="0"/></linearGradient>
<linearGradient id="morro1" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2f7d55"/><stop offset="1" stop-color="#1d5a3d"/></linearGradient>
<linearGradient id="morro2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3f9a5e"/><stop offset="1" stop-color="#1f6a42"/></linearGradient>
<linearGradient id="campo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5aa95a"/><stop offset="1" stop-color="#173f2a"/></linearGradient>
<linearGradient id="silo" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8fa3ad"/><stop offset=".45" stop-color="#d9e3e6"/><stop offset="1" stop-color="#6d808a"/></linearGradient>
<linearGradient id="topo" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#06121f" stop-opacity=".55"/><stop offset=".4" stop-color="#06121f" stop-opacity="0"/></linearGradient>
<filter id="brilho" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="6"/></filter>
</defs>""")
    p.append(f'<rect width="{W}" height="{H}" fill="url(#ceu)"/>')
    p.append(f'<circle cx="{sol_x}" cy="{horizonte - 90}" r="460" fill="url(#sol)"/>')
    p.append(f'<circle cx="{sol_x}" cy="{horizonte - 92}" r="44" fill="#ffe7a3" fill-opacity=".95"/>')

    # Grade de cotações
    for y in range(60, horizonte, 55):
        p.append(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="#9fd8ff" stroke-opacity=".07"/>')
    for x in range(0, W, 80):
        p.append(f'<line x1="{x}" y1="40" x2="{x}" y2="{horizonte}" stroke="#9fd8ff" stroke-opacity=".05"/>')

    # Candles e linha de tendência (sobe da esquerda para a direita)
    n = 38
    passo = (W - 160) / n
    preco = 520.0
    medias, fechamentos = [], []
    for i in range(n):
        x = 80 + i * passo
        alvo = 520 - 300 * (i / (n - 1)) ** 1.15
        abre = preco
        fecha = alvo + rnd.uniform(-38, 30)
        alta, baixa = min(abre, fecha) - rnd.uniform(6, 26), max(abre, fecha) + rnd.uniform(6, 26)
        sobe = fecha < abre
        cor, op = ("#4fd18b", .55) if sobe else ("#ff8a6b", .42)
        p.append(f'<line x1="{x + passo * .3:.1f}" y1="{alta:.1f}" x2="{x + passo * .3:.1f}" y2="{baixa:.1f}" '
                 f'stroke="{cor}" stroke-opacity="{op}" stroke-width="2"/>')
        topo, alt = min(abre, fecha), max(4, abs(fecha - abre))
        p.append(f'<rect x="{x:.1f}" y="{topo:.1f}" width="{passo * .6:.1f}" height="{alt:.1f}" rx="2" '
                 f'fill="{cor}" fill-opacity="{op}"/>')
        fechamentos.append(fecha)
        janela = fechamentos[-5:]
        medias.append((x + passo * .3, sum(janela) / len(janela)))
        preco = fecha
    pontos = " ".join(f"{x:.1f},{y:.1f}" for x, y in medias)
    area = f"{medias[0][0]:.1f},{horizonte} " + pontos + f" {medias[-1][0]:.1f},{horizonte}"
    p.append(f'<polygon points="{area}" fill="url(#area)"/>')
    p.append(f'<polyline points="{pontos}" fill="none" stroke="#f2c14e" stroke-width="9" stroke-opacity=".35" filter="url(#brilho)"/>')
    p.append(f'<polyline points="{pontos}" fill="none" stroke="#f6cf63" stroke-width="3.2" stroke-linejoin="round"/>')
    ux, uy = medias[-1]
    p.append(f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="16" fill="#f2c14e" fill-opacity=".25"/>')
    p.append(f'<circle cx="{ux:.1f}" cy="{uy:.1f}" r="6.5" fill="#ffe7a3"/>')

    # Morro do fundo
    p.append(f'<path d="M0 {horizonte - 20} C 300 {horizonte - 90}, 520 {horizonte - 40}, 800 {horizonte - 55} '
             f'S 1300 {horizonte - 95}, {W} {horizonte - 40} L {W} {H} L 0 {H} Z" fill="url(#morro1)"/>')

    # Banco: fachada clássica
    bx, by, bw = 150, horizonte - 70, 330
    cor_banco = "#0d2a44"
    p.append('<g>')
    p.append(f'<rect x="{bx - 6}" y="{by - 180}" width="{bw + 12}" height="165" fill="#081d31"/>')
    p.append(f'<rect x="{bx + bw / 2 - 26}" y="{by - 110}" width="52" height="95" rx="26" fill="#14405f" '
             f'stroke="{DOURADO}" stroke-opacity=".5"/>')
    p.append(f'<polygon points="{bx - 18},{by - 205} {bx + bw / 2},{by - 290} {bx + bw + 18},{by - 205}" fill="{cor_banco}" '
             f'stroke="{DOURADO}" stroke-opacity=".55" stroke-width="2"/>')
    p.append(f'<circle cx="{bx + bw / 2}" cy="{by - 236}" r="15" fill="none" stroke="{DOURADO}" stroke-width="3" stroke-opacity=".8"/>')
    p.append(f'<rect x="{bx - 18}" y="{by - 205}" width="{bw + 36}" height="26" fill="{cor_banco}" stroke="{DOURADO}" stroke-opacity=".4"/>')
    for k in range(6):
        cx = bx + 12 + k * (bw - 24) / 5
        p.append(f'<rect x="{cx - 11:.1f}" y="{by - 179}" width="22" height="160" fill="#123553"/>')
        p.append(f'<rect x="{cx - 11:.1f}" y="{by - 179}" width="6" height="160" fill="#1b4a70" opacity=".8"/>')
    for k, larg in enumerate((bw + 30, bw + 50, bw + 70)):
        p.append(f'<rect x="{bx + bw / 2 - larg / 2}" y="{by - 19 + k * 10}" width="{larg}" height="10" fill="{cor_banco}"/>')
    p.append("</g>")

    # Silos e galpão à direita
    for sx, sh, sr in ((1335, 210, 38), (1420, 250, 44), (1505, 190, 34)):
        base = horizonte - 30
        p.append(f'<rect x="{sx - sr}" y="{base - sh}" width="{2 * sr}" height="{sh}" fill="url(#silo)"/>')
        for k in range(1, 7):
            p.append(f'<line x1="{sx - sr}" y1="{base - sh + k * sh / 7:.1f}" x2="{sx + sr}" y2="{base - sh + k * sh / 7:.1f}" '
                     f'stroke="#56676f" stroke-opacity=".35"/>')
        p.append(f'<path d="M {sx - sr} {base - sh} Q {sx} {base - sh - sr * 1.1} {sx + sr} {base - sh} Z" fill="#c6d2d6"/>')
    p.append(f'<path d="M1190 {horizonte - 30} L1190 {horizonte - 120} L1245 {horizonte - 165} L1300 {horizonte - 120} '
             f'L1300 {horizonte - 30} Z" fill="#7b2f25"/>')
    p.append(f'<path d="M1228 {horizonte - 30} L1228 {horizonte - 88} L1262 {horizonte - 88} L1262 {horizonte - 30} Z" fill="#4e1d17"/>')
    p.append(f'<path d="M1228 {horizonte - 88} L1262 {horizonte - 30} M1262 {horizonte - 88} L1228 {horizonte - 30} '
             f'M1185 {horizonte - 118} L1245 {horizonte - 168} L1305 {horizonte - 118}" stroke="#f1e6d8" stroke-width="4" fill="none"/>')

    # Morro do meio com linhas de plantio
    meio = horizonte + 10
    p.append(f'<path d="M0 {meio} C 250 {meio - 60}, 600 {meio + 20}, 900 {meio - 10} S 1350 {meio - 50}, {W} {meio} '
             f'L {W} {H} L 0 {H} Z" fill="url(#morro2)"/>')
    for k in range(1, 9):
        y = meio + k * 14
        p.append(f'<path d="M0 {y} C 250 {y - 60 + k * 4}, 600 {y + 20}, 900 {y - 10} S 1350 {y - 50 + k * 3}, {W} {y}" '
                 f'fill="none" stroke="#7fcf7a" stroke-opacity=".22" stroke-width="2"/>')

    # Lavoura da frente em perspectiva (linhas indo até o sol)
    frente = horizonte + 120
    p.append(f'<path d="M0 {frente} C 400 {frente - 40}, 1000 {frente - 30}, {W} {frente - 20} L {W} {H} L 0 {H} Z" fill="url(#campo)"/>')
    for k in range(-14, 30):
        x2 = sol_x + k * 4
        x1 = sol_x + k * 120
        p.append(f'<line x1="{x2}" y1="{frente - 30}" x2="{x1}" y2="{H}" stroke="#9fe08a" stroke-opacity=".16" stroke-width="2.5"/>')
    p.append(f'<rect width="{W}" height="{H}" fill="url(#topo)"/>')
    p.append("</svg>")
    return "".join(p)


def fundo_data_uri() -> str:
    return "data:image/svg+xml;base64," + base64.b64encode(fundo_svg().encode()).decode()


def css(fundo_uri: str) -> str:
    return f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@500;700;800&family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stButton button, input, textarea {{ font-family: 'Inter', system-ui, sans-serif; }}
h1, h2, h3, .ac-hero h1, .ac-marca, .ac-modulo, .ac-num strong {{ font-family: 'Outfit', 'Inter', sans-serif !important; }}
[data-testid="stAppViewContainer"] {{
  background: linear-gradient(rgba(6,18,31,.30), rgba(6,18,31,.30)), url('{fundo_uri}') center/cover fixed;
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stMainBlockContainer"], .block-container {{
  background: rgba(246,248,244,.95); border-radius: 22px; padding: 1.6rem 2rem 2.4rem !important;
  margin-top: 1.2rem; margin-bottom: 2rem; box-shadow: 0 18px 50px rgba(0,0,0,.28); max-width: 1180px;
}}
h3 {{ color: {AZUL}; font-weight: 700 !important; }}

[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #071a2c 0%, {AZUL} 60%, #0f3a2d 100%); }}
[data-testid="stSidebar"] * {{ color: #e8f1ee !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{ padding: .5rem .7rem; border-radius: 10px; margin-bottom: .1rem; width: 100%; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,.07); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background: rgba(79,209,139,.22); box-shadow: inset 3px 0 0 {DOURADO}; }}
[data-testid="stSidebar"] [data-baseweb="select"] *, [data-testid="stSidebar"] input {{ color: {AZUL} !important; }}
.ac-marca {{ font-size: 1.6rem; font-weight: 800; letter-spacing: -.02em; line-height: 1.05; margin: .2rem 0; }}
.ac-marca b {{ color: {VERDE_CLARO} !important; }}
.ac-marca span {{ color: {DOURADO} !important; }}
.ac-slogan {{ font-size: .82rem; opacity: .78; margin-bottom: .9rem; }}

.stButton button[kind="primary"], .stDownloadButton button[kind="primary"] {{
  background: linear-gradient(90deg, {VERDE}, #27a463); border: 0; color: #fff; font-weight: 700; border-radius: 999px;
}}
.stButton button[kind="primary"]:hover {{ filter: brightness(1.08); color: #fff; }}
.stButton button[kind="secondary"] {{ border-radius: 999px; font-weight: 600; }}

.ac-hero {{ border-radius: 20px; padding: clamp(1.4rem, 4vw, 2.8rem); color: #fff; margin-bottom: 1rem; min-height: 290px;
  display: flex; flex-direction: column; justify-content: flex-end; background-size: cover; background-position: center 60%; }}
.ac-hero small {{ font-weight: 700; color: {DOURADO}; letter-spacing: .08em; text-transform: uppercase; font-size: .78rem; }}
.ac-hero h1 {{ color: #fff !important; font-size: clamp(2rem, 5.4vw, 3.4rem) !important; font-weight: 800 !important;
  line-height: 1.03 !important; margin: .35rem 0 .6rem !important; padding: 0 !important; letter-spacing: -.02em; }}
.ac-hero h1 em {{ font-style: normal; color: {VERDE_CLARO}; }}
.ac-hero p {{ font-size: clamp(.98rem, 2.2vw, 1.1rem); max-width: 42rem; color: #eef4f1; margin: 0; }}

.ac-nums {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: .75rem; margin: .8rem 0 1.1rem; }}
.ac-num {{ background: #fff; border-radius: 16px; padding: .9rem 1rem; border: 1px solid #e2e9e4; }}
.ac-num strong {{ display: block; font-size: 1.6rem; color: {AZUL}; line-height: 1.1; }}
.ac-num span {{ color: #5b6b62; font-size: .86rem; }}

.ac-score {{ background: linear-gradient(135deg, #071a2c, {AZUL}); color: #fff; border-radius: 18px; padding: 1.1rem 1.2rem; text-align: center; }}
.ac-score strong {{ font-family: 'Outfit', sans-serif; font-size: 3.2rem; line-height: 1; display: block; }}
.ac-score .faixa {{ display: inline-block; margin-top: .45rem; padding: .2rem .7rem; border-radius: 999px; font-weight: 700; font-size: .85rem; }}
.ac-score small {{ display: block; opacity: .75; margin-top: .3rem; }}

.ac-cartao {{ display: flex; gap: .85rem; align-items: flex-start; }}
.ac-cartao .ic {{ font-size: 1.55rem; background: #e7f4ec; border-radius: 12px; padding: .3rem .5rem; }}
.ac-cartao h4 {{ margin: 0 0 .15rem; font-family: 'Outfit', sans-serif; color: {AZUL}; }}
.ac-cartao p {{ margin: 0; color: #4e5d55; font-size: .93rem; }}
.ac-modulo {{ font-size: clamp(1.5rem, 3.6vw, 2.1rem); font-weight: 800; color: {AZUL}; margin: 0 0 .5rem; }}
.ac-aviso {{ font-size: .82rem; color: #5b6b62; border-left: 3px solid {DOURADO}; padding: .3rem .7rem; background: #fbf7ea; border-radius: 6px; }}
.stTabs [data-baseweb="tab"] {{ font-weight: 600; }}
.stTabs [aria-selected="true"] {{ color: {VERDE} !important; }}
@media (max-width: 640px) {{ [data-testid="stMainBlockContainer"], .block-container {{ padding: 1rem .9rem 2rem !important; border-radius: 14px; }}
  .ac-num strong {{ font-size: 1.25rem; }} }}
</style>"""


CORES_FAIXA = {"A": ("#1f8a54", "#e3f5ea"), "B": ("#4c9a2a", "#eef7e4"), "C": ("#b7871d", "#fbf2dc"),
               "D": ("#c4622d", "#fbe8dc"), "E": ("#b3261e", "#f9e0de")}


def marca_html() -> str:
    return ('<div class="ac-marca">🌾 Agro<b>Credit</b> <span>AI</span></div>'
            '<div class="ac-slogan">Inteligência financeira para quem produz</div>')


def hero_html(fundo_uri: str) -> str:
    return f"""
<div class="ac-hero" style="background-image: linear-gradient(180deg, rgba(6,18,31,.15) 0%, rgba(6,18,31,.82) 78%), url('{fundo_uri}');">
  <small>AgroCredit AI · crédito rural com inteligência artificial</small>
  <h1>Quem entende o campo,<br><em>transforma o crédito.</em></h1>
  <p>Produção, preços, custos, dívidas e clima viram um parecer claro para bancos, cooperativas e fintechs
  &mdash; com a decisão final sempre nas mãos do analista.</p>
</div>"""


def numeros_html(itens: list[tuple[str, str]]) -> str:
    blocos = "".join(f'<div class="ac-num"><strong>{escape(v)}</strong><span>{escape(r)}</span></div>' for v, r in itens)
    return f'<div class="ac-nums">{blocos}</div>'


def score_html(score: int, faixa: str, nome: str) -> str:
    cor, fundo = CORES_FAIXA.get(faixa, CORES_FAIXA["C"])
    return (f'<div class="ac-score"><small>AgroScore experimental</small><strong>{score}</strong>'
            f'<small>de 1000</small><span class="faixa" style="background:{fundo};color:{cor}">'
            f'Faixa {escape(faixa)} · {escape(nome)}</span></div>')


def cartao_html(icone: str, titulo: str, texto: str) -> str:
    return (f'<div class="ac-cartao"><div class="ic">{escape(icone)}</div>'
            f'<div><h4>{escape(titulo)}</h4><p>{escape(texto)}</p></div></div>')


def titulo_html(texto: str) -> str:
    return f'<div class="ac-modulo">{escape(texto)}</div>'


def aviso_html(texto: str) -> str:
    return f'<div class="ac-aviso">⚖️ {escape(texto)}</div>'



def chat_css() -> str:
    """Visual do chat no estilo Claude: coluna central, balão do usuário à direita, caixa arredondada."""
    return f"""
<style>
[data-testid="stMainBlockContainer"], .block-container {{ max-width: 860px !important; }}
[data-testid="stChatMessage"] {{ background: transparent; padding: .35rem 0; gap: .7rem; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{ flex-direction: row-reverse; }}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {{
  background: #dfece4; border-radius: 18px 18px 4px 18px; padding: .65rem 1rem; max-width: 82%;
  margin-left: auto; color: #13261c;
}}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageAvatarUser"] {{ display: none; }}
[data-testid="stChatMessageContent"] {{ font-size: 1.02rem; line-height: 1.6; }}
[data-testid="stChatMessageContent"] p {{ margin-bottom: .55rem; }}
[data-testid="stChatMessageContent"] table {{ font-size: .92rem; }}
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] {{ background: transparent !important; }}
[data-testid="stBottomBlockContainer"] {{ padding-bottom: 1.2rem; max-width: 860px; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"], [data-testid="stSidebar"] .stButton button[kind="tertiary"] {{ justify-content: flex-start; text-align: left; padding: .35rem .6rem; border-radius: 10px; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"]:hover {{ background: rgba(255,255,255,.08); }}
[data-testid="stChatInput"] {{ border-radius: 22px !important; box-shadow: 0 8px 28px rgba(11,37,64,.18);
  border: 1px solid #d7e2db !important; background: #fff !important; }}
[data-testid="stChatInput"] textarea {{ font-size: 1.02rem; }}
.ac-ola {{ text-align: center; margin: 9vh 0 1.6rem; }}
.ac-ola .logo {{ font-size: 2.6rem; }}
.ac-ola h2 {{ font-family: 'Outfit', sans-serif !important; font-size: clamp(1.7rem, 4.2vw, 2.4rem) !important;
  color: {AZUL} !important; font-weight: 700 !important; margin: .2rem 0 .3rem !important; }}
.ac-ola h2 em {{ font-style: normal; color: {VERDE}; }}
.ac-ola p {{ color: #5b6b62; margin: 0; }}
.stButton button p {{ text-align: left; }}
</style>"""


def boas_vindas_html(saudacao: str) -> str:
    return (f'<div class="ac-ola"><div class="logo">🌾</div>'
            f'<h2>{escape(saudacao)}! Como posso <em>ajudar</em>?</h2>'
            '<p>Pergunte sobre crédito rural, caixa da fazenda, mercado ou qualquer dúvida do campo. '
            'Você também pode anexar PDF e planilhas.</p></div>')
