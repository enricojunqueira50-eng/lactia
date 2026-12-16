"""Visual do Agro Mind Dairy: cores, fontes e blocos de HTML da tela inicial.

Paleta:
    verde escuro  #12321f  (marca, títulos)
    verde         #2f9e5b  (destaques)
    laranja       #f07d1a  (botões de ação)
    creme         #f6f8f3  (fundos claros)
"""

from __future__ import annotations

from html import escape

VERDE_ESCURO = "#12321f"
VERDE = "#2f9e5b"
LARANJA = "#f07d1a"

CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Outfit:wght@500;700;800&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, .stButton button, input, textarea {{
  font-family: 'Inter', system-ui, sans-serif;
}}
h1, h2, h3, .fz-hero h1, .fz-marca, .fz-modulo {{ font-family: 'Outfit', 'Inter', sans-serif !important; }}
h3 {{ color: {VERDE_ESCURO}; font-weight: 700 !important; }}

/* Barra lateral */
[data-testid="stSidebar"] {{ background: {VERDE_ESCURO}; }}
[data-testid="stSidebar"] * {{ color: #e9f3ec !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
  padding: .55rem .7rem; border-radius: 10px; margin-bottom: .15rem; width: 100%;
}}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,.08); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background: rgba(47,158,91,.35); }}
[data-testid="stSidebar"] [data-testid="stExpander"] {{ border-color: rgba(255,255,255,.2); }}
[data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-baseweb="select"] * {{ color: #12321f !important; }}

.fz-marca {{ font-size: 1.55rem; font-weight: 800; letter-spacing: -.02em; line-height: 1; margin: .2rem 0 .2rem; }}
.fz-marca b {{ color: #7fdc9f !important; }}
.fz-slogan {{ font-size: .85rem; opacity: .8; margin-bottom: 1rem; }}

/* Botões */
.stButton button[kind="primary"] {{
  background: {LARANJA}; border: 0; color: #fff; font-weight: 700; border-radius: 999px; padding: .6rem 1.2rem;
}}
.stButton button[kind="primary"]:hover {{ background: #d96a0c; color: #fff; }}
.stButton button[kind="secondary"] {{ border-radius: 999px; font-weight: 600; }}

/* Abertura (hero) */
.fz-hero {{
  border-radius: 22px; padding: clamp(1.6rem, 5vw, 3.2rem); color: #fff; margin-bottom: 1rem;
  background-size: cover; background-position: center 60%; min-height: 300px;
  display: flex; flex-direction: column; justify-content: flex-end;
}}
.fz-hero small {{ font-weight: 600; color: #a9e8bf; letter-spacing: .02em; }}
.fz-hero h1 {{ color: #fff !important; font-size: clamp(2.1rem, 6vw, 3.6rem) !important; font-weight: 800 !important;
  line-height: 1.02 !important; margin: .4rem 0 .7rem !important; padding: 0 !important; letter-spacing: -.02em; }}
.fz-hero h1 em {{ font-style: normal; color: #7fdc9f; }}
.fz-hero p {{ font-size: clamp(1rem, 2.4vw, 1.15rem); max-width: 40rem; color: #f1f5f2; margin: 0; }}

/* Contadores */
.fz-numeros {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: .8rem; margin: 1rem 0 1.2rem; }}
.fz-numero {{ background: #fff; border-radius: 16px; padding: 1rem 1.1rem; border: 1px solid #e3ebe5; }}
.fz-numero strong {{ display: block; font-family: 'Outfit', sans-serif; font-size: 1.7rem; color: {VERDE_ESCURO}; line-height: 1.1; }}
.fz-numero span {{ color: #5b6b60; font-size: .9rem; }}

/* Cartões de módulo */
.fz-cartao {{ display: flex; gap: .9rem; align-items: flex-start; }}
.fz-cartao .ic {{ font-size: 1.7rem; background: #e8f5ec; border-radius: 12px; padding: .35rem .55rem; }}
.fz-cartao h4 {{ margin: 0 0 .2rem; font-family: 'Outfit', sans-serif; color: {VERDE_ESCURO}; }}
.fz-cartao p {{ margin: 0; color: #4e5d53; font-size: .95rem; }}

/* Título dos módulos */
.fz-modulo {{ font-size: clamp(1.6rem, 4vw, 2.2rem); font-weight: 800; color: {VERDE_ESCURO}; margin: 0 0 .6rem; }}

/* Abas */
.stTabs [data-baseweb="tab"] {{ font-weight: 600; }}
.stTabs [aria-selected="true"] {{ color: {VERDE} !important; }}
</style>
"""


def aplicar_estilo(st) -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def marca_html(nome: str = "Agro Mind Dairy") -> str:
    """Logo da barra lateral: a última palavra do nome fica em verde claro."""
    partes = nome.rsplit(" ", 1)
    base, destaque = (partes[0] + " ", partes[1]) if len(partes) == 2 else (nome, "")
    return (f'<div class="fz-marca">🌾 {escape(base)}<b>{escape(destaque)}</b></div>'
            '<div class="fz-slogan">Gestão inteligente da fazenda e do leite</div>')


def hero_html(nome: str, foto_url: str) -> str:
    return f"""
<div class="fz-hero" style="background-image: linear-gradient(180deg, rgba(10,28,18,.25) 0%,
  rgba(10,28,18,.78) 75%), url('{escape(foto_url)}');">
  <small>{escape(nome)} · gestão inteligente da fazenda</small>
  <h1>A inteligência<br>da sua <em>fazenda.</em></h1>
  <p>Lavoura, rebanho, leite, custos e mercado num só lugar, com um assistente de IA
  que entende o seu dia a dia no campo.</p>
</div>"""


def numeros_html(itens: list[tuple[str, str]]) -> str:
    blocos = "".join(f'<div class="fz-numero"><strong>{escape(v)}</strong><span>{escape(r)}</span></div>'
                     for v, r in itens)
    return f'<div class="fz-numeros">{blocos}</div>'


def cartao_html(icone: str, titulo: str, texto: str) -> str:
    return (f'<div class="fz-cartao"><div class="ic">{escape(icone)}</div>'
            f'<div><h4>{escape(titulo)}</h4><p>{escape(texto)}</p></div></div>')


def titulo_modulo_html(modulo: str) -> str:
    return f'<div class="fz-modulo">{escape(modulo)}</div>'
