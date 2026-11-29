from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict

T = TypeVar("T")


class Esquema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Pagina(BaseModel, Generic[T]):
    itens: list[T]
    total: int
    pagina: int
    tamanho: int
    total_paginas: int

    @classmethod
    def montar(cls, itens: list, total: int, pagina: int, tamanho: int) -> "Pagina":
        return cls(
            itens=itens, total=total, pagina=pagina, tamanho=tamanho,
            total_paginas=max(1, ceil(total / tamanho)) if tamanho else 1,
        )


class ErroCampo(BaseModel):
    campo: str | None
    mensagem: str


class ErroDetalhe(BaseModel):
    codigo: str
    mensagem: str
    campos: list[ErroCampo] = []


class Erro(BaseModel):
    """Formato padrão de todas as respostas de erro."""

    erro: ErroDetalhe

    model_config = ConfigDict(
        json_schema_extra={
            "example": {"erro": {"codigo": "CONFLITO", "mensagem": "O grupo já está completo.", "campos": []}}
        }
    )


def respostas(*codigos: int) -> dict:
    """Documenta no Swagger os códigos de erro de uma rota."""
    descricoes = {
        400: "Requisição inválida", 401: "Sem token ou token inválido", 403: "Sem permissão",
        404: "Não encontrado", 409: "Conflito com o estado atual", 413: "Arquivo grande demais",
        422: "Dados inválidos",
    }
    return {c: {"model": Erro, "description": descricoes.get(c, "Erro")} for c in codigos}
