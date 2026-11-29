from typing import Annotated

from fastapi import APIRouter, Query, Response, status

from ..core.deps import DB, Admin, Professor, UsuarioAtual
from ..core.errors import Proibido
from ..models import Papel
from ..schemas.comum import Pagina, respostas
from ..schemas.disciplina import DisciplinaIn, DisciplinaOut, DisciplinaUpdate, ProfessoresIn
from ..services import disciplinas as service

router = APIRouter(prefix="/disciplinas", tags=["Disciplinas"])


@router.get("", response_model=Pagina[DisciplinaOut], summary="Listar disciplinas", responses=respostas(401, 403))
def listar(
    db: DB,
    usuario: UsuarioAtual,
    busca: Annotated[str | None, Query(max_length=100)] = None,
    incluir_inativas: Annotated[bool, Query(description="Somente administrador")] = False,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=100)] = 50,
):
    """Qualquer usuário logado vê as disciplinas **ativas**. O administrador pode incluir as desativadas."""
    if incluir_inativas and usuario.papel != Papel.ADMIN:
        raise Proibido("Apenas o administrador vê disciplinas desativadas.")
    itens, total = service.listar(
        db, incluir_inativas=incluir_inativas, busca=busca, pagina=pagina, tamanho=tamanho
    )
    return Pagina.montar([DisciplinaOut.model_validate(d) for d in itens], total, pagina, tamanho)


@router.get("/minhas", response_model=list[DisciplinaOut], summary="Disciplinas do professor logado",
            responses=respostas(401, 403))
def minhas(db: DB, professor: Professor):
    return service.do_professor(db, professor)


@router.get("/{disciplina_id}", response_model=DisciplinaOut, responses=respostas(401, 404))
def obter(disciplina_id: int, db: DB, _: UsuarioAtual):
    return service.obter(db, disciplina_id)


@router.post("", response_model=DisciplinaOut, status_code=status.HTTP_201_CREATED,
             summary="Criar disciplina", responses=respostas(401, 403, 409, 422))
def criar(dados: DisciplinaIn, db: DB, _: Admin):
    return service.criar(db, dados)


@router.put("/{disciplina_id}", response_model=DisciplinaOut, summary="Editar disciplina",
            responses=respostas(401, 403, 404, 409, 422))
def atualizar(disciplina_id: int, dados: DisciplinaUpdate, db: DB, _: Admin):
    return service.atualizar(db, disciplina_id, dados)


@router.delete("/{disciplina_id}", status_code=status.HTTP_204_NO_CONTENT,
               summary="Desativar disciplina (exclusão lógica)", responses=respostas(401, 403, 404))
def desativar(disciplina_id: int, db: DB, _: Admin):
    service.desativar(db, disciplina_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.put("/{disciplina_id}/professores", response_model=DisciplinaOut,
            summary="Definir os professores da disciplina", responses=respostas(401, 403, 404, 422))
def definir_professores(disciplina_id: int, dados: ProfessoresIn, db: DB, _: Admin):
    return service.definir_professores(db, disciplina_id, dados.professor_ids)
