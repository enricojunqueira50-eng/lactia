"""Meu curral: controle simples dos animais em tabelas livres (animais, pesagens, sanidade e reprodução).

Tudo é texto, do jeito que a pessoa escrever. Os cálculos leem números e datas no formato brasileiro.
Gestação média de vaca: 283 dias (varia de raça para raça, cerca de 280 a 290).
"""

from __future__ import annotations

import io
import re
from datetime import date, datetime, timedelta

import pandas as pd

from .broker import _num, _txt, com_algo
from .broker import com_edicoes as _com_edicoes


def com_edicoes(base, estado, colunas):
    """O que a pessoa mudou na tabela, com as colunas do curral."""
    return ajustar(_com_edicoes(base, estado, colunas), colunas)

GESTACAO_DIAS = 283
SECAGEM_ANTES_DIAS = 60
KG_POR_UA = 450          # 1 unidade animal = 450 kg de peso vivo
RENDIMENTO_CARCACA = 0.52

COL_ANIMAIS = ["Brinco", "Nome", "Categoria", "Raça", "Sexo", "Nascimento", "Lote", "Observações"]
COL_PESAGENS = ["Brinco", "Data", "Peso (kg)", "Observações"]
COL_SANIDADE = ["Brinco ou lote", "Data", "Manejo", "Produto", "Próxima dose", "Observações"]
COL_REPRODUCAO = ["Brinco", "Data da cobertura ou IA", "Touro ou sêmen", "Diagnóstico", "Observações"]

COLUNAS = {"animais": COL_ANIMAIS, "pesagens": COL_PESAGENS, "sanidade": COL_SANIDADE, "reproducao": COL_REPRODUCAO}
ABAS_EXCEL = {"animais": "Animais", "pesagens": "Pesagens", "sanidade": "Sanidade", "reproducao": "Reprodução"}
CATEGORIAS = ["Vaca em lactação", "Vaca seca", "Novilha", "Bezerra", "Bezerro", "Garrote", "Boi", "Touro"]


def tabela_vazia(colunas: list[str], linhas: int = 3) -> pd.DataFrame:
    return pd.DataFrame({c: [""] * linhas for c in colunas})


def ajustar(df: pd.DataFrame, colunas: list[str]) -> pd.DataFrame:
    df = df.copy()
    for c in colunas:
        if c not in df:
            df[c] = ""
    df = df[colunas].reset_index(drop=True)
    for c in colunas:
        df[c] = df[c].map(_txt).astype(object)
    return df


def ler_data(v) -> date | None:
    """Lê '05/03/2026', '5/3/26', '05-03-2026', '2026-03-05' (e o que vem do Excel)."""
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    t = _txt(v)
    if not t:
        return None
    m = re.match(r"^(\d{4})-(\d{1,2})-(\d{1,2})", t)
    if m:
        a, mes, d = map(int, m.groups())
    else:
        m = re.match(r"^(\d{1,2})[/.\-](\d{1,2})[/.\-](\d{2,4})$", t)
        if not m:
            return None
        d, mes, a = map(int, m.groups())
        if a < 100:
            a += 2000
    try:
        return date(a, mes, d)
    except ValueError:
        return None


def fmt_data(d: date | None) -> str:
    return d.strftime("%d/%m/%Y") if d else ""


def _chave(v) -> str:
    return _txt(v).strip().lower()


# ---------------------------------------------------------------- pesagens
def ganho_de_peso(pesagens: pd.DataFrame, rendimento: float = RENDIMENTO_CARCACA) -> pd.DataFrame:
    """Por animal: primeiro e último peso, dias, ganho médio diário (GMD) e arrobas."""
    regs: dict[str, list] = {}
    for _, r in pesagens.iterrows():
        b, d, p = _txt(r.get("Brinco")), ler_data(r.get("Data")), _num(r.get("Peso (kg)"))
        if b and d and p > 0:
            regs.setdefault(b, []).append((d, p))
    linhas = []
    for b, pts in regs.items():
        pts.sort()
        (d0, p0), (d1, p1) = pts[0], pts[-1]
        dias = (d1 - d0).days
        gmd = (p1 - p0) / dias if dias > 0 else None
        linhas.append({"Brinco": b, "Pesagens": len(pts), "Primeiro peso (kg)": p0, "Último peso (kg)": p1,
                       "Última pesagem": fmt_data(d1), "Dias": dias, "GMD (kg/dia)": gmd,
                       "Arrobas (@)": p1 * rendimento / 15})
    cols = ["Brinco", "Pesagens", "Primeiro peso (kg)", "Último peso (kg)", "Última pesagem", "Dias",
            "GMD (kg/dia)", "Arrobas (@)"]
    return pd.DataFrame(linhas, columns=cols)


