"""Hash de senha (bcrypt) e emissão/validação de JWT."""
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

from ..config import get_settings


def gerar_hash(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt()).decode("ascii")


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        return bcrypt.checkpw(senha.encode("utf-8"), senha_hash.encode("ascii"))
    except ValueError:
        return False


def criar_token(usuario_id: int, papel: str) -> tuple[str, int]:
    s = get_settings()
    expira_em = timedelta(minutes=s.jwt_expira_minutos)
    agora = datetime.now(timezone.utc)
    payload = {"sub": str(usuario_id), "papel": papel, "iat": agora, "exp": agora + expira_em}
    return jwt.encode(payload, s.jwt_secret, algorithm=s.jwt_algoritmo), int(expira_em.total_seconds())


def decodificar_token(token: str) -> dict:
    """Levanta jwt.PyJWTError se o token for inválido ou estiver expirado."""
    s = get_settings()
    return jwt.decode(token, s.jwt_secret, algorithms=[s.jwt_algoritmo], options={"require": ["exp", "sub"]})
