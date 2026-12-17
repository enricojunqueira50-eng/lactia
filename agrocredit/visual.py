"""Identidade visual da AgroCredit AI: cores, fontes e o fundo desenhado em código.

O fundo junta os três mundos da empresa numa só cena (SVG gerado aqui, sem foto):
    mercado financeiro - grade de cotações, candles e a linha dourada de tendência
    banco              - fachada clássica com colunas, à esquerda
    agronegócio        - morros de lavoura com linhas de plantio, silos e o sol nascendo

Paleta (identidade premium):
    verde-escuro #102E25 · esmeralda #247A52 · verde-claro #B5DE87 · off-white #F5F6F2 · grafite #18211E
    (dourado #d6a334 só em detalhes). Títulos em Manrope, textos e números em Inter.
"""

from __future__ import annotations

import base64
import random
from html import escape

AZUL = "#0b2540"          # céu do fundo desenhado
VERDE = "#247A52"
VERDE_CLARO = "#4fd18b"   # candles do fundo
DOURADO = "#d6a334"
VERDE_ESCURO = "#102E25"
ESMERALDA = "#247A52"
VERDE_SUAVE = "#B5DE87"
OFF_WHITE = "#F5F6F2"
GRAFITE = "#18211E"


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
    """Estilo geral. As cores usam light-dark(): o site acompanha o modo claro/escuro escolhido no menu ⋮."""
    return f"""
<style>
.stApp {{
  --ac-texto: light-dark(#18211E, #EEF3EC);
  --ac-suave: light-dark(#44544C, #B7C6BC);
  --ac-card: light-dark(#FFFFFF, #15241E);
  --ac-painel: light-dark(rgba(245,246,242,.985), rgba(14,26,22,.975));
  --ac-borda: light-dark(#D6E0D8, #2A3D34);
  --ac-titulo: light-dark(#102E25, #E4F2DC);
  --ac-esm: light-dark(#247A52, #6CC793);
  --ac-esm-fundo: light-dark(#E6F2EA, #1B3328);
  --ac-dourado: light-dark(#946100, #E3B04B);
  --ac-aviso: light-dark(#FBF6E7, #2A2414);
  --ac-sombra: light-dark(0 10px 30px rgba(16,46,37,.10), 0 10px 30px rgba(0,0,0,.45));
  -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; text-rendering: optimizeLegibility;
}}
[data-testid="stAppViewContainer"] {{
  background: linear-gradient(rgba(8,26,20,.42), rgba(8,26,20,.42)), url('{fundo_uri}') center/cover fixed;
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stMainBlockContainer"] {{
  background: var(--ac-painel); border-radius: 24px; padding: 1.2rem 2.2rem 5.5rem !important;
  margin-top: 1rem; margin-bottom: 2rem; box-shadow: 0 24px 70px rgba(0,0,0,.30); max-width: 1180px;
}}
[data-testid="stMainBlockContainer"] p, [data-testid="stMainBlockContainer"] li {{ line-height: 1.62; }}
[data-testid="stWidgetLabel"] p {{ font-size: .96rem !important; font-weight: 600 !important; }}
[data-testid="stCaptionContainer"], .stCaption {{ font-size: .92rem !important; }}
h2, h3 {{ color: var(--ac-titulo) !important; letter-spacing: -.015em; }}
.stTabs [data-baseweb="tab"] p {{ font-size: 1rem; font-weight: 600; }}

/* ---------- movimento suave (desligado para quem prefere menos movimento) ---------- */
@keyframes ac-entrar {{ from {{ opacity: 0; transform: translateY(10px); }} to {{ opacity: 1; transform: none; }} }}
@keyframes ac-rolar {{ from {{ transform: translateX(0); }} to {{ transform: translateX(-50%); }} }}
@keyframes ac-pulso {{ 0%, 100% {{ box-shadow: 0 0 0 0 rgba(181,222,135,.55); }} 50% {{ box-shadow: 0 0 0 6px rgba(181,222,135,0); }} }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div {{ animation: ac-entrar .5s cubic-bezier(.2,.7,.2,1) both; }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(n+4) {{ animation-delay: .06s; }}
[data-testid="stMainBlockContainer"] > div > [data-testid="stVerticalBlock"] > div:nth-child(n+7) {{ animation-delay: .12s; }}
.stButton button, .stDownloadButton button, [data-testid="stPageLink-NavLink"], .ac-num, .ac-cartao,
[data-testid="stVerticalBlockBorderWrapper"] {{ transition: transform .18s ease, box-shadow .18s ease, background-color .18s ease, filter .18s ease; }}
.stButton button:hover, .stDownloadButton button:hover {{ transform: translateY(-1px); }}
.stButton button:active {{ transform: translateY(0) scale(.98); }}
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
  .ac-ticker-janela {{ overflow-x: auto; }}
}}

/* ---------- barra lateral ---------- */
.ac-marca {{ font-family: 'Manrope', 'Inter', sans-serif; font-size: 1.55rem; font-weight: 800; letter-spacing: -.02em;
  line-height: 1.05; margin: .1rem 0 .15rem; color: #F2F6F0; }}
.ac-marca b {{ color: #B5DE87; }}
.ac-marca span {{ color: #E3B04B; }}
.ac-slogan {{ font-size: .86rem; color: #C9D8CE; margin-bottom: .6rem; line-height: 1.35; }}
.ac-secao {{ font-size: .8rem; font-weight: 700; color: #B5DE87; letter-spacing: .05em; margin: .9rem 0 .15rem .35rem;
  text-transform: uppercase; opacity: .9; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] {{ padding: .42rem .65rem; border-radius: 10px; margin: 1px 0; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"] p {{ font-size: 1rem; font-weight: 500; }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:hover {{ background: rgba(255,255,255,.08); transform: translateX(2px); }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"],
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"]:has(+ [aria-current="page"]) {{ background: rgba(181,222,135,.16); }}
[data-testid="stSidebar"] [data-testid="stPageLink-NavLink"][aria-current="page"] p {{ font-weight: 700; color: #ffffff; }}
[data-testid="stSidebar"] [data-testid="stBaseButton-tertiary"] {{ justify-content: flex-start; text-align: left; }}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{ gap: .3rem; }}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has(.ac-secao) {{ margin-top: .35rem; }}

[data-testid="stPopoverBody"] {{ background: #FFFFFF !important; color: #18211E !important; max-width: 420px; }}
[data-testid="stPopoverBody"] p, [data-testid="stPopoverBody"] strong, [data-testid="stPopoverBody"] li {{ color: #18211E !important; }}

/* ---------- barra de cotações ---------- */
.ac-ticker {{ display: flex; align-items: stretch; gap: .6rem; background: #102E25; color: #F2F6F0; border-radius: 14px;
  padding: .45rem .55rem; margin: 0 0 1rem; overflow: hidden; box-shadow: var(--ac-sombra); }}
.ac-ticker-rotulo {{ display: flex; align-items: center; gap: .4rem; font-weight: 700; font-size: .85rem; color: #B5DE87;
  padding: 0 .55rem; border-right: 1px solid rgba(255,255,255,.14); white-space: nowrap; }}
.ac-ticker-rotulo i {{ width: 8px; height: 8px; border-radius: 50%; background: #B5DE87; animation: ac-pulso 2s infinite; }}
.ac-ticker-janela {{ overflow: hidden; flex: 1; mask-image: linear-gradient(90deg, transparent, #000 4%, #000 96%, transparent); }}
.ac-ticker-trilho {{ display: inline-flex; gap: 1.8rem; white-space: nowrap; animation: ac-rolar 46s linear infinite; padding-left: .4rem; }}
.ac-ticker:hover .ac-ticker-trilho {{ animation-play-state: paused; }}
.ac-tk {{ display: inline-flex; align-items: baseline; gap: .4rem; font-size: .95rem; }}
.ac-tk b {{ font-weight: 600; color: #C9D8CE; }}
.ac-tk strong {{ font-weight: 700; color: #fff; font-variant-numeric: tabular-nums; }}
.ac-tk small {{ color: #9FB5A8; font-size: .76rem; }}
.ac-tk .sobe {{ color: #9BE07A; font-weight: 700; font-size: .85rem; }}
.ac-tk .desce {{ color: #FF9B85; font-weight: 700; font-size: .85rem; }}

/* ---------- títulos de página ---------- */
.ac-modulo {{ margin: .2rem 0 1rem; }}
.ac-modulo .t {{ font-family: 'Manrope', 'Inter', sans-serif; font-size: clamp(1.7rem, 3.6vw, 2.1rem); font-weight: 800;
  color: var(--ac-titulo); letter-spacing: -.02em; line-height: 1.15; }}
.ac-modulo p {{ color: var(--ac-suave); font-size: 1.05rem; margin: .3rem 0 0; max-width: 46rem; }}

/* ---------- botões ---------- */
.stButton button, .stDownloadButton button, .stFormSubmitButton button {{ font-weight: 600; min-height: 2.75rem; font-size: 1rem; }}
.stButton button[kind="primary"], .stDownloadButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {{
  background: linear-gradient(135deg, #2b8a5d, #1d6644); border: 0; color: #fff; box-shadow: 0 6px 18px rgba(36,122,82,.28); }}
.stButton button[kind="primary"]:hover {{ filter: brightness(1.07); color: #fff; box-shadow: 0 10px 24px rgba(36,122,82,.36); }}

/* ---------- capa da visão geral ---------- */
.ac-hero {{ border-radius: 22px; padding: clamp(1.3rem, 4vw, 2.6rem); color: #fff; margin-bottom: 1rem; min-height: 260px;
  display: flex; flex-direction: column; justify-content: flex-end; background-size: cover; background-position: center 60%;
  box-shadow: var(--ac-sombra); }}
.ac-hero small {{ font-weight: 600; color: #B5DE87; font-size: 1rem; }}
.ac-hero h1 {{ font-family: 'Manrope', 'Inter', sans-serif !important; color: #fff !important; font-size: clamp(2.1rem, 5.6vw, 3.4rem) !important;
  font-weight: 800 !important; line-height: 1.04 !important; margin: .35rem 0 .7rem !important; padding: 0 !important; letter-spacing: -.025em; }}
.ac-hero h1 em {{ font-style: normal; color: #B5DE87; }}
.ac-hero p {{ font-size: clamp(1.02rem, 2.3vw, 1.15rem); max-width: 44rem; color: #F0F5F1; margin: 0; line-height: 1.55; }}

/* ---------- números (indicadores) ---------- */
.ac-nums {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap: .8rem; margin: .8rem 0 1.2rem; }}
.ac-num {{ background: var(--ac-card); border-radius: 16px; padding: 1rem 1.1rem; border: 1px solid var(--ac-borda); box-shadow: var(--ac-sombra); }}
.ac-num:hover {{ transform: translateY(-2px); }}
.ac-num strong {{ display: block; font-family: 'Inter', sans-serif; font-size: 1.85rem; font-weight: 700; color: var(--ac-titulo);
  line-height: 1.12; letter-spacing: -.02em; font-variant-numeric: tabular-nums; }}
.ac-num > span {{ color: var(--ac-suave); font-size: .95rem; line-height: 1.35; display: block; margin-top: .25rem; }}
.ac-dica {{ display: inline-flex; align-items: center; justify-content: center; width: 1.15rem; height: 1.15rem; border-radius: 50%;
  background: var(--ac-esm-fundo); color: var(--ac-esm); font-size: .74rem; font-weight: 800; cursor: help; position: relative;
  margin-left: .3rem; vertical-align: 1px; outline: none; }}
.ac-dica:hover::after, .ac-dica:focus::after {{ content: attr(data-dica); position: absolute; bottom: 140%; left: -1rem; width: 250px;
  background: #102E25; color: #F2F6F0; padding: .6rem .75rem; border-radius: 10px; font-size: .86rem; font-weight: 500;
  line-height: 1.45; z-index: 60; box-shadow: 0 12px 30px rgba(0,0,0,.3); white-space: normal; text-align: left; }}

/* ---------- recomendações, cartões, avisos ---------- */
.ac-insight {{ background: var(--ac-card); border: 1px solid var(--ac-borda); border-left: 5px solid #247A52; border-radius: 16px;
  padding: 1rem 1.2rem; margin: .4rem 0 1.2rem; box-shadow: var(--ac-sombra); }}
.ac-insight h4 {{ font-family: 'Manrope', sans-serif !important; margin: 0 0 .45rem !important; color: var(--ac-titulo) !important;
  font-size: 1.15rem !important; padding: 0 !important; }}
.ac-insight ul {{ margin: 0; padding-left: 1.1rem; }}
.ac-insight li {{ margin: .2rem 0; color: var(--ac-texto); }}
.ac-score {{ background: linear-gradient(145deg, #0c241d, #102E25 55%, #1b4a39); color: #fff; border-radius: 18px;
  padding: 1.1rem 1.2rem; text-align: center; box-shadow: var(--ac-sombra); }}
.ac-score strong {{ font-family: 'Manrope', sans-serif; font-size: 3.3rem; line-height: 1; display: block; font-weight: 800; }}
.ac-score .faixa {{ display: inline-block; margin-top: .5rem; padding: .25rem .75rem; border-radius: 999px; font-weight: 700; font-size: .9rem; }}
.ac-score small {{ display: block; color: #CFE0D4; margin-top: .3rem; font-size: .9rem; }}
.ac-cartao {{ display: flex; gap: .9rem; align-items: flex-start; }}
.ac-cartao .ic {{ font-size: 1.5rem; background: var(--ac-esm-fundo); border-radius: 12px; padding: .35rem .55rem; line-height: 1.2; }}
.ac-cartao h4 {{ margin: 0 0 .2rem !important; padding: 0 !important; font-family: 'Manrope', sans-serif !important;
  color: var(--ac-titulo) !important; font-size: 1.15rem !important; }}
.ac-cartao p {{ margin: 0; color: var(--ac-suave); font-size: .98rem; }}
[data-testid="stVerticalBlockBorderWrapper"]:has(.ac-cartao):hover {{ transform: translateY(-2px); box-shadow: var(--ac-sombra); }}
.ac-aviso {{ font-size: .9rem; color: var(--ac-suave); border-left: 3px solid #d6a334; padding: .45rem .8rem; background: var(--ac-aviso);
  border-radius: 8px; margin-top: .6rem; }}
.ac-pergunte {{ font-family: 'Manrope', sans-serif; font-weight: 800; font-size: 1.35rem; color: var(--ac-titulo); margin: .4rem 0 .1rem; }}
.ac-pergunte + p, .ac-sub {{ color: var(--ac-suave); margin: 0 0 .5rem; }}

/* ---------- Broker Agro ---------- */
.ac-passos {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: .7rem; margin: 0 0 1rem; }}
.ac-passo {{ background: var(--ac-card); border: 1px solid var(--ac-borda); border-radius: 16px; padding: .85rem 1rem;
  box-shadow: var(--ac-sombra); }}
.ac-passo span {{ font-size: 1.35rem; }}
.ac-passo b {{ display: block; font-family: 'Manrope', sans-serif; font-size: 1.08rem; color: var(--ac-titulo); margin: .2rem 0 .1rem; }}
.ac-passo p {{ margin: 0; color: var(--ac-suave); font-size: .95rem; line-height: 1.45; }}
.ac-nota {{ text-align: center; border: 3px solid var(--cor); border-radius: 14px; padding: .35rem .2rem; margin-bottom: .45rem; }}
.ac-nota strong {{ display: block; font-size: 1.6rem; font-weight: 800; color: var(--cor); line-height: 1.1; }}
.ac-nota small {{ color: var(--ac-suave); font-size: .78rem; }}

/* ---------- botão flutuante "Pergunte à IA" ---------- */
.st-key-ac_fab {{ position: fixed !important; right: 22px; bottom: 22px; z-index: 1000; width: auto !important; }}
.st-key-ac_fab [data-testid="stPageLink-NavLink"] {{ background: linear-gradient(135deg, #2b8a5d, #102E25); border-radius: 999px;
  padding: .7rem 1.2rem .7rem 1rem; box-shadow: 0 12px 30px rgba(16,46,37,.45); }}
.st-key-ac_fab [data-testid="stPageLink-NavLink"] p, .st-key-ac_fab [data-testid="stPageLink-NavLink"] span {{ color: #fff !important; font-weight: 700; font-size: 1rem; }}
.st-key-ac_fab [data-testid="stPageLink-NavLink"]:hover {{ transform: translateY(-2px); filter: brightness(1.08); }}

@media (max-width: 640px) {{
  [data-testid="stMainBlockContainer"] {{ padding: .9rem .85rem 5.5rem !important; border-radius: 16px; margin-top: .4rem; }}
  .ac-num strong {{ font-size: 1.22rem; }}
  .ac-num > span {{ font-size: .88rem; }}
  .st-key-ac_fab [data-testid="stPageLink-NavLink"] {{ padding: .55rem .95rem .55rem .8rem; }}
  .ac-nums {{ grid-template-columns: repeat(2, minmax(0, 1fr)); gap: .55rem; }}
  .ac-num {{ padding: .8rem .85rem; }}
  .ac-hero {{ min-height: 220px; }}
  .st-key-ac_fab {{ right: 14px; bottom: 14px; }}
}}
</style>"""


