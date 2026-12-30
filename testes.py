"""Testes do questionário. Rodar: python -m pytest testes.py"""
import os

import pytest
from pydantic import ValidationError
from streamlit.testing.v1 import AppTest

from banco import gravar, ler
from modelos import DIMENSOES, IDS, Resposta
from pontuacao import LIMITES_DIMENSAO, LIMITES_GERAL, calcular, estagio

F = "gerente_coordenador"


def todas(v):
    return {i: v for i in IDS}


def test_conteudo():
    assert len(IDS) == len(set(IDS)) == 40
    assert all(len(d["perguntas"]) == 10 for d in DIMENSOES)
    assert all(len(p["alternativas"]) == 5 for d in DIMENSOES for p in d["perguntas"])


@pytest.mark.parametrize("v,pontos,nome", [(1, 20, "Inicial"), (2, 40, "Emergente"), (3, 60, "Estabelecido"),
                                           (4, 80, "Maduro"), (5, 100, "Avançado")])
def test_extremos(v, pontos, nome):
    t = calcular(todas(v))
    assert t["Pontuação"].tolist() == [pontos / 4] * 4 + [pontos]
    assert set(t["Estágio"]) == {nome}


def test_exemplo_da_tese():
    # dez respostas que somam 30 = média 3 = 15 pontos = estabelecido
    r = todas(1) | dict(zip([f"O{i}" for i in range(1, 11)], [1, 5, 2, 4, 3, 3, 1, 5, 2, 4]))
    linha = calcular(r).iloc[0]
    assert (linha["Pontuação"], linha["Estágio"]) == (15, "Estabelecido")


def test_limites_das_faixas():
    for limites in (LIMITES_DIMENSAO, LIMITES_GERAL):
        for i, x in enumerate(limites):
            nomes = ["Inicial", "Emergente", "Estabelecido", "Maduro", "Avançado"]
            assert estagio(x, limites) == nomes[i + 1] and estagio(x - .01, limites) == nomes[i]


def test_nao_se_aplica_fica_fora_da_media():
    assert calcular(todas(5) | {"O1": None}).iloc[0]["Pontuação"] == 25
    t = calcular(todas(3) | {f"A{i}": None for i in range(1, 11)})
    assert t["Pontuação"].isna().tolist() == t["Estágio"].isna().tolist() == [False, False, True, False, True]


@pytest.mark.parametrize("ruim", [dict(respostas=todas(3) | {"O1": 6}), dict(respostas=todas(3) | {"O1": None}),
                                  dict(respostas={"O1": 3}), dict(respostas=todas(3) | {"X1": 3}),
                                  dict(respostas=todas(3), funcao="outra"),
                                  dict(respostas=todas(3), motivos_em_branco={"O1": "x"})])
def test_validacao_rejeita(ruim):
    with pytest.raises(ValidationError):
        Resposta(**({"funcao": F} | ruim))


def test_banco(tmp_path):
    db = tmp_path / "x.db"
    assert ler(db).empty
    r = Resposta(funcao=F, respostas=todas(3) | {"A9": None}, motivos_em_branco={"A9": "Outra área"})
    gravar(r, db)
    gravar(r, db)
    df = ler(db)
    assert len(df) == 1 and df.loc[0, "pontos_Geral"] == 60 and df["A9"].isna().all()


@pytest.mark.parametrize("grava", [True, False])
def test_percurso_completo(tmp_path, monkeypatch, grava):
    db = tmp_path / "app.db"
    monkeypatch.setenv("QUESTIONARIO_DB", str(db))
    monkeypatch.setenv("QUESTIONARIO_GRAVAR", "1" if grava else "0")
    at = AppTest.from_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py"), default_timeout=30).run()

    def clicar(rotulo):
        next(b for b in at.button if b.label == rotulo).click()
        at.run()
        assert not at.exception

    at.radio[0].set_value(F).run()
    clicar("Começar")
    for d in DIMENSOES:
        for p in d["perguntas"]:
            if p["id"] == "G10":
                continue                      # fica pendente de propósito
            at.radio(key=f"r_{p['id']}").set_value(0 if p["id"] == "A9" else 4).run()
        clicar("Continuar")
    envio = next(b for b in at.button if b.label.startswith(("Enviar", "Ver o")))
    assert envio.disabled and "A9" in at.warning[0].value and "G10" in at.warning[1].value
    at.button(key="rever_3").click().run()
    assert at.radio(key="r_A1").value == 4   # não perdeu as respostas ao navegar
    at.text_input(key="m_A9").set_value("Tributos ficam em outra área").run()
    clicar("Continuar")
    at.radio(key="r_G10").set_value(4).run()
    clicar("Continuar")
    clicar("Enviar e ver o resultado" if grava else "Ver o resultado")
    assert [m.value for m in at.metric] == ["80 de 100", "Maduro"]
    if grava:
        df = ler(db)
        assert len(df) == 1 and df.loc[0, "motivos_em_branco"].count("Tributos") == 1
    else:
        assert not db.exists()
    clicar("Responder de novo")
    assert at.radio[0].value is None


def test_resultado_com_dimensao_sem_pontuacao(tmp_path, monkeypatch):
    monkeypatch.setenv("QUESTIONARIO_DB", str(tmp_path / "y.db"))
    at = AppTest.from_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py"), default_timeout=30)
    ids = [f"A{i}" for i in range(1, 11)]
    at.session_state["etapa"] = 6
    at.session_state["enviada"] = Resposta(funcao=F, respostas=todas(3) | dict.fromkeys(ids),
                                           motivos_em_branco=dict.fromkeys(ids, "não há"))
    at.run()
    assert not at.exception and not at.metric and "não foi calculada" in at.warning[0].value


def test_index_html_atualizado():
    from gerar_html import PASTA, montar
    assert (PASTA / "index.html").read_text(encoding="utf-8") == montar(), "rode: python gerar_html.py"
