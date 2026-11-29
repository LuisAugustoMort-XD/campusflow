from pydantic import BaseModel, ConfigDict, Field, field_validator

from .comum import Esquema
from .usuario import UsuarioResumo


class DisciplinaIn(BaseModel):
    codigo: str = Field(min_length=2, max_length=30)
    nome: str = Field(min_length=3, max_length=150)

    @field_validator("codigo")
    @classmethod
    def _codigo(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("nome")
    @classmethod
    def _nome(cls, v: str) -> str:
        return v.strip()

    model_config = ConfigDict(json_schema_extra={"example": {"codigo": "ES2026", "nome": "Engenharia de Software"}})


class DisciplinaOut(Esquema):
    id: int
    codigo: str
    nome: str
    ativo: bool
    professores: list[UsuarioResumo] = []


class DisciplinaResumo(Esquema):
    id: int
    codigo: str
    nome: str


class ProfessoresIn(BaseModel):
    professor_ids: list[int] = Field(default_factory=list)

    model_config = ConfigDict(json_schema_extra={"example": {"professor_ids": [2]}})


class DisciplinaUpdate(DisciplinaIn):
    ativo: bool | None = Field(default=None, description="Envie true para reativar uma disciplina desativada")

    model_config = ConfigDict(
        json_schema_extra={"example": {"codigo": "ES2026", "nome": "Engenharia de Software II", "ativo": True}}
    )