CORES_FAIXA = {"A": ("#1f7a4c", "#e3f5ea"), "B": ("#4c8a1f", "#eef7e4"), "C": ("#9a6b07", "#fbf2dc"),
               "D": ("#b4521f", "#fbe8dc"), "E": ("#b3261e", "#f9e0de")}

# Explicações curtas que aparecem ao passar o mouse (ou tocar) no "?" ao lado dos números.
DICAS = {
    "dscr": "Cobertura da dívida (DSCR): quanto o caixa da fazenda cobre as parcelas do ano. 1,30x quer dizer que sobra "
            "30% depois de pagar. Abaixo de 1,00x falta dinheiro.",
    "ltv": "Dívida sobre patrimônio (LTV): quanto da riqueza da fazenda já está comprometida com dívidas.",
    "agroscore": "AgroScore: nota de 0 a 1000 em 5 pilares (capacidade de pagamento, endividamento, histórico, "
                 "produção e proteção contra riscos). Quanto maior, menor o risco.",
    "capacidade": "Capacidade de crédito: valor máximo que a parcela ainda cabe no caixa mantendo a cobertura alvo.",
    "geracao": "Geração de caixa: o que sobra por ano depois dos custos e da retirada da família, antes das parcelas.",
    "vpl": "VPL: quanto o projeto cria de valor, em dinheiro de hoje, depois de pagar a taxa mínima de retorno.",
    "tir": "TIR: o retorno ao ano que o projeto entrega. Compare com os juros do crédito.",
    "payback": "Payback: em quantos anos o dinheiro investido volta.",
    "carencia": "Carência: meses no começo em que se paga só os juros, sem amortizar.",
    "risco_baixo": "Produtores nas faixas A e B do AgroScore.",
    "selic": "Selic: taxa básica de juros do país, definida pelo Banco Central.",
}


