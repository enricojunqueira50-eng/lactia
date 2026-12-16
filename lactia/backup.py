"""Backup do banco de dados (lactia.db).

- backup_diario(): faz 1 copia por dia, automaticamente, ao abrir o painel.
- fazer_backup(): copia na hora (botao "Fazer backup agora").
- Guarda so as ultimas MANTER copias, na pasta backups/.

Usa a API de backup do SQLite, que copia com seguranca mesmo com o
painel aberto.
"""

import sqlite3
from datetime import datetime
from pathlib import Path

MANTER = 30


def pasta_backups(caminho_db: Path) -> Path:
    return Path(caminho_db).resolve().parent / "backups"


def listar_backups(caminho_db: Path) -> list[Path]:
    pasta = pasta_backups(caminho_db)
    if not pasta.exists():
        return []
    return sorted(pasta.glob(f"{Path(caminho_db).stem}_*.db"))


def fazer_backup(caminho_db: Path, manter: int = MANTER, agora: datetime | None = None) -> Path | None:
    """Copia o banco para backups/lactia_AAAA-MM-DD_HHMMSS.db. None se nao houver banco."""
    caminho_db = Path(caminho_db)
    if not caminho_db.exists():
        return None
    agora = agora or datetime.now()
    pasta = pasta_backups(caminho_db)
    pasta.mkdir(exist_ok=True)
    destino = pasta / f"{caminho_db.stem}_{agora:%Y-%m-%d_%H%M%S}.db"

    origem = sqlite3.connect(caminho_db)
    copia = sqlite3.connect(destino)
    try:
        origem.backup(copia)
    finally:
        copia.close()
        origem.close()

    for antigo in listar_backups(caminho_db)[:-manter]:
        antigo.unlink(missing_ok=True)
    return destino


def backup_diario(caminho_db: Path, agora: datetime | None = None) -> Path | None:
    """Faz backup so se ainda nao houver um de hoje."""
    agora = agora or datetime.now()
    hoje = f"{Path(caminho_db).stem}_{agora:%Y-%m-%d}_"
    if any(b.name.startswith(hoje) for b in listar_backups(caminho_db)):
        return None
    return fazer_backup(caminho_db, agora=agora)
