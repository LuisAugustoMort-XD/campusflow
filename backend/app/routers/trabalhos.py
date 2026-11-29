from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, Query, Response, UploadFile, status

from ..core.deps import DB, Aluno, UsuarioAtual
from ..models import StatusTarefa
from ..schemas.comum import Pagina, respostas
from ..schemas.tarefa import ArquivoOut, ComentarioIn, ComentarioOut, TarefaDetalheOut, TarefaIn, TarefaOut
from ..schemas.trabalho import ConviteIn, ConviteOut, IntegranteOut, TrabalhoDetalheOut, TrabalhoIn, TrabalhoResumoOut
from ..services import arquivos, comentarios, convites, tarefas
from ..services import trabalhos as service

router = APIRouter(prefix="/trabalhos", tags=["Trabalhos"])


# --- Trabalhos ----------------------------------------------------------------
@router.get(
    "", response_model=Pagina[TrabalhoResumoOut], summary="Listar trabalhos com busca, filtro e paginação",
    responses=respostas(401, 422),
)
def listar(
    db: DB,
    usuario: UsuarioAtual,
    busca: Annotated[str | None, Query(max_length=100, description="Parte do nome do trabalho")] = None,
    disciplina_id: Annotated[int | None, Query(description="Filtra por disciplina")] = None,
    situacao: Annotated[Literal["ativos", "arquivados", "todos"], Query()] = "ativos",
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=50)] = 9,
):
    """
    - **Aluno**: trabalhos de que participa (como líder ou integrante).
    - **Professor**: trabalhos das disciplinas que leciona.
    """
    itens, total = service.listar(
        db, usuario, busca=busca, disciplina_id=disciplina_id, situacao=situacao, pagina=pagina, tamanho=tamanho
    )
    return Pagina.montar(itens, total, pagina, tamanho)


@router.post(
    "", response_model=TrabalhoDetalheOut, status_code=status.HTTP_201_CREATED,
    summary="Criar trabalho (o criador vira líder)", responses=respostas(401, 403, 422),
)
def criar(dados: TrabalhoIn, db: DB, aluno: Aluno):
    trabalho_id = service.criar(db, aluno, dados)
    return service.detalhe(db, aluno, trabalho_id)


@router.get("/{trabalho_id}", response_model=TrabalhoDetalheOut, summary="Detalhe do trabalho",
            responses=respostas(401, 403, 404))
def detalhe(trabalho_id: int, db: DB, usuario: UsuarioAtual):
    return service.detalhe(db, usuario, trabalho_id)


@router.put("/{trabalho_id}", response_model=TrabalhoDetalheOut, summary="Editar trabalho (líder)",
            responses=respostas(401, 403, 404, 409, 422))
def atualizar(trabalho_id: int, dados: TrabalhoIn, db: DB, usuario: UsuarioAtual):
    service.atualizar(db, usuario, trabalho_id, dados)
    return service.detalhe(db, usuario, trabalho_id)


@router.delete("/{trabalho_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Arquivar trabalho (exclusão lógica, líder)", responses=respostas(401, 403, 404))
def arquivar(trabalho_id: int, db: DB, usuario: UsuarioAtual):
    service.arquivar(db, usuario, trabalho_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{trabalho_id}/reativar", response_model=TrabalhoDetalheOut, summary="Reativar trabalho arquivado",
             responses=respostas(401, 403, 404))
def reativar(trabalho_id: int, db: DB, usuario: UsuarioAtual):
    service.reativar(db, usuario, trabalho_id)
    return service.detalhe(db, usuario, trabalho_id)


# --- Integrantes e convites ----------------------------------------------------
@router.get("/{trabalho_id}/integrantes", response_model=list[IntegranteOut], tags=["Grupo"],
            responses=respostas(401, 403, 404))
def integrantes(trabalho_id: int, db: DB, usuario: UsuarioAtual):
    return service.integrantes(db, usuario, trabalho_id)


@router.delete("/{trabalho_id}/integrantes/{aluno_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Grupo"],
               summary="Remover integrante (líder)", responses=respostas(401, 403, 404, 409))