def marca_html() -> str:
    return ('<div class="ac-marca">🌾 Agro<b>Credit</b> <span>AI</span></div>'
            '<div class="ac-slogan">Inteligência financeira para quem produz</div>')


def secao_html(texto: str) -> str:
    return f'<div class="ac-secao">{escape(texto)}</div>'


def hero_html(fundo_uri: str, saudacao: str = "") -> str:
    ola = f"{escape(saudacao)}! 👋 " if saudacao else ""
    return f"""
<div class="ac-hero" style="background-image: linear-gradient(180deg, rgba(8,26,20,.10) 0%, rgba(8,26,20,.86) 80%), url('{fundo_uri}');">
  <small>{ola}O futuro financeiro do agronegócio.</small>
  <h1>Quem entende o campo,<br><em>transforma o crédito.</em></h1>
  <p>Produção, preços, custos, dívidas e clima viram um parecer claro para bancos, cooperativas e fintechs
  &mdash; com a decisão final sempre nas mãos do analista.</p>
</div>"""


def ticker_html(itens: list[dict]) -> str:
    """itens: {nome, valor, unidade, fonte, variacao (fração ou None)}."""
    def um(i):
        var = ""
        if i.get("variacao") is not None:
            v = i["variacao"] * 100
            classe, seta = ("sobe", "▲") if v >= 0 else ("desce", "▼")
            var = f'<span class="{classe}">{seta} {abs(v):.2f}%</span>'.replace(".", ",")
        return (f'<span class="ac-tk"><b>{escape(i["nome"])}</b><strong>{escape(i["valor"])}</strong>'
                f'{var}<small>{escape(i.get("fonte", ""))}</small></span>')
    bloco = "".join(um(i) for i in itens)
    return (f'<div class="ac-ticker" role="region" aria-label="Cotações do mercado agropecuário">'
            f'<div class="ac-ticker-rotulo"><i></i>Mercado</div>'
            f'<div class="ac-ticker-janela"><div class="ac-ticker-trilho">{bloco}'
            f'<span aria-hidden="true" style="display:inline-flex;gap:1.8rem">{bloco}</span></div></div></div>')


