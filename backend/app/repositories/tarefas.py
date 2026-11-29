from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..models import Comentario, StatusTarefa, Tarefa, Trabalho


def _n_comentarios():
    return (
        select(func.count(Comentario.id))
        .where(Comentario.tarefa_id == Tarefa.id)
        .correlate(Tarefa)
        .scalar_subquery()
        .label("n_comentarios")
    )


def _opcoes():
    return (joinedload(Tarefa.responsavel), joinedload(Tarefa.trabalho))


def listar_do_trabalho(
    db: Session, trabalho_id: int, *, status: StatusTarefa | None, responsavel_id: int | None, busca: str | None
):
    consulta = (
        select(Tarefa, _n_comentarios())
        .where(Tarefa.trabalho_id == trabalho_id)
        .options(*_opcoes())
        .order_by(Tarefa.prazo, Tarefa.id)
    )
    if status:
        consulta = consulta.where(Tarefa.status == status)
    if responsavel_id:
        consulta = consulta.where(Tarefa.responsavel_id == responsavel_id)
    if busca:
        consulta = consulta.where(Tarefa.titulo.ilike(f"%{busca.strip()}%"))
    return db.execute(consulta).all()


def listar_do_responsavel(
    db: Session, usuario_id: int, *, status: str | None, pagina: int, tamanho: int
):
    filtros = [Tarefa.responsavel_id == usuario_id, Trabalho.ativo.is_(True)]
    if status == "ABERTAS":
        filtros.append(Tarefa.status != StatusTarefa.CONCLUIDA)
    elif status:
        filtros.append(Tarefa.status == status)

    total = db.scalar(select(func.count(Tarefa.id)).join(Tarefa.trabalho).where(*filtros)) or 0
    consulta = (
        select(Tarefa, _n_comentarios())
        .join(Tarefa.trabalho)
        .where(*filtros)
        .options(*_opcoes())
        .order_by(Tarefa.prazo, Tarefa.id)
        .limit(tamanho)
        .offset((pagina - 1) * tamanho)
    )
    return db.execute(consulta).all(), total


def obter(db: Session, tarefa_id: int):
    return db.execute(
        select(Tarefa, _n_comentarios()).where(Tarefa.id == tarefa_id).options(*_opcoes())
    ).one_or_none()
