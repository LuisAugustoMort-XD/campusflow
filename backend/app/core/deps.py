"""Dependências de autenticação e autorização das rotas."""
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Papel, Usuario
from .errors import NaoAutenticado, Proibido
from .security import decodificar_token

_bearer = HTTPBearer(auto_error=False, description="Cole o token devolvido por POST /auth/login")

DB = Annotated[Session, Depends(get_db)]


def get_usuario_atual(
    db: DB,
    credenciais: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> Usuario:
    if credenciais is None:
        raise NaoAutenticado("Faça login para continuar.")
    try:
        payload = decodificar_token(credenciais.credentials)
        usuario_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise NaoAutenticado("Sessão inválida ou expirada. Entre novamente.")
    usuario = db.get(Usuario, usuario_id)
    if usuario is None or not usuario.ativo:
        raise NaoAutenticado("Usuário inexistente ou desativado.")
    return usuario


UsuarioAtual = Annotated[Usuario, Depends(get_usuario_atual)]


def exigir_papel(*papeis: Papel):
    def _verificar(usuario: UsuarioAtual) -> Usuario:
        if usuario.papel not in papeis:
            raise Proibido("Seu perfil não tem permissão para esta ação.")
        return usuario

    return _verificar


Admin = Annotated[Usuario, Depends(exigir_papel(Papel.ADMIN))]
Aluno = Annotated[Usuario, Depends(exigir_papel(Papel.ALUNO))]
Professor = Annotated[Usuario, Depends(exigir_papel(Papel.PROFESSOR))]
