from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import Usuario


def por_email(db: Session, email: str) -> Usuario | None:
    return db.scalar(select(Usuario).where(Usuario.email == email.lower()))


def listar(db: Session, *, busca: str | None, papel: str | None, pagina: int, tamanho: int):
    filtros = []
    if busca:
        termo = f"%{busca.strip()}%"
        filtros.append(or_(Usuario.nome.ilike(termo), Usuario.email.ilike(termo)))
    if papel:
        filtros.append(Usuario.papel == papel)
    total = db.scalar(select(func.count(Usuario.id)).where(*filtros)) or 0
    itens = db.scalars(
        select(Usuario).where(*filtros).order_by(Usuario.nome).limit(tamanho).offset((pagina - 1) * tamanho)
    ).all()
    return list(itens), total
