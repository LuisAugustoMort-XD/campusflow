from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from ..models import Disciplina, disciplina_professor


def listar(db: Session, *, incluir_inativas: bool, busca: str | None, pagina: int, tamanho: int):
    filtros = []
    if not incluir_inativas:
        filtros.append(Disciplina.ativo.is_(True))
    if busca:
        termo = f"%{busca.strip()}%"
        filtros.append(or_(Disciplina.nome.ilike(termo), Disciplina.codigo.ilike(termo)))
    total = db.scalar(select(func.count(Disciplina.id)).where(*filtros)) or 0
    itens = db.scalars(
        select(Disciplina)
        .where(*filtros)
        .options(selectinload(Disciplina.professores))
        .order_by(Disciplina.ativo.desc(), Disciplina.nome)
        .limit(tamanho)
        .offset((pagina - 1) * tamanho)
    ).all()
    return list(itens), total


def do_professor(db: Session, professor_id: int) -> list[Disciplina]:
    return list(
        db.scalars(
            select(Disciplina)
            .join(disciplina_professor, disciplina_professor.c.disciplina_id == Disciplina.id)
            .where(disciplina_professor.c.professor_id == professor_id)
            .options(selectinload(Disciplina.professores))
            .order_by(Disciplina.nome)
        )
    )


def por_codigo(db: Session, codigo: str) -> Disciplina | None:
    return db.scalar(select(Disciplina).where(Disciplina.codigo == codigo))
