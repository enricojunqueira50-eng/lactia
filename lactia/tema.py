"""Fundos de fazenda para o painel (desenhados em SVG, sem imagens externas).

Use no app.py:
    from lactia.tema import FUNDOS, aplicar_fundo
    escolha = st.sidebar.selectbox("Fundo", list(FUNDOS))
    aplicar_fundo(st, escolha)
"""

import base64

# Cada tema: cores do ceu, sol, morros, pasto, celeiro
PALETAS = {
    "Pasto ao amanhecer": {
        "ceu": ("#9fd3f5", "#e8f6ff"), "sol": "#fff3b0", "sol_y": 230,
        "morro_longe": "#8fbf8a", "morro_meio": "#6fa968", "pasto": ("#7cc36b", "#4f9a45"),
        "faixa": "#6cb35c", "celeiro": "#b23a2e", "telhado": "#5a2a24", "nuvem": 0.9,
    },
    "Pôr do sol na fazenda": {
        "ceu": ("#f6a35c", "#fde3b5"), "sol": "#ffd27a", "sol_y": 360,
        "morro_longe": "#9b7a5a", "morro_meio": "#7a8a4a", "pasto": ("#a3a84f", "#6c7a33"),
        "faixa": "#94993f", "celeiro": "#8e2f25", "telhado": "#4a1f1a", "nuvem": 0.55,
    },
    "Campo verde (suave)": {
        "ceu": ("#dff1e6", "#f7fbf4"), "sol": "#ffffff", "sol_y": 210,
        "morro_longe": "#cfe5c9", "morro_meio": "#b5d8ac", "pasto": ("#c4e3b5", "#a2cf90"),
        "faixa": "#b8dca8", "celeiro": "#d38a7e", "telhado": "#a86a60", "nuvem": 0.8,
    },
}

# Foto gratuita (Licenca Unsplash) de Werner Sevenster:
# https://unsplash.com/pt-br/fotografias/estrada-entre-cercas-de-madeira-marrom-JuP0ZG0UNi0
FOTO_FAZENDA = "Foto da fazenda"
FOTO_URL = "https://images.unsplash.com/photo-1451440063999-77a8b2960d2b?w=2400&q=80"
FOTO_CREDITO = "Foto de fundo: Werner Sevenster / Unsplash"

FUNDOS = [FOTO_FAZENDA] + list(PALETAS) + ["Sem fundo"]


def _vaca(x: float, y: float, s: float = 1.0, virada: bool = False) -> str:
    """Vaquinha simples (corpo branco com manchas pretas)."""
    t = f'translate({x},{y}) scale({-s if virada else s},{s})'
    return f'''<g transform="{t}">
  <rect x="-34" y="-6" width="6" height="26" rx="2" fill="#333"/>
  <rect x="-16" y="-6" width="6" height="28" rx="2" fill="#333"/>
  <rect x="14" y="-6" width="6" height="28" rx="2" fill="#333"/>
  <rect x="28" y="-6" width="6" height="26" rx="2" fill="#333"/>
  <ellipse cx="0" cy="-14" rx="42" ry="22" fill="#fafafa" stroke="#444" stroke-width="1.5"/>
  <ellipse cx="-14" cy="-20" rx="12" ry="9" fill="#2b2b2b"/>
  <ellipse cx="16" cy="-8" rx="10" ry="7" fill="#2b2b2b"/>
  <ellipse cx="48" cy="-26" rx="13" ry="11" fill="#fafafa" stroke="#444" stroke-width="1.5"/>
  <ellipse cx="56" cy="-21" rx="7" ry="5" fill="#f2b8b0"/>
  <circle cx="46" cy="-30" r="1.8" fill="#222"/>
  <path d="M40 -36 l-4 -7 M52 -36 l4 -7" stroke="#bba" stroke-width="3" stroke-linecap="round"/>
  <path d="M-42 -16 q-10 8 -6 20" stroke="#444" stroke-width="2" fill="none"/>
</g>'''


def _arvore(x: float, y: float, s: float, cor: str) -> str:
    return (f'<g transform="translate({x},{y}) scale({s})">'
            f'<rect x="-6" y="-10" width="12" height="40" fill="#6b4a2e"/>'
            f'<circle cx="0" cy="-30" r="30" fill="{cor}"/>'
            f'<circle cx="-22" cy="-14" r="20" fill="{cor}"/>'
            f'<circle cx="22" cy="-14" r="20" fill="{cor}"/></g>')


def _nuvem(x: float, y: float, s: float, op: float) -> str:
    return (f'<g transform="translate({x},{y}) scale({s})" fill="#fff" opacity="{op}">'
            f'<ellipse cx="0" cy="0" rx="60" ry="22"/><ellipse cx="-35" cy="6" rx="38" ry="18"/>'
            f'<ellipse cx="38" cy="8" rx="40" ry="16"/><ellipse cx="5" cy="-14" rx="34" ry="20"/></g>')