def numeros_html(itens: list[tuple]) -> str:
    """itens: (valor, rótulo) ou (valor, rótulo, chave_da_dica)."""
    blocos = []
    for item in itens:
        v, r = item[0], item[1]
        dica = DICAS.get(item[2], item[2]) if len(item) > 2 and item[2] else ""
        extra = (f'<span class="ac-dica" tabindex="0" role="note" aria-label="{escape(dica)}" '
                 f'data-dica="{escape(dica)}">?</span>') if dica else ""
        blocos.append(f'<div class="ac-num"><strong>{escape(v)}</strong><span>{escape(r)}{extra}</span></div>')
    return f'<div class="ac-nums">{"".join(blocos)}</div>'


def passos_html(passos: list[tuple[str, str, str]]) -> str:
    """Faixa de passos lado a lado (ícone, título, texto)."""
    blocos = "".join(f'<div class="ac-passo"><span>{escape(ic)}</span><b>{escape(t)}</b><p>{escape(x)}</p></div>'
                     for ic, t, x in passos)
    return f'<div class="ac-passos">{blocos}</div>'


def nota_html(nota: int) -> str:
    """Selo redondo com a nota de encaixe (0 a 100)."""
    cor = "#1f7a4c" if nota >= 75 else ("#9a6b07" if nota >= 55 else "#b4521f")
    return (f'<div class="ac-nota" style="--cor:{cor}"><strong>{int(nota)}</strong><small>de 100</small></div>')


