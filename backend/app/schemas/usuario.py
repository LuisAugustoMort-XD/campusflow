from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from ..models import Papel
from .comum import Esquema


def _normalizar_email(v: str) -> str:
    return v.strip().lower()


def _validar_senha(v: str) -> str:
    if len(v.encode("utf-8")) > 72:
        raise ValueError("A senha pode ter no máximo 72 bytes.")
    if v.isdigit() or v.isalpha():
        raise ValueError("Use letras e números na senha.")
    return v


class UsuarioResumo(Esquema):
    id: int
    nome: str
    email: str


class UsuarioOut(Esquema):
    id: int
    nome: str
    email: str
    papel: Papel
    ativo: bool
    criado_em: datetime


class RegistroIn(BaseModel):
    nome: str = Field(min_length=3, max_length=150)
    email: EmailStr
    senha: str = Field(min_length=8, max_length=72)

    _email = field_validator("email")(_normalizar_email)
    _senha = field_validator("senha")(_validar_senha)

    model_config = ConfigDict(
        json_schema_extra={"example": {"nome": "Ana Souza", "email": "ana@exemplo.edu.br", "senha": "senha123"}}
    )


class LoginIn(BaseModel):
    email: EmailStr
    senha: str = Field(min_length=1, max_length=72)

    _email = field_validator("email")(_normalizar_email)

    model_config = ConfigDict(
        json_schema_extra={"example": {"email": "ana@exemplo.edu.br", "senha": "sua-senha-aqui"}}
    )


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expira_em: int = Field(description="Validade do token em segundos")
    usuario: UsuarioOut


class PerfilIn(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=150)
    senha_atual: str | None = None
    nova_senha: str | None = Field(default=None, min_length=8, max_length=72)

    _senha = field_validator("nova_senha")(lambda v: _validar_senha(v) if v else v)

    model_config = ConfigDict(
        json_schema_extra={"example": {"nome": "Ana Souza Lima", "senha_atual": "senha-atual", "nova_senha": "novaSenha9"}}
    )


class UsuarioAdminIn(RegistroIn):
    papel: Papel = Papel.PROFESSOR

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"nome": "Prof. Carlos Melo", "email": "carlos@exemplo.edu.br", "senha": "senha123", "papel": "PROFESSOR"}
        }
    )


class UsuarioAdminUpdate(BaseModel):
    nome: str | None = Field(default=None, min_length=3, max_length=150)
    papel: Papel | None = None
    ativo: bool | None = None
