from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from ..models import PapelGrupo, StatusConvite
from .comum import Esquema
from .disciplina import DisciplinaResumo
from .usuario import UsuarioResumo


class TrabalhoIn(BaseModel):
    nome: str = Field(min_length=3, max_length=150)
    disciplina_id: int
    descricao: str = Field(min_length=1, max_length=5000)
    prazo_entrega: date
    max_integrantes: int = Field(default=5, ge=2, le=10, description="Tamanho máximo do grupo, incluindo o líder")

    @field_validator("nome", "descricao")
    @classmethod
    def _strip(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Campo obrigatório.")
        return v

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "nome": "Sistema de Biblioteca",
                "disciplina_id": 1,
                "descricao": "Requisitos, modelagem UML e protótipo.",
                "prazo_entrega": "2026-12-15",
                "max_integrantes": 5,
            }
        }
    )


class IntegranteOut(Esquema):
    aluno: UsuarioResumo
    papel: PapelGrupo
    entrou_em: datetime


class ContagemStatus(BaseModel):
    PENDENTE: int = 0
    EM_ANDAMENTO: int = 0
    CONCLUIDA: int = 0


class TrabalhoResumoOut(BaseModel):
    id: int
    nome: str
    disciplina: DisciplinaResumo
    lider: UsuarioResumo
    prazo_entrega: date
    ativo: bool
    atrasado: bool
    max_integrantes: int
    n_integrantes: int
    total_tarefas: int
    tarefas_concluidas: int
    progresso: int = Field(description="Percentual de tarefas concluídas (0–100)")
    meu_papel: PapelGrupo | None = Field(description="Papel do usuário logado no grupo; nulo para professor")


class PermissoesTrabalho(BaseModel):
    gerenciar: bool
    comentar_geral: bool
    anexar: bool


class TrabalhoDetalheOut(TrabalhoResumoOut):
    descricao: str
    integrantes: list[IntegranteOut]
    contagem: ContagemStatus
    permissoes: PermissoesTrabalho


class ConviteIn(BaseModel):
    email: EmailStr

    @field_validator("email")
    @classmethod
    def _email(cls, v: str) -> str:
        return v.strip().lower()

    model_config = ConfigDict(json_schema_extra={"example": {"email": "diego@exemplo.edu.br"}})


class TrabalhoMini(Esquema):
    id: int
    nome: str
    disciplina: DisciplinaResumo


class ConviteOut(Esquema):
    id: int
    trabalho: TrabalhoMini
    convidado: UsuarioResumo
    convidado_por: UsuarioResumo
    status: StatusConvite
    criado_em: datetime