def remover_integrante(trabalho_id: int, aluno_id: int, db: DB, usuario: UsuarioAtual):
    service.remover_integrante(db, usuario, trabalho_id, aluno_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{trabalho_id}/convites", response_model=list[ConviteOut], tags=["Grupo"],
            summary="Convites pendentes do trabalho (líder)", responses=respostas(401, 403, 404))
def convites_do_trabalho(trabalho_id: int, db: DB, usuario: UsuarioAtual):
    return convites.pendentes_do_trabalho(db, usuario, trabalho_id)


@router.post("/{trabalho_id}/convites", response_model=ConviteOut, status_code=status.HTTP_201_CREATED,
             tags=["Grupo"], summary="Convidar aluno pelo e-mail (líder)",
             responses=respostas(401, 403, 404, 409, 422))
def convidar(trabalho_id: int, dados: ConviteIn, db: DB, usuario: UsuarioAtual):
    return convites.convidar(db, usuario, trabalho_id, dados.email)


# --- Tarefas do trabalho ---------------------------------------------------------
@router.get("/{trabalho_id}/tarefas", response_model=list[TarefaOut], tags=["Tarefas"],
            summary="Tarefas do trabalho", responses=respostas(401, 403, 404))
def tarefas_do_trabalho(
    trabalho_id: int,
    db: DB,
    usuario: UsuarioAtual,
    status_tarefa: Annotated[StatusTarefa | None, Query(alias="status")] = None,
    responsavel_id: int | None = None,
    busca: Annotated[str | None, Query(max_length=100)] = None,
):
    return tarefas.listar_do_trabalho(
        db, usuario, trabalho_id, status=status_tarefa, responsavel_id=responsavel_id, busca=busca
    )


@router.post("/{trabalho_id}/tarefas", response_model=TarefaDetalheOut, status_code=status.HTTP_201_CREATED,
             tags=["Tarefas"], summary="Criar tarefa (líder)", responses=respostas(401, 403, 404, 409, 422))
def criar_tarefa(trabalho_id: int, dados: TarefaIn, db: DB, usuario: UsuarioAtual):
    tarefa_id = tarefas.criar(db, usuario, trabalho_id, dados)
    return tarefas.detalhe(db, usuario, tarefa_id)


# --- Comentários ------------------------------------------------------------------
@router.get("/{trabalho_id}/comentarios", response_model=list[ComentarioOut], tags=["Comentários"],
            responses=respostas(401, 403, 404))
def listar_comentarios(
    trabalho_id: int, db: DB, usuario: UsuarioAtual,
    tarefa_id: Annotated[int | None, Query(description="Vazio = comentários gerais")] = None,
):
    return comentarios.listar(db, usuario, trabalho_id, tarefa_id)


@router.post("/{trabalho_id}/comentarios", response_model=ComentarioOut, status_code=status.HTTP_201_CREATED,
             tags=["Comentários"], responses=respostas(401, 403, 404, 409, 422))
def comentar(trabalho_id: int, dados: ComentarioIn, db: DB, usuario: UsuarioAtual):
    return comentarios.criar(db, usuario, trabalho_id, dados)


# --- Arquivos -----------------------------------------------------------------------
@router.get("/{trabalho_id}/arquivos", response_model=list[ArquivoOut], tags=["Arquivos"],
            responses=respostas(401, 403, 404))
def listar_arquivos(
    trabalho_id: int, db: DB, usuario: UsuarioAtual,
    tarefa_id: Annotated[int | None, Query(description="Vazio = arquivos gerais do trabalho")] = None,
):
    return arquivos.listar(db, usuario, trabalho_id, tarefa_id)


@router.post("/{trabalho_id}/arquivos", response_model=ArquivoOut, status_code=status.HTTP_201_CREATED,
             tags=["Arquivos"], summary="Anexar arquivo (multipart/form-data)",
             responses=respostas(400, 401, 403, 404, 409, 413))
async def enviar_arquivo(
    trabalho_id: int,
    db: DB,
    usuario: UsuarioAtual,
    arquivo: Annotated[UploadFile, File(description="PDF, imagem, DOCX, ODT ou TXT")],
    tarefa_id: Annotated[int | None, Form()] = None,
):
    return await arquivos.enviar(db, usuario, trabalho_id, tarefa_id, arquivo)
