"""UC02: convites para o grupo.

`aceitar` é a operação de negócio transacional do sistema: em uma única transação
ela trava o trabalho, confere as vagas, marca o convite como aceito e cria a
participação. Se o grupo estiver completo, nada é gravado e a API devolve 409.
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from ..core.errors import Conflito, NaoEncontrado, RegraViolada
from ..models import Convite, Papel, PapelGrupo, Participacao, StatusConvite, Trabalho, Usuario
from ..repositories import trabalhos as repo_trabalhos
from ..repositories import usuarios as repo_usuarios
from .permissoes import acessar_trabalho
from .util import agora, transacao


def _opcoes():
    return (
        joinedload(Convite.trabalho).joinedload(Trabalho.disciplina),
        joinedload(Convite.convidado),
        joinedload(Convite.convidado_por),
    )


def _pendentes(db: Session, trabalho_id: int) -> int:
    return db.scalar(
        select(func.count(Convite.id)).where(
            Convite.trabalho_id == trabalho_id, Convite.status == StatusConvite.PENDENTE
        )
    ) or 0


def convidar(db: Session, lider: Usuario, trabalho_id: int, email: str) -> Convite:
    acesso = acessar_trabalho(db, lider, trabalho_id)
    acesso.exigir_gerenciar()
    acesso.exigir_ativo()
    trabalho = acesso.trabalho

    aluno = repo_usuarios.por_email(db, email)
    if aluno is None or not aluno.ativo:
        raise RegraViolada("Nenhum aluno cadastrado com este e-mail.", campo="email")
    if aluno.papel != Papel.ALUNO:
        raise RegraViolada("Este e-mail não pertence a um aluno.", campo="email")
    if db.scalar(select(Participacao.id).where(Participacao.trabalho_id == trabalho.id, Participacao.aluno_id == aluno.id)):
        raise Conflito("Este aluno já faz parte do grupo.", campo="email")
    if db.scalar(
        select(Convite.id).where(
            Convite.trabalho_id == trabalho.id, Convite.convidado_id == aluno.id, Convite.status == StatusConvite.PENDENTE
        )
    ):
        raise Conflito("Já existe um convite pendente para este aluno.", campo="email")
    ocupadas = repo_trabalhos.contar_integrantes(db, trabalho.id) + _pendentes(db, trabalho.id)
    if ocupadas >= trabalho.max_integrantes:
        raise Conflito(
            f"Todas as {trabalho.max_integrantes} vagas estão ocupadas ou reservadas por convites pendentes."
        )

    convite = Convite(trabalho_id=trabalho.id, convidado_id=aluno.id, convidado_por_id=lider.id,
                      status=StatusConvite.PENDENTE)
    db.add(convite)
    db.commit()
    return obter(db, convite.id)


def obter(db: Session, convite_id: int) -> Convite:
    convite = db.scalar(select(Convite).where(Convite.id == convite_id).options(*_opcoes()))
    if convite is None:
        raise NaoEncontrado("Convite não encontrado.")
    return convite


def pendentes_do_trabalho(db: Session, usuario: Usuario, trabalho_id: int) -> list[Convite]:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_gerenciar()
    return list(
        db.scalars(
            select(Convite)
            .where(Convite.trabalho_id == trabalho_id, Convite.status == StatusConvite.PENDENTE)
            .options(*_opcoes())
            .order_by(Convite.criado_em.desc())
        )
    )


def meus(db: Session, aluno: Usuario) -> list[Convite]:
    return list(
        db.scalars(
            select(Convite)
            .join(Convite.trabalho)
            .where(
                Convite.convidado_id == aluno.id,
                Convite.status == StatusConvite.PENDENTE,
                Trabalho.ativo.is_(True),
            )
            .options(*_opcoes())
            .order_by(Convite.criado_em.desc())
        )
    )


def _meu_convite_pendente(db: Session, aluno: Usuario, convite_id: int) -> Convite:
    convite = db.scalar(select(Convite).where(Convite.id == convite_id).with_for_update())
    if convite is None or convite.convidado_id != aluno.id:
        raise NaoEncontrado("Convite não encontrado.")
    if convite.status != StatusConvite.PENDENTE:
        raise Conflito("Este convite já foi respondido ou cancelado.")
    return convite


def aceitar(db: Session, aluno: Usuario, convite_id: int) -> int:
    with transacao(db):
        convite = _meu_convite_pendente(db, aluno, convite_id)
        # Trava a linha do trabalho: dois aceites simultâneos não passam do limite de vagas.
        trabalho = db.scalar(select(Trabalho).where(Trabalho.id == convite.trabalho_id).with_for_update())
        if not trabalho.ativo:
            raise Conflito("Este trabalho foi arquivado e não aceita novos integrantes.")
        integrantes = repo_trabalhos.contar_integrantes(db, trabalho.id)
        if integrantes >= trabalho.max_integrantes:
            raise Conflito(
                f"O grupo já está completo ({integrantes} de {trabalho.max_integrantes} vagas). "
                "Fale com o líder do trabalho."
            )
        convite.status = StatusConvite.ACEITO
        convite.respondido_em = agora()
        db.add(Participacao(trabalho_id=trabalho.id, aluno_id=aluno.id, papel=PapelGrupo.INTEGRANTE))
    return convite.trabalho_id


def recusar(db: Session, aluno: Usuario, convite_id: int) -> None:
    convite = _meu_convite_pendente(db, aluno, convite_id)
    convite.status = StatusConvite.RECUSADO
    convite.respondido_em = agora()
    db.commit()


def cancelar(db: Session, lider: Usuario, convite_id: int) -> None:
    convite = db.get(Convite, convite_id)
    if convite is None:
        raise NaoEncontrado("Convite não encontrado.")
    acesso = acessar_trabalho(db, lider, convite.trabalho_id)
    acesso.exigir_gerenciar()
    if convite.status != StatusConvite.PENDENTE:
        raise Conflito("Só é possível cancelar convites pendentes.")
    convite.status = StatusConvite.CANCELADO
    convite.respondido_em = agora()
    db.commit()
