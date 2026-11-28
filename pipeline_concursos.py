"""Pipeline demonstrativo de concursos públicos. Dados integralmente fictícios.

Execute: python pipeline_concursos.py
A demonstração usa SQLite em memória e não requer dependências externas.
Referência conceitual: github.com/DataTalksClub/data-engineering-zoomcamp
"""

import json
import sqlite3
from datetime import date
from hashlib import sha256

SCHEMA = """
CREATE TABLE lote (
    id TEXT PRIMARY KEY,
    entradas INTEGER NOT NULL CHECK (entradas >= 0)
);
CREATE TABLE ato (
    chave TEXT NOT NULL CHECK (length(chave) > 0),
    versao INTEGER NOT NULL CHECK (versao > 0),
    orgao TEXT NOT NULL CHECK (length(orgao) > 0),
    publicado_em TEXT NOT NULL,
    lote_id TEXT NOT NULL REFERENCES lote(id),
    PRIMARY KEY (chave, versao)
);
CREATE TABLE rejeicao (
    lote_id TEXT NOT NULL REFERENCES lote(id),
    linha INTEGER NOT NULL,
    motivo TEXT NOT NULL,
    PRIMARY KEY (lote_id, linha)
);
CREATE VIEW ato_vigente AS
SELECT a.* FROM ato a
WHERE a.versao = (SELECT MAX(b.versao) FROM ato b WHERE b.chave = a.chave);
"""


def normalizar(registro):
    chave, versao, orgao, publicado_em = registro
    if not isinstance(chave, str) or not isinstance(orgao, str):
        raise ValueError("Chave e órgão devem ser textos")
    if not chave.strip() or not orgao.strip() or type(versao) is not int or versao < 1:
        raise ValueError("Chave, órgão ou versão inválida")
    if not isinstance(publicado_em, str):
        raise ValueError("Data inválida")
    try:
        data = date.fromisoformat(publicado_em).isoformat()
    except ValueError as error:
        raise ValueError("Data inválida") from error
    return chave.strip(), versao, orgao.strip(), data


def carregar(db, registros):
    serializado = json.dumps(registros, ensure_ascii=False, separators=(",", ":"))
    lote = sha256(serializado.encode()).hexdigest()
    aceitos = duplicados = rejeitados = 0
    with db:
        cursor = db.execute(
            "INSERT INTO lote VALUES (?, ?) ON CONFLICT(id) DO NOTHING",
            (lote, len(registros)),
        )
        if not cursor.rowcount:
            return {"status": "lote_repetido", "entradas": len(registros)}
        for linha, registro in enumerate(registros, 1):
            try:
                chave, versao, orgao, data = normalizar(registro)
                existente = db.execute(
                    "SELECT orgao, publicado_em FROM ato WHERE chave = ? AND versao = ?",
                    (chave, versao),
                ).fetchone()
                if existente is None:
                    db.execute("INSERT INTO ato VALUES (?, ?, ?, ?, ?)",
                               (chave, versao, orgao, data, lote))
                    aceitos += 1
                elif existente == (orgao, data):
                    duplicados += 1
                else:
                    raise ValueError("Conteúdo divergente para chave e versão existentes")
            except (ValueError, TypeError) as error:
                db.execute("INSERT INTO rejeicao VALUES (?, ?, ?)", (lote, linha, str(error)))
                rejeitados += 1
    return {
        "status": "carregado",
        "entradas": len(registros),
        "aceitos": aceitos,
        "duplicados": duplicados,
        "rejeitados": rejeitados,
    }


def demonstrar():
    with sqlite3.connect(":memory:") as db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        inicial = [
            ("ATO-FICTICIO-001", 1, "Órgão A", "2026-03-10"),
            ("ATO-FICTICIO-002", 1, "Órgão B", "2026-03-11"),
            ("ATO-FICTICIO-003", 1, "Órgão C", "2026-02-31"),
        ]
        seguinte = [
            inicial[0],
            ("ATO-FICTICIO-001", 2, "Órgão A", "2026-03-12"),
            ("ATO-FICTICIO-002", 1, "Órgão D", "2026-03-11"),
        ]
        primeiro = carregar(db, inicial)
        replay = carregar(db, inicial)
        segundo = carregar(db, seguinte)
        assert (primeiro["aceitos"], primeiro["rejeitados"]) == (2, 1)
        assert replay["status"] == "lote_repetido"
        assert (segundo["aceitos"], segundo["duplicados"], segundo["rejeitados"]) == (1, 1, 1)
        for resultado in (primeiro, segundo):
            assert resultado["entradas"] == sum(resultado[c] for c in
                                                ("aceitos", "duplicados", "rejeitados"))
        assert db.execute("SELECT COUNT(*) FROM ato").fetchone() == (3,)
        assert db.execute("SELECT COUNT(*) FROM rejeicao").fetchone() == (2,)
        assert db.execute("SELECT COUNT(*) FROM lote").fetchone() == (2,)
        vigentes = db.execute("SELECT chave, versao FROM ato_vigente ORDER BY chave").fetchall()
        assert vigentes == [("ATO-FICTICIO-001", 2), ("ATO-FICTICIO-002", 1)]
        print(json.dumps({"primeiro_lote": primeiro, "reprocessamento": replay,
                          "segundo_lote": segundo, "atos_vigentes": vigentes,
                          "validacao": "OK"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    demonstrar()