def svg_fazenda(nome: str) -> str:
    p = PALETAS[nome]
    c1, c2 = p["ceu"]
    g1, g2 = p["pasto"]
    cerca = "".join(
        f'<rect x="{x}" y="630" width="10" height="70" fill="#8a6440"/>' for x in range(0, 1620, 90))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 900" preserveAspectRatio="xMidYMid slice">
<defs>
  <linearGradient id="ceu" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>
  <linearGradient id="pasto" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{g1}"/><stop offset="1" stop-color="{g2}"/></linearGradient>
  <radialGradient id="sol"><stop offset="0" stop-color="{p['sol']}"/><stop offset="1" stop-color="{p['sol']}" stop-opacity="0"/></radialGradient>
</defs>
<rect width="1600" height="900" fill="url(#ceu)"/>
<circle cx="1250" cy="{p['sol_y']}" r="190" fill="url(#sol)"/>
<circle cx="1250" cy="{p['sol_y']}" r="70" fill="{p['sol']}"/>
{_nuvem(300, 140, 1.2, p['nuvem'])}{_nuvem(820, 100, 0.9, p['nuvem'])}{_nuvem(1480, 170, 0.8, p['nuvem'])}
<path d="M0 470 C 220 360 420 400 640 440 S 1100 360 1320 420 S 1560 430 1600 410 L1600 900 L0 900Z" fill="{p['morro_longe']}"/>
<path d="M0 540 C 260 470 520 500 760 530 S 1240 470 1600 520 L1600 900 L0 900Z" fill="{p['morro_meio']}"/>
<!-- celeiro e silo -->
<g transform="translate(1080,380)">
  <rect x="150" y="40" width="70" height="150" rx="8" fill="#c9c9c9"/>
  <ellipse cx="185" cy="40" rx="35" ry="20" fill="#9a9a9a"/>
  <rect x="0" y="80" width="160" height="110" fill="{p['celeiro']}"/>
  <polygon points="-15,85 80,20 175,85" fill="{p['telhado']}"/>
  <rect x="55" y="120" width="50" height="70" fill="#f4efe6"/>
  <path d="M55 120 L105 190 M105 120 L55 190" stroke="{p['celeiro']}" stroke-width="5"/>
  <rect x="68" y="55" width="24" height="20" fill="#f4efe6"/>
</g>
{_arvore(180, 520, 1.3, '#3f7f3a')}{_arvore(980, 540, 0.9, '#4a8a42')}{_arvore(1520, 560, 1.1, '#3f7f3a')}
<path d="M0 600 C 300 570 700 590 1000 600 S 1400 585 1600 595 L1600 900 L0 900Z" fill="url(#pasto)"/>
<path d="M0 700 C 400 670 900 690 1600 680" stroke="{p['faixa']}" stroke-width="18" fill="none" opacity="0.6"/>
<path d="M0 790 C 500 760 1000 780 1600 770" stroke="{p['faixa']}" stroke-width="22" fill="none" opacity="0.6"/>
{cerca}
<rect x="0" y="645" width="1600" height="8" fill="#8a6440"/>
<rect x="0" y="672" width="1600" height="8" fill="#8a6440"/>
{_vaca(420, 760, 1.1)}{_vaca(640, 745, 0.9, True)}{_vaca(1260, 790, 1.2)}
</svg>'''


def css_fundo(nome: str) -> str:
    """CSS que coloca o desenho atras do painel e deixa o conteudo legivel."""
    if nome == FOTO_FAZENDA:
        imagem = f'url("{FOTO_URL}")'
    elif nome in PALETAS:
        b64 = base64.b64encode(svg_fazenda(nome).encode("utf-8")).decode("ascii")
        imagem = f'url("data:image/svg+xml;base64,{b64}")'
    else:
        return ""
    return f"""<style>
[data-testid="stAppViewContainer"], .stApp {{
  background-image: {imagem};
  background-size: cover; background-position: center bottom; background-attachment: fixed;
}}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stMainBlockContainer"], .block-container {{
  background: rgba(255, 255, 255, 0.84);
  backdrop-filter: blur(3px);
  max-width: 1150px;
  border-radius: 18px; padding: 2rem 2.5rem !important;
  margin-top: 2.5rem; margin-bottom: 14rem;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.15);
}}
</style>"""


def aplicar_fundo(st, nome: str) -> None:
    css = css_fundo(nome)
    if css:
        st.markdown(css, unsafe_allow_html=True)
    if nome == FOTO_FAZENDA:
        st.sidebar.caption(FOTO_CREDITO)
