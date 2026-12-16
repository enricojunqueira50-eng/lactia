"""Banco de dados local (SQLite) - nao precisa instalar nada."""

import sqlite3
import unicodedata
from difflib import get_close_matches
from datetime import date
from math import isfinite
from pathlib import Path

from .fechamento import MesFechadoError, garantir_tabelas, mes_fechado

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "lactia.db"


def conectar(caminho=CAMINHO_PADRAO) -> sqlite3.Connection:
    con = sqlite3.connect(caminho)
    con.row_factory = sqlite3.Row
    con.executescript("""
        CREATE TABLE IF NOT EXISTS coletas (
            id INTEGER PRIMARY KEY, data TEXT, produtor TEXT, litros REAL);
        CREATE TABLE IF NOT EXISTS qualidade (
            id INTEGER PRIMARY KEY, data TEXT, produtor TEXT,
            gordura REAL, proteina REAL, ccs REAL, cbt REAL);
        CREATE TABLE IF NOT EXISTS lancamentos (
            id INTEGER PRIMARY KEY, data TEXT, tipo TEXT, descricao TEXT, valor REAL);
        CREATE TABLE IF NOT EXISTS cambio (
            id INTEGER PRIMARY KEY, data TEXT, moeda TEXT, valor REAL);
        CREATE TABLE IF NOT EXISTS produtores (
            nome TEXT PRIMARY KEY COLLATE NOCASE,
            telefone TEXT NOT NULL DEFAULT '',
            fazenda TEXT NOT NULL DEFAULT '',
            rota_coleta TEXT NOT NULL DEFAULT '');
    """)
    colunas_produtores = {
        linha["name"] for linha in con.execute("PRAGMA table_info(produtores)")
    }
    if "rota_coleta" not in colunas_produtores:
        con.execute("ALTER TABLE produtores ADD COLUMN rota_coleta TEXT NOT NULL DEFAULT ''")
        if "rota" in colunas_produtores:
            con.execute("UPDATE produtores SET rota_coleta = rota")
        con.commit()
    garantir_tabelas(con)  # tabelas do fechamento do mes (tarefa 18)
    return con


def _checar_mes_aberto(con: sqlite3.Connection, data_iso: str | None) -> None:
    if mes_fechado(con, data_iso):
        raise MesFechadoError(
            f"O mês {str(data_iso)[:7]} já foi fechado. Reabra o mês na aba Fechamento para alterar.")


def listar_produtores(con: sqlite3.Connection) -> list[dict]:
    linhas = con.execute(
        "SELECT nome, telefone, fazenda, rota_coleta "
        "FROM produtores ORDER BY nome COLLATE NOCASE"
    ).fetchall()
    return [dict(linha) for linha in linhas]


def salvar_produtor(con: sqlite3.Connection, nome: str, telefone: str = "",
                    fazenda: str = "", rota_coleta: str = "") -> bool:
    """Cadastra ou atualiza os dados de um produtor pelo nome."""
    nome = nome.strip()
    if not nome:
        raise ValueError("O nome do produtor não pode ficar vazio.")
    con.execute("""
        INSERT INTO produtores (nome, telefone, fazenda, rota_coleta)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(nome) DO UPDATE SET
            telefone = excluded.telefone,
            fazenda = excluded.fazenda,
            rota_coleta = excluded.rota_coleta
    """, (nome, telefone.strip(), fazenda.strip(), rota_coleta.strip()))
    con.commit()
    return True