def insight_html(titulo: str, frases: list[str]) -> str:
    """Quadro de recomendações. Aceita **negrito** simples nas frases."""
    import re
    itens = "".join("<li>" + re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escape(f)) + "</li>" for f in frases)
    return f'<div class="ac-insight"><h4>{escape(titulo)}</h4><ul>{itens}</ul></div>'


def score_html(score: int, faixa: str, nome: str) -> str:
    cor, fundo = CORES_FAIXA.get(faixa, CORES_FAIXA["C"])
    return (f'<div class="ac-score"><small>AgroScore experimental</small><strong>{score}</strong>'
            f'<small>de 1000</small><span class="faixa" style="background:{fundo};color:{cor}">'
            f'Faixa {escape(faixa)} · {escape(nome)}</span></div>')


def cartao_html(icone: str, titulo: str, texto: str) -> str:
    return (f'<div class="ac-cartao"><div class="ic">{escape(icone)}</div>'
            f'<div><h4>{escape(titulo)}</h4><p>{escape(texto)}</p></div></div>')


def titulo_html(texto: str, descricao: str = "") -> str:
    desc = f"<p>{escape(descricao)}</p>" if descricao else ""
    return f'<div class="ac-modulo"><div class="t">{escape(texto)}</div>{desc}</div>'


