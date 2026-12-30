"""Leitura das perguntas e regras de validação de uma resposta (Pydantic)."""
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

ARQUIVO = Path(__file__).with_name("perguntas.json")


def carregar_perguntas(caminho=ARQUIVO):
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


QUESTIONARIO = carregar_perguntas()
DIMENSOES = QUESTIONARIO["dimensoes"]
IDS = [p["id"] for d in DIMENSOES for p in d["perguntas"]]
FUNCOES = {f["id"]: f["nome"] for f in QUESTIONARIO["funcoes"]}


class Resposta(BaseModel):
    """Um envio do questionário.

    Cada pergunta recebe um inteiro de 1 a 5 ou None, que significa "não se
    aplica à área" e exige um motivo.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: UUID = Field(default_factory=uuid4)
    enviado_em: datetime = Field(default_factory=lambda: datetime.now().astimezone())
    versao_questionario: str = QUESTIONARIO["versao"]
    funcao: str
    respostas: dict[str, int | None]
    motivos_em_branco: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def conferir(self):
        if self.funcao not in FUNCOES:
            raise ValueError("função do respondente inválida")
        if set(self.respostas) != set(IDS):
            faltam = [i for i in IDS if i not in self.respostas]
            sobram = sorted(set(self.respostas) - set(IDS))
            raise ValueError(f"perguntas sem resposta: {faltam}; desconhecidas: {sobram}")
        fora = [i for i, v in self.respostas.items() if v is not None and not 1 <= v <= 5]
        if fora:
            raise ValueError(f"valores fora de 1 a 5: {fora}")
        em_branco = {i for i, v in self.respostas.items() if v is None}
        sem_motivo = [i for i in IDS if i in em_branco and not self.motivos_em_branco.get(i)]
        if sem_motivo:
            raise ValueError(f"falta o motivo em: {sem_motivo}")
        if set(self.motivos_em_branco) - em_branco:
            raise ValueError("há motivo em pergunta respondida")
        return self
