"""Consultas de trabalhos (sempre parametrizadas via ORM)."""
from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session, joinedload

from ..models import (
    Papel,
    Participacao,
    StatusTarefa,
    Tarefa,
    Trabalho,
    Usuario,
    disciplina_professor,
)


def _agregados(usuario_id: int):
    total = (
        select(func.count(Tarefa.id)).where(Tarefa.trabalho_id == Trabalho.id).correlate(Trabalho).scalar_subquery()
    )
    concluidas = (
        select(func.count(Tarefa.id))
        .where(Tarefa.trabalho_id == Trabalho.id, Tarefa.status == StatusTarefa.CONCLUIDA)
        .correlate(Trabalho)
        .scalar_subquery()
    )
    membros = (
        select(func.count(Participacao.id))
        .where(Participacao.trabalho_id == Trabalho.id)
        .correlate(Trabalho)
        .scalar_subquery()
    )
    meu_papel = (
        select(Participacao.papel)
        .where(Participacao.trabalho_id == Trabalho.id, Participacao.aluno_id == usuario_id)
        .correlate(Trabalho)
        .scalar_subquery()
    )
    return total.label("total"), concluidas.label("concluidas"), membros.label("membros"), meu_papel.label("meu_papel")


def _escopo(consulta: Select, usuario: Usuario) -> Select:
    """Restringe aos trabalhos que o usuário pode ver."""
    if usuario.papel == Papel.ALUNO:
        return consulta.where(
            Trabalho.id.in_(select(Participacao.trabalho_id).where(Participacao.aluno_id == usuario.id))
        )
    if usuario.papel == Papel.PROFESSOR:
        return consulta.where(
            Trabalho.disciplina_id.in_(
                select(disciplina_professor.c.disciplina_id).where(disciplina_professor.c.professor_id == usuario.id)
            )
        )
    return consulta.where(False)  # admin não acessa dados dos grupos


def listar(
    db: Session,
    usuario: Usuario,
    *,
    busca: str | None,
    disciplina_id: int | None,
    situacao: str,
    pagina: int,
    tamanho: int,
):
    filtros = []
    if busca:
        filtros.append(Trabalho.nome.ilike(f"%{busca.strip()}%"))
    if disciplina_id:
        filtros.append(Trabalho.disciplina_id == disciplina_id)
    if situacao == "ativos":
        filtros.append(Trabalho.ativo.is_(True))
    elif situacao == "arquivados":
        filtros.append(Trabalho.ativo.is_(False))

    base = _escopo(select(Trabalho.id), usuario).where(*filtros)
    total = db.scalar(select(func.count()).select_from(base.subquery())) or 0

    consulta = (
        _escopo(select(Trabalho, *_agregados(usuario.id)), usuario)
        .where(*filtros)
        .options(joinedload(Trabalho.disciplina), joinedload(Trabalho.lider))
        .order_by(Trabalho.ativo.desc(), Trabalho.prazo_entrega, Trabalho.id)
        .limit(tamanho)
        .offset((pagina - 1) * tamanho)
    )
    return db.execute(consulta).all(), total


def obter_com_agregados(db: Session, usuario: Usuario, trabalho_id: int):
    consulta = (
        select(Trabalho, *_agregados(usuario.id))
        .where(Trabalho.id == trabalho_id)
        .options(joinedload(Trabalho.disciplina), joinedload(Trabalho.lider))
    )
    return db.execute(consulta).one()


def contagem_por_status(db: Session, trabalho_id: int) -> dict[str, int]:
    linhas = db.execute(
        select(Tarefa.status, func.count()).where(Tarefa.trabalho_id == trabalho_id).group_by(Tarefa.status)
    ).all()
    return {status: n for status, n in linhas}


def integrantes(db: Session, trabalho_id: int) -> list[Participacao]:
    return list(
        db.scalars(
            select(Participacao)
            .join(Participacao.aluno)
            .where(Participacao.trabalho_id == trabalho_id)
            .options(joinedload(Participacao.aluno))
            .order_by(Participacao.papel.desc(), Usuario.nome)  # LIDER antes de INTEGRANTE
        )
    )


def contar_integrantes(db: Session, trabalho_id: int) -> int:
    return db.scalar(select(func.count(Participacao.id)).where(Participacao.trabalho_id == trabalho_id)) or 0
