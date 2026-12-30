"""Pontuação do guia (Apêndice A da tese, Parte 3 e Quadro 3).

Dimensão = média das respostas x 5, até 25 pontos. Perguntas que não se
aplicam ficam fora da média. Geral = soma das quatro dimensões, até 100.
"""
import pandas as pd

from modelos import DIMENSOES

ESTAGIOS = ["Inicial", "Emergente", "Estabelecido", "Maduro", "Avançado"]
MAXIMO_DIMENSAO = 25
MAXIMO_GERAL = 100
LIMITES_DIMENSAO = [7.5, 12.5, 17.5, 22.5]   # início de cada estágio, do 2º ao 5º
LIMITES_GERAL = [30, 50, 70, 90]


def estagio(pontos, limites):
    if pontos is None:
        return None
    # arredonda só o ruído de ponto flutuante, para 7,5 não virar 7,4999...
    return ESTAGIOS[sum(round(pontos, 9) >= x for x in limites)]


def calcular(respostas):
    """Recebe {"O1": 3, "A9": None, ...} e devolve a tabela do resultado.

    A linha "Geral" só é calculada se as quatro dimensões tiverem pontuação.
    """
    linhas = []
    for d in DIMENSOES:
        validas = [respostas[p["id"]] for p in d["perguntas"] if respostas.get(p["id"]) is not None]
        pontos = 5 * sum(validas) / len(validas) if validas else None
        linhas.append({"Dimensão": d["nome"], "Pontuação": pontos, "Máximo": MAXIMO_DIMENSAO,
                       "Estágio": estagio(pontos, LIMITES_DIMENSAO), "Respondidas": len(validas)})
    pontos = [x["Pontuação"] for x in linhas]
    geral = None if None in pontos else sum(pontos)
    linhas.append({"Dimensão": "Geral", "Pontuação": geral, "Máximo": MAXIMO_GERAL,
                   "Estágio": estagio(geral, LIMITES_GERAL),
                   "Respondidas": sum(x["Respondidas"] for x in linhas)})
    return pd.DataFrame(linhas)
