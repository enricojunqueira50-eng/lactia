"""Ficha do produtor rural e carteira de demonstração (dados e instituições 100% fictícios).

Cada produtor é um dicionário simples (fácil de salvar em JSON e, no futuro,
num banco de dados como o Supabase). Campos principais:

    id, nome, documento, municipio, uf, atividade, area_ha, rebanho
    producao:  lista de {"produto": "leite"|"soja"|"milho"|"boi",
                         "volume_anual": float,          # litros, sacas ou arrobas
                         "historico": [ano-2, ano-1, ano atual]}
    custos:    {"insumos_anual", "fixo_anual", "retirada_anual"}
    dividas:   lista de {"credor", "tipo", "saldo", "taxa_aa", "parcela_anual",
                         "periodicidade": "mensal"|"anual", "mes_vencimento"}
    patrimonio: {"terra", "maquinas", "rebanho", "outros"}
    pagamentos: {"atrasos_12m", "maior_atraso_dias", "restricao"}
    protecao:  {"seguro_rural", "irrigacao", "risco_climatico": "baixo"|"medio"|"alto"}
    caixa_inicial
    pedido:    {"valor", "finalidade", "prazo_meses", "taxa_aa", "carencia_meses", "sistema"}
    consentimento_lgpd: bool

O AgroScore NÃO usa idade, sexo, cor, religião ou qualquer dado pessoal sensível:
só dados produtivos, financeiros e de risco da atividade.
"""

from __future__ import annotations

import copy
import json
import os

PRODUTOS = {
    "leite": {"nome": "Leite", "unidade": "L"},
    "soja": {"nome": "Soja", "unidade": "sc"},
    "milho": {"nome": "Milho", "unidade": "sc"},
    "boi": {"nome": "Boi gordo", "unidade": "@"},
}

ATIVIDADES = ["Pecuária leiteira", "Soja e milho", "Pecuária de corte", "Misto (lavoura e pecuária)"]

# Distribuição da receita ao longo do ano (jan..dez). Leite entra todo mês;
# grãos entram na colheita; boi concentra na entressafra.
SAZONALIDADE = {
    "leite": [8.6, 8.3, 8.6, 8.4, 8.0, 7.6, 7.7, 7.9, 8.1, 8.6, 8.9, 9.3],
    "soja": [0, 25, 45, 25, 5, 0, 0, 0, 0, 0, 0, 0],
    "milho": [0, 0, 0, 0, 0, 20, 40, 30, 10, 0, 0, 0],
    "boi": [6, 6, 7, 8, 9, 10, 11, 11, 10, 8, 7, 7],
}


def _p(produto, volume, historico):
    return {"produto": produto, "volume_anual": volume, "historico": historico}


def _d(credor, tipo, saldo, taxa, parcela, periodicidade="mensal", mes=None):
    return {"credor": credor, "tipo": tipo, "saldo": saldo, "taxa_aa": taxa,
            "parcela_anual": parcela, "periodicidade": periodicidade, "mes_vencimento": mes}


