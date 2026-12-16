"""AgroScore (experimental): pontuação de 0 a 1000 em 5 pilares.

    Pilar                       Peso  O que olha
    Saúde financeira             30%  margem e cobertura da dívida (DSCR) com o crédito pedido
    Capacidade produtiva         20%  tendência de produção em 3 anos e diversificação
    Histórico de pagamentos      20%  atrasos nos últimos 12 meses e restrições
    Segurança patrimonial        15%  dívida sobre patrimônio (LTV) e cobertura do pedido
    Resistência a riscos         15%  caixa sob estresse, seguro, irrigação e clima da região

Regras transparentes (cada ponto tem um motivo) para o analista poder explicar
e contestar. NÃO usa dados pessoais sensíveis. Antes de uso comercial o modelo
precisa ser validado com dados reais de inadimplência e revisado juridicamente.
"""

from __future__ import annotations

from . import financas, riscos
from .formato import numero, pct

PESOS = {"Saúde financeira": 0.30, "Capacidade produtiva": 0.20, "Histórico de pagamentos": 0.20,
         "Segurança patrimonial": 0.15, "Resistência a riscos": 0.15}

FAIXAS = [  # (mínimo, letra, nome)
    (800, "A", "Baixo risco"),
    (650, "B", "Risco moderado-baixo"),
    (500, "C", "Risco moderado"),
    (350, "D", "Risco alto"),
    (0, "E", "Risco muito alto"),
]


def _escala(x: float, ruim: float, bom: float) -> float:
    """Leva x para 0..100 em linha reta entre o valor 'ruim' (0) e o 'bom' (100)."""
    if bom == ruim:
        return 100.0
    v = (x - ruim) / (bom - ruim) * 100
    return max(0.0, min(100.0, v))


def faixa(score: int) -> tuple[str, str]:
    for minimo, letra, nome in FAIXAS:
        if score >= minimo:
            return letra, nome
    return "E", "Risco muito alto"


