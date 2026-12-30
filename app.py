"""Questionário de autoavaliação da maturidade analítica (piloto).

Rodar: streamlit run app.py

Por padrão nada é gravado (modo demonstração). Para gravar em SQLite, defina a
variável de ambiente QUESTIONARIO_GRAVAR=1 antes de rodar.
"""
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from pydantic import ValidationError

from banco import gravar
from modelos import DIMENSOES, FUNCOES, QUESTIONARIO, Resposta
from pontuacao import ESTAGIOS, LIMITES_DIMENSAO, MAXIMO_DIMENSAO, calcular

GRAVAR = os.environ.get("QUESTIONARIO_GRAVAR") == "1"
NAO_SE_APLICA = 0          # valor interno do botão "Não se aplica à área"
ETAPAS = ["Início"] + [d["nome"] for d in DIMENSOES] + ["Conferência", "Resultado"]
CONFERENCIA, RESULTADO = len(ETAPAS) - 2, len(ETAPAS) - 1
CREDITO = ("Questionário do Apêndice A da tese de Lidiano de Jesus Santos (Fucape). Parte das perguntas é adaptada do "
           "questionário de maturidade analítica do TDWI (2023).")
CORES = ["#E3E9EB", "#C5D2D6", "#A3B8BF", "#7E9BA5", "#5A7E8A"]

st.set_page_config(page_title=QUESTIONARIO["titulo"], layout="centered")
st.markdown("""<style>
.block-container {max-width: 820px; padding-top: 3.5rem;}
div[role="radiogroup"] {gap: .35rem;}
</style>""", unsafe_allow_html=True)

s = st.session_state
s.setdefault("etapa", 0)
s.setdefault("funcao", None)
s.setdefault("respostas", {})   # {"O1": 3, "A9": 0}
s.setdefault("motivos", {})
s.setdefault("enviada", None)


def ir(etapa):
    s.etapa = etapa


def guardar(chave, destino, pid):
    s[destino][pid] = s[chave]


def pendencias(perguntas):
    sem_resposta = [p["id"] for p in perguntas if s.respostas.get(p["id"]) is None]
    sem_motivo = [p["id"] for p in perguntas if s.respostas.get(p["id"]) == NAO_SE_APLICA
                  and not (s.motivos.get(p["id"]) or "").strip()]
    return sem_resposta, sem_motivo


def numero(x):
    return "–" if x is None or x != x else f"{x:.1f}".replace(".", ",").removesuffix(",0")


def navegacao(voltar, avancar, rotulo="Continuar", bloqueado=False):
    a, b = st.columns(2)
    if voltar is not None:
        a.button("Voltar", on_click=ir, args=(voltar,), width="stretch")
    b.button(rotulo, on_click=ir, args=(avancar,), type="primary", width="stretch", disabled=bloqueado)


def tela_inicio():
    st.title(QUESTIONARIO["titulo"])
    st.write(QUESTIONARIO["instrucoes"].replace(
        "deixe-a em branco e registre o motivo", "marque “Não se aplica à área” e registre o motivo"))
    st.info("São 40 perguntas em quatro dimensões. Não informe nomes de pessoas, de clientes nem do banco. "
            + ("Suas respostas só são gravadas quando você clica em “Enviar”, no fim." if GRAVAR else
               "Esta é uma versão de demonstração, e suas respostas não são gravadas."))
    funcoes = list(FUNCOES)
    s.funcao = st.radio("**Função do respondente**", funcoes, format_func=FUNCOES.get,
                        index=funcoes.index(s.funcao) if s.funcao else None)
    navegacao(None, 1, "Começar", bloqueado=s.funcao is None)


def tela_dimensao(n):
    d = DIMENSOES[n - 1]
    st.header(d["titulo"])
    for p in d["perguntas"]:
        pid = p["id"]
        opcoes = [1, 2, 3, 4, 5, NAO_SE_APLICA]
        atual = s.respostas.get(pid)
        with st.container(border=True):
            st.markdown(f"**{pid}. {p['texto']}**")
            st.radio(p["texto"], opcoes, key=f"r_{pid}", label_visibility="collapsed",
                     index=None if atual is None else opcoes.index(atual),
                     format_func=lambda v, a=p["alternativas"]: "Não se aplica à área" if v == NAO_SE_APLICA
                     else f"{v} – {a[v - 1]}",
                     on_change=guardar, args=(f"r_{pid}", "respostas", pid))
            if s.respostas.get(pid) == NAO_SE_APLICA:
                st.text_input("Por que a pergunta não se aplica?", key=f"m_{pid}", max_chars=300,
                              value=s.motivos.get(pid, ""),
                              on_change=guardar, args=(f"m_{pid}", "motivos", pid))
    sem_resposta, _ = pendencias(d["perguntas"])
    st.caption(f"{10 - len(sem_resposta)} de {len(d['perguntas'])} perguntas respondidas nesta dimensão")
    navegacao(n - 1, n + 1)


