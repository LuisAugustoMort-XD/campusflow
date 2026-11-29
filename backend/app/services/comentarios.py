"""UC06: comentários. tarefa_id nulo = comentário geral do trabalho."""
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from ..core.errors import NaoEncontrado, Proibido
from ..models import Comentario, Tarefa, Usuario
from ..schemas.tarefa import AutorOut, ComentarioIn, ComentarioOut
from .permissoes import acessar_trabalho


def _montar(c: Comentario, lider_id: int) -> ComentarioOut:
    return ComentarioOut(
        id=c.id, texto=c.texto, tarefa_id=c.tarefa_id, criado_em=c.criado_em,
        autor=AutorOut.model_validate(c.autor), autor_eh_lider=c.autor_id == lider_id,
    )


def _tarefa(db: Session, trabalho_id: int, tarefa_id: int | None) -> Tarefa | None:
    if tarefa_id is None:
        return None
    tarefa = db.get(Tarefa, tarefa_id)
    if tarefa is None or tarefa.trabalho_id != trabalho_id:
        raise NaoEncontrado("Tarefa não encontrada neste trabalho.")
    return tarefa


def listar(db: Session, usuario: Usuario, trabalho_id: int, tarefa_id: int | None) -> list[ComentarioOut]:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    _tarefa(db, trabalho_id, tarefa_id)
    consulta = (
        select(Comentario)
        .where(Comentario.trabalho_id == trabalho_id)
        .where(Comentario.tarefa_id == tarefa_id if tarefa_id else Comentario.tarefa_id.is_(None))
        .options(joinedload(Comentario.autor))
        .order_by(Comentario.criado_em, Comentario.id)
    )
    return [_montar(c, acesso.trabalho.lider_id) for c in db.scalars(consulta)]


def criar(db: Session, usuario: Usuario, trabalho_id: int, dados: ComentarioIn) -> ComentarioOut:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_ativo()
    tarefa = _tarefa(db, trabalho_id, dados.tarefa_id)
    if not acesso.pode_comentar(tarefa):
        raise Proibido("Integrantes só podem comentar nas próprias tarefas.")
    comentario = Comentario(trabalho_id=trabalho_id, tarefa_id=dados.tarefa_id, autor_id=usuario.id, texto=dados.texto)
    db.add(comentario)
    db.commit()
    db.refresh(comentario)
    return _montar(comentario, acesso.trabalho.lider_id)
