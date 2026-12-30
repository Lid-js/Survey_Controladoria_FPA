"""Gravação e leitura das respostas em SQLite (um arquivo local)."""
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

from modelos import IDS, Resposta
from pontuacao import calcular

PADRAO = Path(__file__).with_name("dados") / "respostas.db"

TABELA = """
CREATE TABLE IF NOT EXISTS respostas (
    id                  TEXT PRIMARY KEY,
    enviado_em          TEXT NOT NULL,
    versao_questionario TEXT NOT NULL,
    funcao              TEXT NOT NULL,
    respostas           TEXT NOT NULL,
    motivos_em_branco   TEXT NOT NULL
)
"""


def caminho_padrao():
    return Path(os.environ.get("QUESTIONARIO_DB", PADRAO))


def conectar(caminho=None):
    caminho = Path(caminho or caminho_padrao())
    caminho.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(caminho, timeout=10)
    con.execute(TABELA)
    return con


def gravar(r: Resposta, caminho=None):
    """Grava uma resposta já validada. O mesmo id não entra duas vezes."""
    with closing(conectar(caminho)) as con, con:
        con.execute(
            "INSERT OR IGNORE INTO respostas VALUES (?, ?, ?, ?, ?, ?)",
            (str(r.id), r.enviado_em.isoformat(timespec="seconds"), r.versao_questionario, r.funcao,
             json.dumps(r.respostas), json.dumps(r.motivos_em_branco, ensure_ascii=False)))


def ler(caminho=None):
    """Uma linha por envio: identificação, 40 respostas, motivos e pontuações."""
    with closing(conectar(caminho)) as con:
        registros = con.execute("SELECT * FROM respostas ORDER BY enviado_em").fetchall()
    linhas = []
    for id_, enviado_em, versao, funcao, respostas, motivos in registros:
        respostas = json.loads(respostas)
        linha = {"id": id_, "enviado_em": enviado_em, "versao_questionario": versao, "funcao": funcao}
        linha |= {i: respostas.get(i) for i in IDS}
        linha["motivos_em_branco"] = motivos
        for x in calcular(respostas).to_dict("records"):
            linha[f"pontos_{x['Dimensão']}"] = x["Pontuação"]
            linha[f"estagio_{x['Dimensão']}"] = x["Estágio"]
        linhas.append(linha)
    df = pd.DataFrame(linhas)
    return df.astype({i: "Int64" for i in IDS}) if len(df) else df
