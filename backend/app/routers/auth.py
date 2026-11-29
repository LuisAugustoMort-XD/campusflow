from fastapi import APIRouter, status

from ..core.deps import DB, UsuarioAtual
from ..schemas.comum import respostas
from ..schemas.usuario import LoginIn, PerfilIn, RegistroIn, TokenOut, UsuarioOut
from ..services import usuarios as service

router = APIRouter(prefix="/auth", tags=["Autenticação"])


@router.post(
    "/registro", response_model=UsuarioOut, status_code=status.HTTP_201_CREATED,
    summary="Criar conta de aluno", responses=respostas(409, 422),
)
def registro(dados: RegistroIn, db: DB):
    """Cadastro público. Sempre cria um **aluno**; professores são criados pelo administrador."""
    return service.registrar(db, dados)


@router.post("/login", response_model=TokenOut, summary="Autenticar e receber o JWT", responses=respostas(401, 422))
def login(dados: LoginIn, db: DB):
    """Devolve o token JWT. Envie-o nas demais rotas no cabeçalho `Authorization: Bearer <token>`."""
    usuario, token, expira = service.autenticar(db, dados.email, dados.senha)
    return TokenOut(access_token=token, expira_em=expira, usuario=UsuarioOut.model_validate(usuario))


@router.get("/me", response_model=UsuarioOut, summary="Dados do usuário logado", responses=respostas(401))
def me(usuario: UsuarioAtual):
    return usuario


@router.put("/me", response_model=UsuarioOut, summary="Editar o próprio perfil", responses=respostas(401, 422))
def atualizar_me(dados: PerfilIn, usuario: UsuarioAtual, db: DB):
    return service.atualizar_perfil(db, usuario, dados)