# ---------------------------------------------------------------- sanidade
def agenda_sanidade(sanidade: pd.DataFrame, hoje: date | None = None, janela: int = 15) -> pd.DataFrame:
    """Próximas doses: vencidas e as que vencem nos próximos `janela` dias."""
    hoje = hoje or date.today()
    linhas = []
    for _, r in sanidade.iterrows():
        prox = ler_data(r.get("Próxima dose"))
        if not prox:
            continue
        falta = (prox - hoje).days
        if falta > janela:
            situ = "Em dia"
        elif falta < 0:
            situ = "Atrasada"
        else:
            situ = "Esta semana" if falta <= 7 else "Em breve"
        linhas.append({"Brinco ou lote": _txt(r.get("Brinco ou lote")) or "—", "Manejo": _txt(r.get("Manejo")),
                       "Produto": _txt(r.get("Produto")), "Próxima dose": fmt_data(prox), "Faltam (dias)": falta,
                       "Situação": situ})
    df = pd.DataFrame(linhas, columns=["Brinco ou lote", "Manejo", "Produto", "Próxima dose", "Faltam (dias)",
                                        "Situação"])
    return df.sort_values("Faltam (dias)").reset_index(drop=True) if len(df) else df


# ---------------------------------------------------------------- reprodução
def _prenhe(diag: str) -> bool | None:
    d = _chave(diag)
    if not d:
        return None
    if re.search(r"vazia|negativ|nao|não|falhou", d):
        return False
    if re.search(r"prenh|cheia|positiv|sim|confirm", d):
        return True
    return None


def calendario_partos(reproducao: pd.DataFrame, hoje: date | None = None) -> pd.DataFrame:
    """Parto previsto (cobertura + 283 dias) e secagem sugerida (60 dias antes) para quem não está vazia."""
    hoje = hoje or date.today()
    linhas = []
    for _, r in reproducao.iterrows():
        cob = ler_data(r.get("Data da cobertura ou IA"))
        b = _txt(r.get("Brinco"))
        if not cob or not b:
            continue
        prenhe = _prenhe(r.get("Diagnóstico"))
        if prenhe is False:
            continue
        parto = cob + timedelta(days=GESTACAO_DIAS)
        secagem = parto - timedelta(days=SECAGEM_ANTES_DIAS)
        linhas.append({"Brinco": b, "Cobertura/IA": fmt_data(cob),
                       "Diagnóstico": "Prenhe" if prenhe else "A confirmar",
                       "Secagem sugerida": fmt_data(secagem), "Parto previsto": fmt_data(parto),
                       "Faltam (dias)": (parto - hoje).days})
    df = pd.DataFrame(linhas, columns=["Brinco", "Cobertura/IA", "Diagnóstico", "Secagem sugerida",
                                        "Parto previsto", "Faltam (dias)"])
    return df.sort_values("Faltam (dias)").reset_index(drop=True) if len(df) else df


def vazias(reproducao: pd.DataFrame) -> list[str]:
    return [_txt(r.get("Brinco")) for _, r in reproducao.iterrows()
            if _txt(r.get("Brinco")) and _prenhe(r.get("Diagnóstico")) is False]


# ---------------------------------------------------------------- resumo e alertas
def resumo(tab: dict, hoje: date | None = None, area_ha: float = 0.0) -> dict:
    hoje = hoje or date.today()
    animais = com_algo(tab["animais"])
    animais = animais[animais["Brinco"].map(_txt) != ""] if len(animais) else animais
    por_cat: dict[str, int] = {}
    for c in animais["Categoria"].map(_txt) if len(animais) else []:
        por_cat[c or "Sem categoria"] = por_cat.get(c or "Sem categoria", 0) + 1
    gp = ganho_de_peso(tab["pesagens"])
    gmds = [g for g in gp["GMD (kg/dia)"] if g is not None and pd.notna(g)]
    peso_total = float(gp["Último peso (kg)"].sum()) if len(gp) else 0.0
    ua = peso_total / KG_POR_UA
    ag = agenda_sanidade(tab["sanidade"], hoje)
    cal = calendario_partos(tab["reproducao"], hoje)
    return {
        "animais": len(animais),
        "por_categoria": por_cat,
        "gmd_medio": sum(gmds) / len(gmds) if gmds else None,
        "pesados": len(gp),
        "ua": ua,
        "lotacao": ua / area_ha if area_ha > 0 else None,
        "doses_atrasadas": int((ag["Situação"] == "Atrasada").sum()) if len(ag) else 0,
        "doses_proximas": int(ag["Situação"].isin(["Esta semana", "Em breve"]).sum()) if len(ag) else 0,
        "partos_30": int(((cal["Faltam (dias)"] >= -5) & (cal["Faltam (dias)"] <= 30)).sum()) if len(cal) else 0,
        "vazias": len(vazias(tab["reproducao"])),
    }