CARTEIRA_DEMO = [
    {"id": "P001", "nome": "Fazenda Boa Esperança", "documento": "***.482.***-10",
     "municipio": "Patos de Minas", "uf": "MG", "atividade": "Pecuária leiteira",
     "area_ha": 180, "rebanho": 260,
     "producao": [_p("leite", 1_825_000, [1_610_000, 1_720_000, 1_825_000])],
     "custos": {"insumos_anual": 2_650_000, "fixo_anual": 1_020_000, "retirada_anual": 240_000},
     "dividas": [_d("Cooperativa de crédito Vale Verde", "Investimento - ordenha", 420_000, 0.085, 132_000),
                 _d("Fornecedor de ração", "Fornecedor", 85_000, 0.0, 85_000)],
     "patrimonio": {"terra": 7_200_000, "maquinas": 950_000, "rebanho": 1_560_000, "outros": 300_000},
     "pagamentos": {"atrasos_12m": 0, "maior_atraso_dias": 0, "restricao": False},
     "protecao": {"seguro_rural": True, "irrigacao": False, "risco_climatico": "baixo"},
     "caixa_inicial": 180_000,
     "pedido": {"valor": 500_000, "finalidade": "Compra de 40 novilhas e ampliação do galpão",
                "prazo_meses": 60, "taxa_aa": 0.10, "carencia_meses": 6, "sistema": "Price"},
     "consentimento_lgpd": True},

    {"id": "P002", "nome": "Sítio São José", "documento": "***.913.***-27",
     "municipio": "Castro", "uf": "PR", "atividade": "Pecuária leiteira",
     "area_ha": 42, "rebanho": 75,
     "producao": [_p("leite", 410_000, [452_000, 430_000, 410_000])],
     "custos": {"insumos_anual": 600_000, "fixo_anual": 220_000, "retirada_anual": 96_000},
     "dividas": [_d("Banco Rural Brasil", "Custeio", 160_000, 0.12, 96_000),
                 _d("Cartão e cheque especial", "Capital de giro", 38_000, 0.45, 30_000)],
     "patrimonio": {"terra": 1_350_000, "maquinas": 180_000, "rebanho": 380_000, "outros": 40_000},
     "pagamentos": {"atrasos_12m": 3, "maior_atraso_dias": 45, "restricao": False},
     "protecao": {"seguro_rural": False, "irrigacao": False, "risco_climatico": "medio"},
     "caixa_inicial": 12_000,
     "pedido": {"valor": 150_000, "finalidade": "Tanque de resfriamento e capital de giro",
                "prazo_meses": 48, "taxa_aa": 0.12, "carencia_meses": 0, "sistema": "Price"},
     "consentimento_lgpd": True},

    {"id": "P003", "nome": "Fazenda Santa Clara", "documento": "12.***.***/0001-55",
     "municipio": "Sorriso", "uf": "MT", "atividade": "Soja e milho",
     "area_ha": 1_400, "rebanho": 0,
     "producao": [_p("soja", 86_000, [79_000, 82_000, 86_000]),
                  _p("milho", 112_000, [98_000, 105_000, 112_000])],
     "custos": {"insumos_anual": 12_200_000, "fixo_anual": 2_400_000, "retirada_anual": 480_000},
     "dividas": [_d("Banco Rural Brasil", "Investimento - plantadeira", 1_900_000, 0.09, 520_000, "anual", 4),
                 _d("Trading (barter)", "Custeio", 1_200_000, 0.11, 1_200_000, "anual", 3)],
     "patrimonio": {"terra": 42_000_000, "maquinas": 6_800_000, "rebanho": 0, "outros": 1_100_000},
     "pagamentos": {"atrasos_12m": 0, "maior_atraso_dias": 0, "restricao": False},
     "protecao": {"seguro_rural": True, "irrigacao": False, "risco_climatico": "medio"},
     "caixa_inicial": 950_000,
     "pedido": {"valor": 2_000_000, "finalidade": "Armazém graneleiro na fazenda",
                "prazo_meses": 96, "taxa_aa": 0.095, "carencia_meses": 12, "sistema": "SAC"},
     "consentimento_lgpd": True},

    {"id": "P004", "nome": "Fazenda Rio Verde", "documento": "***.207.***-81",
     "municipio": "Cuiabá", "uf": "MT", "atividade": "Pecuária de corte",
     "area_ha": 2_100, "rebanho": 1_850,
     "producao": [_p("boi", 14_200, [13_100, 13_800, 14_200])],
     "custos": {"insumos_anual": 3_300_000, "fixo_anual": 1_250_000, "retirada_anual": 300_000},
     "dividas": [_d("Banco Regional do Norte", "Investimento - pastagem", 850_000, 0.08, 210_000, "anual", 9)],
     "patrimonio": {"terra": 31_000_000, "maquinas": 1_200_000, "rebanho": 6_400_000, "outros": 500_000},
     "pagamentos": {"atrasos_12m": 1, "maior_atraso_dias": 12, "restricao": False},
     "protecao": {"seguro_rural": False, "irrigacao": False, "risco_climatico": "medio"},
     "caixa_inicial": 420_000,
     "pedido": {"valor": 1_200_000, "finalidade": "Recuperação de 600 ha de pastagem e cercas",
                "prazo_meses": 84, "taxa_aa": 0.085, "carencia_meses": 24, "sistema": "SAC"},
     "consentimento_lgpd": True},

    {"id": "P005", "nome": "Estância Três Irmãos", "documento": "***.655.***-03",
     "municipio": "Rio Verde", "uf": "GO", "atividade": "Misto (lavoura e pecuária)",
     "area_ha": 620, "rebanho": 310,
     "producao": [_p("leite", 980_000, [900_000, 950_000, 980_000]),
                  _p("soja", 21_000, [23_500, 22_000, 21_000]),
                  _p("milho", 26_000, [24_000, 25_500, 26_000])],
     "custos": {"insumos_anual": 3_900_000, "fixo_anual": 1_150_000, "retirada_anual": 260_000},
     "dividas": [_d("Cooperativa Campo Forte", "Investimento - trator", 640_000, 0.095, 168_000),
                 _d("Banco Horizonte", "Custeio", 900_000, 0.13, 900_000, "anual", 3)],
     "patrimonio": {"terra": 12_400_000, "maquinas": 1_900_000, "rebanho": 1_700_000, "outros": 350_000},
     "pagamentos": {"atrasos_12m": 1, "maior_atraso_dias": 20, "restricao": False},
     "protecao": {"seguro_rural": True, "irrigacao": True, "risco_climatico": "medio"},
     "caixa_inicial": 260_000,
     "pedido": {"valor": 800_000, "finalidade": "Pivô central de irrigação (60 ha)",
                "prazo_meses": 72, "taxa_aa": 0.10, "carencia_meses": 12, "sistema": "Price"},
     "consentimento_lgpd": True},

    {"id": "P006", "nome": "Fazenda Serra Azul", "documento": "***.338.***-66",
     "municipio": "Chapecó", "uf": "SC", "atividade": "Pecuária leiteira",
     "area_ha": 65, "rebanho": 110,
     "producao": [_p("leite", 520_000, [610_000, 570_000, 520_000])],
     "custos": {"insumos_anual": 920_000, "fixo_anual": 360_000, "retirada_anual": 110_000},
     "dividas": [_d("Banco Horizonte", "Investimento - robô de ordenha", 980_000, 0.14, 310_000),
                 _d("Fornecedor de ração", "Fornecedor", 140_000, 0.0, 140_000)],
     "patrimonio": {"terra": 1_600_000, "maquinas": 1_100_000, "rebanho": 520_000, "outros": 60_000},
     "pagamentos": {"atrasos_12m": 5, "maior_atraso_dias": 75, "restricao": True},
     "protecao": {"seguro_rural": False, "irrigacao": False, "risco_climatico": "alto"},
     "caixa_inicial": 5_000,
     "pedido": {"valor": 300_000, "finalidade": "Renegociação de dívidas e capital de giro",
                "prazo_meses": 60, "taxa_aa": 0.13, "carencia_meses": 6, "sistema": "Price"},
     "consentimento_lgpd": True},
]