def aviso_html(texto: str) -> str:
    return f'<div class="ac-aviso">⚖️ {escape(texto)}</div>'


def chat_css() -> str:
    """Visual do chat: coluna central, balão do usuário à direita, caixa de texto arredondada."""
    return """
<style>
[data-testid="stMainBlockContainer"] { max-width: 880px !important; }
[data-testid="stChatMessage"] { background: transparent; padding: .35rem 0; gap: .7rem; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) { flex-direction: row-reverse; }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageContent"] {
  background: var(--ac-esm-fundo); border-radius: 18px 18px 4px 18px; padding: .7rem 1.05rem; max-width: 82%;
  margin-left: auto; color: var(--ac-texto); }
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) [data-testid="stChatMessageAvatarUser"] { display: none; }
[data-testid="stChatMessageContent"] { font-size: 1.05rem; line-height: 1.65; }
[data-testid="stChatMessageContent"] p { margin-bottom: .55rem; }
[data-testid="stBottom"], [data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: transparent !important; }
[data-testid="stBottomBlockContainer"] { padding-bottom: 1.2rem; max-width: 880px; }
[data-testid="stChatInput"] { border-radius: 22px !important; box-shadow: 0 10px 30px rgba(16,46,37,.20);
  border: 1px solid var(--ac-borda) !important; }
[data-testid="stChatInput"] textarea { font-size: 1.05rem; }
.ac-ola { text-align: center; margin: 7vh 0 1.4rem; }
.ac-ola .logo { font-size: 2.6rem; }
.ac-ola h2 { font-family: 'Manrope', sans-serif !important; font-size: clamp(1.75rem, 4.2vw, 2.4rem) !important;
  color: var(--ac-titulo) !important; font-weight: 800 !important; margin: .2rem 0 .35rem !important; }
.ac-ola h2 em { font-style: normal; color: var(--ac-esm); }
.ac-ola p { color: var(--ac-suave); margin: 0 auto; max-width: 36rem; font-size: 1.05rem; }
.st-key-ac_sugestoes .stButton button { min-height: 4.2rem; justify-content: flex-start; text-align: left;
  background: var(--ac-card); border: 1px solid var(--ac-borda); border-radius: 16px; }
.st-key-ac_sugestoes .stButton button:hover { border-color: #247A52; box-shadow: var(--ac-sombra); }
.st-key-ac_sugestoes .stButton button p { text-align: left; white-space: normal !important; overflow: visible !important;
  text-overflow: clip !important; }
.st-key-ac_sugestoes .stButton button div { white-space: normal !important; overflow: visible !important; }
</style>"""


def boas_vindas_html(saudacao: str) -> str:
    return (f'<div class="ac-ola"><div class="logo">🌾</div>'
            f'<h2>{escape(saudacao)}! Como podemos <em>ajudar</em> hoje?</h2>'
            '<p>Sua inteligência financeira especializada no agronegócio. Pergunte o que quiser: crédito, '
            'custos, mercado, manejo da fazenda ou qualquer outro assunto. Também dá para enviar PDF e planilhas.</p></div>')
