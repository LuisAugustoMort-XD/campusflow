"""Rotas de convites, tarefas e arquivos acessados pelo próprio id."""
from typing import Annotated, Literal

from fastapi import APIRouter, Query, Response, status
from fastapi.responses import FileResponse

from ..core.deps import DB, Aluno, UsuarioAtual
from ..schemas.comum import Pagina, respostas
from ..schemas.tarefa import StatusIn, TarefaDetalheOut, TarefaIn, TarefaOut
from ..schemas.trabalho import ConviteOut
from ..services import arquivos, convites, tarefas

convites_router = APIRouter(prefix="/convites", tags=["Grupo"])
tarefas_router = APIRouter(prefix="/tarefas", tags=["Tarefas"])
arquivos_router = APIRouter(prefix="/arquivos", tags=["Arquivos"])


# --- Convites -------------------------------------------------------------------
@convites_router.get("/meus", response_model=list[ConviteOut], summary="Convites pendentes do aluno logado",
                     responses=respostas(401, 403))
def meus_convites(db: DB, aluno: Aluno):
    return convites.meus(db, aluno)


@convites_router.post(
    "/{convite_id}/aceitar", summary="Aceitar convite (transação com controle de vagas)",
    responses={200: {"content": {"application/json": {"example": {"trabalho_id": 1}}}}, **respostas(401, 403, 404, 409)},
)
def aceitar(convite_id: int, db: DB, aluno: Aluno) -> dict:
    """Em **uma única transação**: trava o trabalho, confere as vagas, marca o convite como aceito
    e inclui o aluno no grupo. Se o grupo estiver completo, nada é gravado e a resposta é **409**."""
    return {"trabalho_id": convites.aceitar(db, aluno, convite_id)}


@convites_router.post("/{convite_id}/recusar", status_code=status.HTTP_204_NO_CONTENT,
                      responses=respostas(401, 403, 404, 409))
def recusar(convite_id: int, db: DB, aluno: Aluno):
    convites.recusar(db, aluno, convite_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@convites_router.delete("/{convite_id}", status_code=status.HTTP_204_NO_CONTENT,
                        summary="Cancelar convite (líder)", responses=respostas(401, 403, 404, 409))
def cancelar(convite_id: int, db: DB, usuario: UsuarioAtual):
    convites.cancelar(db, usuario, convite_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# --- Tarefas ------------------------------------------------------------------------
@tarefas_router.get("/minhas", response_model=Pagina[TarefaOut], summary="Tarefas do aluno logado",
                    responses=respostas(401, 403))
def minhas(
    db: DB,
    aluno: Aluno,
    status_tarefa: Annotated[
        Literal["ABERTAS", "PENDENTE", "EM_ANDAMENTO", "CONCLUIDA"] | None,
        Query(alias="status", description="ABERTAS = pendentes + em andamento; vazio = todas"),
    ] = "ABERTAS",
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=50)] = 10,
):
    itens, total = tarefas.minhas(db, aluno, status=status_tarefa, pagina=pagina, tamanho=tamanho)
    return Pagina.montar(itens, total, pagina, tamanho)


@tarefas_router.get("/{tarefa_id}", response_model=TarefaDetalheOut, responses=respostas(401, 403, 404))
def detalhe(tarefa_id: int, db: DB, usuario: UsuarioAtual):
    return tarefas.detalhe(db, usuario, tarefa_id)


@tarefas_router.put("/{tarefa_id}", response_model=TarefaDetalheOut, summary="Editar/reatribuir tarefa (líder)",
                    responses=respostas(401, 403, 404, 409, 422))
def atualizar(tarefa_id: int, dados: TarefaIn, db: DB, usuario: UsuarioAtual):
    tarefas.atualizar(db, usuario, tarefa_id, dados)
    return tarefas.detalhe(db, usuario, tarefa_id)


@tarefas_router.delete("/{tarefa_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Excluir tarefa (líder)",
                       responses=respostas(401, 403, 404, 409))
def excluir(tarefa_id: int, db: DB, usuario: UsuarioAtual):
    tarefas.excluir(db, usuario, tarefa_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@tarefas_router.patch("/{tarefa_id}/status", response_model=TarefaDetalheOut,
                      summary="Alterar status (somente o responsável)", responses=respostas(401, 403, 404, 409, 422))
def alterar_status(tarefa_id: int, dados: StatusIn, db: DB, usuario: UsuarioAtual):
    tarefas.alterar_status(db, usuario, tarefa_id, dados.status)
    return tarefas.detalhe(db, usuario, tarefa_id)


# --- Arquivos -----------------------------------------------------------------------
@arquivos_router.get("/{arquivo_id}", summary="Baixar arquivo", response_class=FileResponse,
                     responses=respostas(401, 403, 404))
def baixar(arquivo_id: int, db: DB, usuario: UsuarioAtual):
    caminho, arquivo = arquivos.para_download(db, usuario, arquivo_id)
    inline = arquivo.tipo_mime.startswith("image/") or arquivo.tipo_mime == "application/pdf"
    return FileResponse(
        caminho, media_type=arquivo.tipo_mime, filename=arquivo.nome_original,
        content_disposition_type="inline" if inline else "attachment",
    )


@arquivos_router.delete("/{arquivo_id}", status_code=status.HTTP_204_NO_CONTENT,
                        responses=respostas(401, 403, 404, 409))
def excluir_arquivo(arquivo_id: int, db: DB, usuario: UsuarioAtual):
    arquivos.excluir(db, usuario, arquivo_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