def alertas(tab: dict, hoje: date | None = None) -> list[tuple[str, str]]:
    """Lista de (ícone, texto) com o que precisa de atenção no curral."""
    hoje = hoje or date.today()
    saida = []
    ag = agenda_sanidade(tab["sanidade"], hoje)
    for _, r in ag.iterrows():
        if r["Situação"] == "Atrasada":
            saida.append(("🔴", f"{r['Manejo'] or 'Dose'} de {r['Brinco ou lote']} atrasada desde {r['Próxima dose']}."))
        elif r["Situação"] in ("Esta semana", "Em breve"):
            saida.append(("🟡", f"{r['Manejo'] or 'Dose'} de {r['Brinco ou lote']} em {r['Próxima dose']} "
                                f"(faltam {r['Faltam (dias)']} dias)."))
    cal = calendario_partos(tab["reproducao"], hoje)
    for _, r in cal.iterrows():
        f = r["Faltam (dias)"]
        if -5 <= f <= 30:
            saida.append(("🐮", f"Parto previsto da {r['Brinco']} em {r['Parto previsto']}: separe no piquete maternidade."))
        sec = ler_data(r["Secagem sugerida"])
        if sec and 0 <= (sec - hoje).days <= 15:
            saida.append(("🥛", f"Hora de secar a {r['Brinco']} até {r['Secagem sugerida']}."))
    for b in vazias(tab["reproducao"]):
        saida.append(("⚪", f"{b} está vazia: avalie nova cobertura/IATF com o veterinário."))
    gp = ganho_de_peso(tab["pesagens"])
    for _, r in gp.iterrows():
        g = r["GMD (kg/dia)"]
        if g is not None and pd.notna(g) and g < 0:
            saida.append(("📉", f"{r['Brinco']} perdeu peso ({g:.2f} kg/dia): confira comida, água e saúde."))
    return saida


# ---------------------------------------------------------------- planilha
def exportar_excel(tab: dict) -> bytes:
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        for k, aba in ABAS_EXCEL.items():
            com_algo(tab[k]).to_excel(w, sheet_name=aba, index=False)
    return buf.getvalue()


def importar_excel(conteudo: bytes) -> dict:
    abas = pd.read_excel(io.BytesIO(conteudo), sheet_name=None, dtype=str, keep_default_na=False)
    saida = {k: ajustar(abas[nome], COLUNAS[k]) for k, nome in ABAS_EXCEL.items() if nome in abas}
    if not saida:
        raise ValueError("Não achei as abas Animais, Pesagens, Sanidade ou Reprodução na planilha.")
    return saida


def exemplo() -> dict:
    """Um curral de exemplo para a pessoa ver como funciona (datas relativas a hoje)."""
    h = date.today()
    d = lambda dias: fmt_data(h + timedelta(days=dias))  # noqa: E731
    return {
        "animais": pd.DataFrame([
            ["101", "Mimosa", "Vaca em lactação", "Girolando", "F", "10/03/2021", "Lote 1", ""],
            ["102", "Estrela", "Vaca em lactação", "Girolando", "F", "22/08/2020", "Lote 1", ""],
            ["205", "", "Novilha", "Gir leiteiro", "F", "15/01/2024", "Recria", ""],
            ["301", "", "Garrote", "Nelore", "M", "02/09/2024", "Engorda", ""],
        ], columns=COL_ANIMAIS),
        "pesagens": pd.DataFrame([
            ["301", d(-90), "280", ""], ["301", d(-30), "325", ""], ["301", d(-1), "347", ""],
            ["205", d(-60), "310", ""], ["205", d(-2), "338", ""],
        ], columns=COL_PESAGENS),
        "sanidade": pd.DataFrame([
            ["Lote 1", d(-170), "Vermífugo", "", d(10), ""],
            ["Todos", d(-175), "Vacina aftosa/clostridiose", "", d(-3), "Conferir calendário oficial do estado"],
            ["301", d(-20), "Carrapaticida", "", d(25), ""],
        ], columns=COL_SANIDADE),
        "reproducao": pd.DataFrame([
            ["101", d(-265), "Touro Bandido", "Prenhe", ""],
            ["102", d(-120), "Sêmen Gir 123", "Prenhe", ""],
            ["205", d(-40), "IATF", "Vazia", ""],
        ], columns=COL_REPRODUCAO),
    }