def calcular(prod: dict, precos: dict) -> dict:
    motivos_bons, motivos_ruins = [], []
    pedido = financas.analisar_pedido(prod, precos)
    extra = pedido.get("parcela_anual", 0.0)
    ind = financas.indicadores(prod, precos, parcela_extra_anual=extra)

    # 1. Saúde financeira
    p_margem = _escala(ind["margem"], 0.0, 0.25)
    dscr = ind["dscr"] if ind["dscr"] != float("inf") else 5.0
    p_dscr = _escala(dscr, 0.8, 2.0)
    saude = 0.4 * p_margem + 0.6 * p_dscr
    (motivos_bons if dscr >= financas.DSCR_ALVO else motivos_ruins).append(
        f"Cobertura da dívida (DSCR) de {numero(dscr, 2)}x com o crédito pedido "
        f"({'acima' if dscr >= financas.DSCR_ALVO else 'abaixo'} do alvo de {numero(financas.DSCR_ALVO, 1)}x).")
    if ind["margem"] < 0.08:
        motivos_ruins.append(f"Margem apertada: sobra {pct(ind['margem'])} da receita depois dos custos.")
    elif ind["margem"] >= 0.18:
        motivos_bons.append(f"Boa margem: {pct(ind['margem'])} da receita vira caixa.")

    # 2. Capacidade produtiva
    tend = financas.tendencia_producao(prod, precos)
    n_prod = len(prod.get("producao", []))
    produtiva = 0.75 * _escala(tend, -0.08, 0.06) + 0.25 * (100 if n_prod >= 2 else 60)
    if tend >= 0.03:
        motivos_bons.append(f"Produção crescendo {pct(tend, 1)} ao ano nos últimos anos.")
    elif tend < 0:
        motivos_ruins.append(f"Produção caindo {pct(abs(tend), 1)} ao ano nos últimos anos.")
    if n_prod >= 2:
        motivos_bons.append("Atividades diversificadas reduzem a dependência de um só preço.")

    # 3. Histórico de pagamentos
    pag = prod.get("pagamentos", {})
    historico = 100 - 12 * pag.get("atrasos_12m", 0) - 0.4 * pag.get("maior_atraso_dias", 0)
    if pag.get("restricao"):
        historico -= 35
        motivos_ruins.append("Possui restrição de crédito ativa.")
    historico = max(0.0, min(100.0, historico))
    if pag.get("atrasos_12m", 0) == 0:
        motivos_bons.append("Nenhum atraso de pagamento nos últimos 12 meses.")
    else:
        motivos_ruins.append(f"{pag['atrasos_12m']} pagamento(s) em atraso nos últimos 12 meses "
                             f"(maior atraso: {pag.get('maior_atraso_dias', 0)} dias).")

    # 4. Segurança patrimonial
    valor_ped = (prod.get("pedido") or {}).get("valor", 0)
    ltv_depois = (ind["divida_total"] + valor_ped) / ind["patrimonio"] if ind["patrimonio"] else 1.0
    patrimonial = _escala(ltv_depois, 0.6, 0.1)
    (motivos_bons if ltv_depois <= 0.3 else motivos_ruins).append(
        f"Dívidas (com o pedido) somam {pct(ltv_depois)} do patrimônio.")

    # 5. Resistência a riscos
    cen = riscos.cenarios(prod, precos)
    estresse = [5.0 if d == float("inf") else float(d) for d in cen["dscr"].iloc[1:]]
    dscr_medio = sum(estresse) / len(estresse)          # média dos 4 cenários de estresse
    dscr_combinado = estresse[-1]
    prot = prod.get("protecao", {})
    resistencia = 0.6 * _escala(dscr_medio, 0.3, 1.5)
    resistencia += 15 if prot.get("seguro_rural") else 0
    resistencia += 15 if prot.get("irrigacao") else 0
    resistencia += {"baixo": 10, "medio": 5, "alto": 0}.get(prot.get("risco_climatico", "medio"), 5)
    resistencia = min(100.0, resistencia)
    if dscr_combinado < 1.0:
        motivos_ruins.append("No cenário combinado (preço baixo + seca + custos altos) o caixa não paga as parcelas.")
    else:
        motivos_bons.append("Mesmo no cenário combinado de estresse o caixa ainda paga as parcelas.")
    if not prot.get("seguro_rural"):
        motivos_ruins.append("Sem seguro rural.")

    pilares = {"Saúde financeira": saude, "Capacidade produtiva": produtiva,
               "Histórico de pagamentos": historico, "Segurança patrimonial": patrimonial,
               "Resistência a riscos": resistencia}
    score = round(sum(PESOS[k] * v for k, v in pilares.items()) * 10)
    letra, nome = faixa(score)
    return {"score": score, "faixa": letra, "faixa_nome": nome,
            "pilares": {k: round(v, 1) for k, v in pilares.items()},
            "pontos_fortes": motivos_bons, "pontos_de_atencao": motivos_ruins,
            "indicadores": ind, "pedido": pedido}


def sugestao(resultado: dict) -> tuple[str, str]:
    """Sugestão para o comitê (não é decisão). Devolve (rótulo, explicação)."""
    s, ped = resultado["score"], resultado["pedido"]
    cabe = ped.get("cabe", False)
    if s >= 650 and cabe:
        return "Favorável", "Indicadores e caixa suportam o crédito pedido nas condições informadas."
    if s >= 500 or cabe:
        cap = ped.get("capacidade", {}).get("credito_max", 0)
        return ("Favorável com ajustes",
                "Avaliar prazo maior, carência, garantias adicionais ou valor menor"
                + (f" (capacidade estimada: até R$ {cap:,.0f})".replace(",", ".") if cap else "") + ".")
    return "Desfavorável no momento", ("O caixa projetado não cobre as parcelas com folga. "
                                       "Sugere-se reestruturar dívidas e reavaliar em 6 meses.")
