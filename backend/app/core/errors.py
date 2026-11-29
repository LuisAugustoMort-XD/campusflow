"""Tratamento de erros centralizado.

Toda resposta de erro da API tem o formato:

    {"erro": {"codigo": "CONFLITO", "mensagem": "...", "campos": [{"campo": "email", "mensagem": "..."}]}}
"""
import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("campusflow")


class ErroApp(Exception):
    status_code = status.HTTP_400_BAD_REQUEST
    codigo = "REQUISICAO_INVALIDA"

    def __init__(self, mensagem: str, campo: str | None = None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.campos = [{"campo": campo, "mensagem": mensagem}] if campo else []


class RequisicaoInvalida(ErroApp):
    pass


class NaoAutenticado(ErroApp):
    status_code = status.HTTP_401_UNAUTHORIZED
    codigo = "NAO_AUTENTICADO"


class Proibido(ErroApp):
    status_code = status.HTTP_403_FORBIDDEN
    codigo = "PROIBIDO"


class NaoEncontrado(ErroApp):
    status_code = status.HTTP_404_NOT_FOUND
    codigo = "NAO_ENCONTRADO"


class Conflito(ErroApp):
    status_code = status.HTTP_409_CONFLICT
    codigo = "CONFLITO"


class ArquivoGrande(ErroApp):
    status_code = status.HTTP_413_CONTENT_TOO_LARGE
    codigo = "ARQUIVO_GRANDE"


class RegraViolada(ErroApp):
    """Dado bem formado, mas que viola uma regra de negócio (ex.: prazo no passado)."""

    status_code = status.HTTP_422_UNPROCESSABLE_CONTENT
    codigo = "DADOS_INVALIDOS"


def _corpo(codigo: str, mensagem: str, campos: list | None = None) -> dict:
    return {"erro": {"codigo": codigo, "mensagem": mensagem, "campos": campos or []}}


_TRADUCOES = {
    "missing": "Campo obrigatório.",
    "string_too_short": "Texto muito curto.",
    "string_too_long": "Texto muito longo.",
    "greater_than": "Valor muito baixo.",
    "greater_than_equal": "Valor muito baixo.",
    "less_than_equal": "Valor muito alto.",
    "int_parsing": "Informe um número inteiro.",
    "date_from_datetime_parsing": "Data inválida.",
    "date_parsing": "Data inválida (use AAAA-MM-DD).",
    "value_error": None,  # usa a mensagem definida no validador
    "enum": "Valor não permitido.",
    "literal_error": "Valor não permitido.",
}


def _mensagem_validacao(e: dict) -> str:
    traducao = _TRADUCOES.get(e.get("type", ""))
    if traducao:
        return traducao
    msg = e.get("msg", "Valor inválido.")
    return msg.removeprefix("Value error, ")


def registrar_handlers(app: FastAPI) -> None:
    @app.exception_handler(ErroApp)
    async def _erro_app(_: Request, exc: ErroApp):
        return JSONResponse(_corpo(exc.codigo, exc.mensagem, exc.campos), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def _validacao(_: Request, exc: RequestValidationError):
        campos = []
        for e in exc.errors():
            loc = [str(p) for p in e.get("loc", []) if p not in ("body", "query", "path")]
            campos.append({"campo": ".".join(loc) or None, "mensagem": _mensagem_validacao(e)})
        return JSONResponse(
            _corpo("DADOS_INVALIDOS", "Verifique os dados enviados.", campos),
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        )

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException):
        codigos = {401: "NAO_AUTENTICADO", 403: "PROIBIDO", 404: "NAO_ENCONTRADO", 405: "METODO_NAO_PERMITIDO"}
        mensagem = exc.detail if isinstance(exc.detail, str) else "Erro na requisição."
        if exc.status_code == 404 and mensagem == "Not Found":
            mensagem = "Recurso não encontrado."
        if exc.status_code == 401 and mensagem == "Not authenticated":
            mensagem = "Faça login para continuar."
        return JSONResponse(
            _corpo(codigos.get(exc.status_code, "ERRO_HTTP"), mensagem),
            status_code=exc.status_code,
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(IntegrityError)
    async def _integridade(_: Request, exc: IntegrityError):
        log.warning("Violação de integridade: %s", exc.orig)
        return JSONResponse(
            _corpo("CONFLITO", "A operação viola uma regra de integridade dos dados."),
            status_code=status.HTTP_409_CONFLICT,
        )

    @app.exception_handler(Exception)
    async def _inesperado(_: Request, exc: Exception):
        log.exception("Erro inesperado", exc_info=exc)
        return JSONResponse(
            _corpo("ERRO_INTERNO", "Erro inesperado no servidor."),
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