def produto_principal(prod: dict) -> str:
    """Produto que mais pesa na fazenda (pelo volume histórico mais recente)."""
    return prod["producao"][0]["produto"] if prod.get("producao") else "leite"


def novo_produtor(**campos) -> dict:
    """Cria uma ficha com valores padrão, para o formulário de cadastro."""
    base = {
        "id": "", "nome": "", "documento": "", "municipio": "", "uf": "", "atividade": ATIVIDADES[0],
        "area_ha": 0, "rebanho": 0, "producao": [],
        "custos": {"insumos_anual": 0, "fixo_anual": 0, "retirada_anual": 0},
        "dividas": [], "patrimonio": {"terra": 0, "maquinas": 0, "rebanho": 0, "outros": 0},
        "pagamentos": {"atrasos_12m": 0, "maior_atraso_dias": 0, "restricao": False},
        "protecao": {"seguro_rural": False, "irrigacao": False, "risco_climatico": "medio"},
        "caixa_inicial": 0,
        "pedido": {"valor": 0, "finalidade": "", "prazo_meses": 60, "taxa_aa": 0.10,
                   "carencia_meses": 0, "sistema": "Price"},
        "consentimento_lgpd": False,
    }
    base.update(campos)
    return base


class Carteira:
    """Guarda os produtores: os de demonstração + os cadastrados (num arquivo JSON local).

    No site público os cadastrados somem quando o app reinicia. Para uso real,
    troque o JSON por um banco de dados (veja TAREFAS.md).
    """

    def __init__(self, caminho: str | None = "dados/carteira.json", com_demo: bool = True):
        self.caminho = caminho
        self.demo = copy.deepcopy(CARTEIRA_DEMO) if com_demo else []
        self.cadastrados: list[dict] = self._ler()

    def _ler(self) -> list[dict]:
        if self.caminho and os.path.exists(self.caminho):
            try:
                with open(self.caminho, encoding="utf-8") as f:
                    return json.load(f)
            except (OSError, ValueError):
                return []
        return []

    def _gravar(self) -> None:
        if not self.caminho:
            return
        try:
            os.makedirs(os.path.dirname(self.caminho) or ".", exist_ok=True)
            with open(self.caminho, "w", encoding="utf-8") as f:
                json.dump(self.cadastrados, f, ensure_ascii=False, indent=1)
        except OSError:
            pass  # sem disco gravável (ex.: alguns servidores): fica só na memória

    def todos(self) -> list[dict]:
        return self.cadastrados + self.demo

    def buscar(self, pid: str) -> dict | None:
        return next((p for p in self.todos() if p["id"] == pid), None)

    def proximo_id(self) -> str:
        usados = {p["id"] for p in self.todos()}
        n = 1
        while f"C{n:03d}" in usados:
            n += 1
        return f"C{n:03d}"

    def adicionar(self, prod: dict) -> dict:
        if not prod.get("consentimento_lgpd"):
            raise ValueError("Cadastro exige a autorização do produtor (LGPD).")
        if not prod.get("nome"):
            raise ValueError("Informe o nome da fazenda ou do produtor.")
        prod = copy.deepcopy(prod)
        prod["id"] = prod.get("id") or self.proximo_id()
        self.cadastrados.insert(0, prod)
        self._gravar()
        return prod

    def remover(self, pid: str) -> bool:
        antes = len(self.cadastrados)
        self.cadastrados = [p for p in self.cadastrados if p["id"] != pid]
        self._gravar()
        return len(self.cadastrados) < antes
