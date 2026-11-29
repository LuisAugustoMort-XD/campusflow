from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from ..models import Papel, StatusTarefa
from .comum import Esquema
from .usuario import UsuarioResumo


class TarefaIn(BaseModel):
    titulo: str = Field(min_length=3, max_length=200, description="Descrição curta da tarefa")
    detalhes: str = Field(default="", max_length=5000)
    responsavel_id: int
    prazo: date

    @field_validator("titulo", "detalhes")
    @classmethod
    def _strip(cls, v: str) -> str:
        return v.strip()

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "titulo": "Diagrama de casos de uso",
                "detalhes": "Incluir os atores Aluno, Líder e Professor.",
                "responsavel_id": 5,
                "prazo": "2026-12-01",
            }
        }
    )


class StatusIn(BaseModel):
    status: StatusTarefa

    model_config = ConfigDict(json_schema_extra={"example": {"status": "EM_ANDAMENTO"}})


class PermissoesTarefa(BaseModel):
    alterar_status: bool
    editar: bool
    comentar: bool
    anexar: bool


class TarefaOut(BaseModel):
    id: int
    trabalho_id: int
    trabalho_nome: str
    titulo: str
    detalhes: str
    responsavel: UsuarioResumo
    prazo: date
    status: StatusTarefa
    atrasada: bool
    n_comentarios: int = 0
    atualizado_em: datetime


class TarefaDetalheOut(TarefaOut):
    permissoes: PermissoesTarefa


class ComentarioIn(BaseModel):
    texto: str = Field(min_length=1, max_length=2000)
    tarefa_id: int | None = Field(default=None, description="Vazio = comentário geral do trabalho")

    @field_validator("texto")
    @classmethod
    def _texto(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Escreva o comentário.")
        return v

    model_config = ConfigDict(
        json_schema_extra={"example": {"texto": "Lembrem de incluir o ator Bibliotecário.", "tarefa_id": 2}}
    )


class AutorOut(Esquema):
    id: int
    nome: str
    papel: Papel


class ComentarioOut(Esquema):
    id: int
    texto: str
    tarefa_id: int | None
    autor: AutorOut
    autor_eh_lider: bool
    criado_em: datetime


class ArquivoOut(BaseModel):
    id: int
    nome_original: str
    tipo_mime: str
    tamanho: int
    tarefa_id: int | None
    enviado_por: UsuarioResumo
    enviado_em: datetime
    pode_excluir: bool