def _normalizar_nome(nome: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", nome)
    sem_acento = "".join(c for c in sem_acento if not unicodedata.combining(c))
    return " ".join(sem_acento.casefold().split())


def sugerir_produtor(con: sqlite3.Connection, nome: str) -> str | None:
    """Sugere o produtor cadastrado mais parecido com um nome desconhecido."""
    produtores = listar_produtores(con)
    nomes_normalizados = {_normalizar_nome(p["nome"]): p["nome"] for p in produtores}
    consultado = _normalizar_nome(nome)
    if not consultado:
        return None
    if consultado in nomes_normalizados:
        encontrado = nomes_normalizados[consultado]
        return None if encontrado == nome else encontrado
    correspondencias = get_close_matches(
        consultado, list(nomes_normalizados), n=1, cutoff=0.6)
    return nomes_normalizados[correspondencias[0]] if correspondencias else None


def salvar(con: sqlite3.Connection, registro: dict, quando: str | None = None) -> bool:
    """Salva o resultado do interpretador. Retorna False se nao souber salvar."""
    d = registro.get("data") or quando or date.today().isoformat()
    t = registro.get("tipo")
    if t == "lote":
        # Tarefa 2: varias coletas numa frase so
        for r in registro["registros"]:
            _checar_mes_aberto(con, r.get("data") or quando or d)
        ok = [salvar(con, r, quando) for r in registro["registros"]]
        return all(ok) and bool(ok)
    if t in ("coleta", "qualidade", "despesa", "venda"):
        _checar_mes_aberto(con, d)
    if t == "coleta":
        con.execute("INSERT INTO coletas (data, produtor, litros) VALUES (?,?,?)",
                    (d, registro["produtor"], registro["litros"]))
    elif t == "qualidade":
        con.execute(
            "INSERT INTO qualidade (data, produtor, gordura, proteina, ccs, cbt) VALUES (?,?,?,?,?,?)",
            (d, registro["produtor"], registro.get("gordura"), registro.get("proteina"),
             registro.get("ccs"), registro.get("cbt")))
    elif t in ("despesa", "venda"):
        con.execute("INSERT INTO lancamentos (data, tipo, descricao, valor) VALUES (?,?,?,?)",
                    (d, t, registro["descricao"], registro["valor"]))
    elif t == "cambio":
        con.execute("INSERT INTO cambio (data, moeda, valor) VALUES (?,?,?)",
                    (d, registro["moeda"], registro["valor"]))
    else:
        return False
    con.commit()
    return True


def resumo_produtores(con: sqlite3.Connection) -> list:
    """Litros totais + ultima analise de qualidade de cada produtor."""
    linhas = con.execute("""
        SELECT c.produtor, SUM(c.litros) AS litros,
               q.gordura, q.proteina, q.ccs, q.cbt
        FROM coletas c
        LEFT JOIN qualidade q ON q.id = (
            SELECT id FROM qualidade WHERE produtor = c.produtor ORDER BY id DESC LIMIT 1)
        GROUP BY c.produtor
        ORDER BY litros DESC
    """).fetchall()
    return [dict(l) for l in linhas]


def listar_historico(con: sqlite3.Connection) -> list[dict]:
    """Lista coletas, analises de qualidade e despesas para revisao."""
    linhas = con.execute("""
        SELECT id, 'coleta' AS tipo, data, produtor, litros,
               NULL AS gordura, NULL AS proteina, NULL AS ccs, NULL AS cbt,
               NULL AS descricao, NULL AS valor
        FROM coletas
        UNION ALL
        SELECT id, 'qualidade' AS tipo, data, produtor, NULL AS litros,
               gordura, proteina, ccs, cbt, NULL AS descricao, NULL AS valor
        FROM qualidade
        UNION ALL
        SELECT id, 'despesa' AS tipo, data, NULL AS produtor, NULL AS litros,
               NULL AS gordura, NULL AS proteina, NULL AS ccs, NULL AS cbt,
               descricao, valor
        FROM lancamentos
        WHERE tipo = 'despesa'
        ORDER BY data DESC, id DESC
    """).fetchall()
    return [dict(linha) for linha in linhas]


_TABELAS_HISTORICO = {
    "coleta": ("coletas", {"data", "produtor", "litros"}),
    "qualidade": ("qualidade", {"data", "produtor", "gordura", "proteina", "ccs", "cbt"}),
    "despesa": ("lancamentos", {"data", "descricao", "valor"}),
}


def _validar_id(registro_id: int) -> int:
    if isinstance(registro_id, bool) or not isinstance(registro_id, int) or registro_id <= 0:
        raise ValueError("O ID do registro deve ser um inteiro positivo.")
    return registro_id


def _validar_campos(tipo: str, dados: dict) -> tuple[str, dict]:
    if tipo not in _TABELAS_HISTORICO:
        raise ValueError("Tipo de registro inválido para o histórico.")
    tabela, permitidos = _TABELAS_HISTORICO[tipo]
    if not isinstance(dados, dict) or not dados:
        raise ValueError("Informe os campos que deseja atualizar.")
    desconhecidos = set(dados) - permitidos
    if desconhecidos:
        raise ValueError(f"Campos não permitidos para {tipo}: {', '.join(sorted(desconhecidos))}.")

    valores = {}
    for campo, valor in dados.items():
        if campo == "data":
            try:
                valores[campo] = date.fromisoformat(str(valor)).isoformat()
            except (TypeError, ValueError) as exc:
                raise ValueError("A data deve estar no formato AAAA-MM-DD.") from exc
        elif campo in ("produtor", "descricao"):
            texto = str(valor).strip() if valor is not None else ""
            if not texto:
                raise ValueError(f"O campo {campo} não pode ficar vazio.")
            valores[campo] = texto
        elif valor is None:
            if tipo != "qualidade":
                raise ValueError(f"O campo {campo} não pode ficar vazio.")
            valores[campo] = None
        else:
            try:
                numero = float(valor)
            except (TypeError, ValueError) as exc:
                raise ValueError(f"O campo {campo} deve ser numérico.") from exc
            if not isfinite(numero):
                raise ValueError(f"O campo {campo} deve ser um número finito.")
            if campo == "litros" and numero <= 0:
                raise ValueError("Os litros devem ser maiores que zero.")
            if campo == "valor" and numero < 0:
                raise ValueError("O valor da despesa não pode ser negativo.")
            valores[campo] = numero
    return tabela, valores


def _data_do_registro(con: sqlite3.Connection, tabela: str, registro_id: int) -> str | None:
    linha = con.execute(f"SELECT data FROM {tabela} WHERE id = ?", (registro_id,)).fetchone()
    return linha[0] if linha else None


def atualizar(con: sqlite3.Connection, tipo: str, registro_id: int, dados: dict) -> bool:
    """Atualiza campos permitidos de uma coleta, analise ou despesa."""
    registro_id = _validar_id(registro_id)
    tabela, valores = _validar_campos(tipo, dados)
    _checar_mes_aberto(con, _data_do_registro(con, tabela, registro_id))
    _checar_mes_aberto(con, valores.get("data"))
    colunas = ", ".join(f"{campo} = ?" for campo in valores)
    cursor = con.execute(
        f"UPDATE {tabela} SET {colunas} WHERE id = ?"
        + (" AND tipo = 'despesa'" if tipo == "despesa" else ""),
        (*valores.values(), registro_id),
    )
    con.commit()
    return cursor.rowcount > 0


def apagar(con: sqlite3.Connection, tipo: str, registro_id: int) -> bool:
    """Apaga um registro do tipo indicado, sem afetar outras tabelas."""
    registro_id = _validar_id(registro_id)
    if tipo not in _TABELAS_HISTORICO:
        raise ValueError("Tipo de registro inválido para o histórico.")
    tabela, _ = _TABELAS_HISTORICO[tipo]
    _checar_mes_aberto(con, _data_do_registro(con, tabela, registro_id))
    cursor = con.execute(
        f"DELETE FROM {tabela} WHERE id = ?"
        + (" AND tipo = 'despesa'" if tipo == "despesa" else ""),
        (registro_id,),
    )
    con.commit()
    return cursor.rowcount > 0


def ultimo_cambio(con: sqlite3.Connection, moeda: str = "USD") -> float | None:
    l = con.execute("SELECT valor FROM cambio WHERE moeda = ? ORDER BY id DESC LIMIT 1",
                    (moeda,)).fetchone()
    return l["valor"] if l else None
