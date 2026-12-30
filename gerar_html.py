"""Gera a página index.html a partir de modelo.html e perguntas.json.

Rode depois de mudar uma pergunta: python gerar_html.py
"""
import json
from pathlib import Path

PASTA = Path(__file__).parent


def montar():
    dados = json.loads((PASTA / "perguntas.json").read_text(encoding="utf-8"))
    texto = json.dumps(dados, ensure_ascii=False).replace("</", "<\\/")
    return (PASTA / "modelo.html").read_text(encoding="utf-8").replace("/*DADOS*/", texto)


if __name__ == "__main__":
    (PASTA / "index.html").write_text(montar(), encoding="utf-8", newline="\n")
    print("index.html gerado")
