from typing import Annotated

from fastapi import APIRouter, Query, status

from ..core.deps import DB, Admin
from ..models import Papel
from ..schemas.comum import Pagina, respostas
from ..schemas.usuario import UsuarioAdminIn, UsuarioAdminUpdate, UsuarioOut
from ..services import usuarios as service

router = APIRouter(prefix="/usuarios", tags=["Usuários (admin)"])


@router.get("", response_model=Pagina[UsuarioOut], summary="Listar usuários", responses=respostas(401, 403))
def listar(
    db: DB,
    _: Admin,
    busca: Annotated[str | None, Query(max_length=100, description="Parte do nome ou e-mail")] = None,
    papel: Papel | None = None,
    pagina: Annotated[int, Query(ge=1)] = 1,
    tamanho: Annotated[int, Query(ge=1, le=50)] = 10,
):
    itens, total = service.listar(db, busca=busca, papel=papel, pagina=pagina, tamanho=tamanho)
    return Pagina.montar([UsuarioOut.model_validate(u) for u in itens], total, pagina, tamanho)


@router.post(
    "", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED,
    summary="Cadastrar usuário (ex.: professor)", responses=respostas(401, 403, 409, 422),
)
def criar(dados: UsuarioAdminIn, db: DB, _: Admin):
    return service.criar_por_admin(db, dados)


@router.patch(
    "/{usuario_id}", response_model=UsuarioOut, summary="Alterar nome, perfil ou ativar/desativar",
    responses=respostas(401, 403, 404, 409, 422),
)
def atualizar(usuario_id: int, dados: UsuarioAdminUpdate, db: DB, admin: Admin):
    return service.atualizar_por_admin(db, admin, usuario_id, dados)