def tela_conferencia():
    st.header("Conferência")
    completo = s.funcao is not None
    for n, d in enumerate(DIMENSOES, start=1):
        sem_resposta, sem_motivo = pendencias(d["perguntas"])
        texto, botao = st.columns([3, 1], vertical_alignment="center")
        if sem_resposta or sem_motivo:
            completo = False
            partes = []
            if sem_resposta:
                partes.append("sem resposta em " + ", ".join(sem_resposta))
            if sem_motivo:
                partes.append("falta o motivo em " + ", ".join(sem_motivo))
            texto.warning(f"**{d['nome']}** – " + " e ".join(partes))
        else:
            texto.success(f"**{d['nome']}** – completa")
        botao.button("Rever", key=f"rever_{n}", on_click=ir, args=(n,), width="stretch")
    if not completo:
        st.write("Complete as perguntas pendentes para continuar.")
    a, b = st.columns(2)
    a.button("Voltar", on_click=ir, args=(CONFERENCIA - 1,), width="stretch")
    if b.button("Enviar e ver o resultado" if GRAVAR else "Ver o resultado", type="primary", width="stretch", disabled=not completo):
        enviar()


def enviar():
    em_branco = {i for i, v in s.respostas.items() if v == NAO_SE_APLICA}
    try:
        r = Resposta(funcao=s.funcao,
                     respostas={i: None if i in em_branco else v for i, v in s.respostas.items()},
                     motivos_em_branco={i: s.motivos[i] for i in em_branco})
        if GRAVAR:
            gravar(r)
    except (ValidationError, OSError) as e:
        st.error(f"Não foi possível concluir. Suas respostas continuam nesta página. Detalhe: {e}")
        return
    s.enviada = r
    s.etapa = RESULTADO
    st.rerun()


def grafico(t):
    t = t.iloc[::-1]
    fig = go.Figure()
    limites = [0] + LIMITES_DIMENSAO + [MAXIMO_DIMENSAO]
    for i, nome in enumerate(ESTAGIOS):
        fig.add_bar(y=t["Dimensão"], x=[limites[i + 1] - limites[i]] * len(t), base=limites[i],
                    orientation="h", marker_color=CORES[i], width=.55, name=nome, hoverinfo="skip")
        fig.add_annotation(x=(limites[i] + limites[i + 1]) / 2, y=1.02, yref="paper", yanchor="bottom",
                           text=nome, showarrow=False, textangle=-30, font=dict(size=12, color="#1D2529"))
    fig.add_scatter(y=t["Dimensão"], x=t["Pontuação"], mode="markers", name="Pontuação",
                    marker=dict(size=17, color="#B4441F", line=dict(color="white", width=2)),
                    hovertemplate="%{y}: %{x:.1f} de 25<extra></extra>")
    fig.update_layout(height=330, margin=dict(l=0, r=25, t=75, b=30), showlegend=False, barmode="overlay",
                      plot_bgcolor="white", separators=",.",
                      xaxis=dict(range=[0, 25.3], tickvals=limites, showgrid=False, zeroline=False,
                                 title="Pontos (até 25)"),
                      yaxis=dict(ticksuffix="  "))
    return fig


def tela_resultado():
    r = s.enviada
    t = calcular(r.respostas)
    geral = t.iloc[-1]
    st.header("Resultado")
    if GRAVAR:
        st.success("Suas respostas foram gravadas.")
    else:
        st.info("Versão de demonstração. Suas respostas não foram gravadas.")
    if pd.notna(geral["Pontuação"]):
        a, b = st.columns(2)
        a.metric("Pontuação geral", f"{numero(geral['Pontuação'])} de 100")
        b.metric("Estágio geral", geral["Estágio"])
    else:
        st.warning("A pontuação geral não foi calculada, porque uma dimensão não teve nenhuma pergunta aplicável.")
    st.plotly_chart(grafico(t.iloc[:-1]), width="stretch", config={"displayModeBar": False})
    tabela = t.assign(Pontuação=[f"{numero(p)} / {m}" for p, m in zip(t["Pontuação"], t["Máximo"])],
                      Estágio=t["Estágio"].fillna("–")).drop(columns="Máximo")
    st.dataframe(tabela, hide_index=True, width="stretch")
    st.write("A pontuação geral resume o resultado, mas a leitura principal é por dimensão, porque o total pode "
             "esconder diferenças entre elas. Discuta o resultado com os gestores da área, com apoio da matriz do "
             "Quadro 2 do Artigo 4.")
    st.caption("Instrumento ainda não validado. O resultado não serve para comparar instituições.")
    st.caption(CREDITO)
    a, b = st.columns(2)
    a.download_button("Baixar minhas respostas", r.model_dump_json(indent=2), f"autoavaliacao_{r.id}.json",
                      "application/json", width="stretch")
    b.button("Responder de novo", on_click=s.clear, width="stretch")


if s.etapa != RESULTADO or s.enviada is None:
    st.progress(s.etapa / RESULTADO, text=f"Etapa {s.etapa + 1} de {len(ETAPAS)} – {ETAPAS[s.etapa]}")

if s.etapa == 0:
    tela_inicio()
elif s.etapa <= len(DIMENSOES):
    tela_dimensao(s.etapa)
elif s.etapa == CONFERENCIA or s.enviada is None:
    tela_conferencia()
else:
    tela_resultado()
