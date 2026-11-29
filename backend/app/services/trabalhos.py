from sqlalchemy.orm import Session

from ..core.errors import Conflito, NaoEncontrado, RegraViolada
from ..models import Disciplina, PapelGrupo, Participacao, Tarefa, Trabalho, Usuario
from ..repositories import trabalhos as repo
from ..schemas.disciplina import DisciplinaResumo
from ..schemas.trabalho import (
    ContagemStatus,
    IntegranteOut,
    PermissoesTrabalho,
    TrabalhoDetalheOut,
    TrabalhoIn,
    TrabalhoResumoOut,
)
from ..schemas.usuario import UsuarioResumo
from .permissoes import acessar_trabalho
from .util import hoje, transacao


# --- Montagem das respostas ---------------------------------------------------
def _resumo(linha) -> dict:
    trabalho, total, concluidas, membros, meu_papel = linha
    return dict(
        id=trabalho.id,
        nome=trabalho.nome,
        disciplina=DisciplinaResumo.model_validate(trabalho.disciplina),
        lider=UsuarioResumo.model_validate(trabalho.lider),
        prazo_entrega=trabalho.prazo_entrega,
        ativo=trabalho.ativo,
        atrasado=trabalho.prazo_entrega < hoje(),
        max_integrantes=trabalho.max_integrantes,
        n_integrantes=membros or 0,
        total_tarefas=total or 0,
        tarefas_concluidas=concluidas or 0,
        progresso=round((concluidas or 0) * 100 / total) if total else 0,
        meu_papel=meu_papel,
    )


def listar(db: Session, usuario: Usuario, **filtros):
    linhas, total = repo.listar(db, usuario, **filtros)
    return [TrabalhoResumoOut(**_resumo(linha)) for linha in linhas], total


def detalhe(db: Session, usuario: Usuario, trabalho_id: int) -> TrabalhoDetalheOut:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    linha = repo.obter_com_agregados(db, usuario, trabalho_id)
    return TrabalhoDetalheOut(
        **_resumo(linha),
        descricao=acesso.trabalho.descricao,
        integrantes=[IntegranteOut.model_validate(p) for p in repo.integrantes(db, trabalho_id)],
        contagem=ContagemStatus(**repo.contagem_por_status(db, trabalho_id)),
        permissoes=PermissoesTrabalho(
            gerenciar=acesso.pode_gerenciar and acesso.trabalho.ativo,
            comentar_geral=acesso.pode_comentar() and acesso.trabalho.ativo,
            anexar=acesso.pode_anexar() and acesso.trabalho.ativo,
        ),
    )


# --- Regras -------------------------------------------------------------------
def _validar_disciplina(db: Session, disciplina_id: int) -> None:
    disciplina = db.get(Disciplina, disciplina_id)
    if disciplina is None or not disciplina.ativo:
        raise RegraViolada("Selecione uma disciplina ativa.", campo="disciplina_id")


def criar(db: Session, aluno: Usuario, dados: TrabalhoIn) -> int:
    """UC01: cria o trabalho e registra o criador como líder, na mesma transação."""
    _validar_disciplina(db, dados.disciplina_id)
    if dados.prazo_entrega < hoje():
        raise RegraViolada("O prazo de entrega não pode estar no passado.", campo="prazo_entrega")
    with transacao(db):
        trabalho = Trabalho(**dados.model_dump(), lider_id=aluno.id, ativo=True)
        db.add(trabalho)
        db.flush()
        db.add(Participacao(trabalho_id=trabalho.id, aluno_id=aluno.id, papel=PapelGrupo.LIDER))
    return trabalho.id


def atualizar(db: Session, usuario: Usuario, trabalho_id: int, dados: TrabalhoIn) -> None:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_gerenciar()
    acesso.exigir_ativo()
    trabalho = acesso.trabalho

    if dados.disciplina_id != trabalho.disciplina_id:
        _validar_disciplina(db, dados.disciplina_id)
    if dados.prazo_entrega != trabalho.prazo_entrega:
        if dados.prazo_entrega < hoje():
            raise RegraViolada("O prazo de entrega não pode estar no passado.", campo="prazo_entrega")
        if any(t.prazo > dados.prazo_entrega for t in trabalho.tarefas):
            raise RegraViolada(
                "Existem tarefas com prazo posterior a esta data. Ajuste-as primeiro.", campo="prazo_entrega"
            )
    if dados.max_integrantes < repo.contar_integrantes(db, trabalho.id):
        raise RegraViolada(
            "O grupo já tem mais integrantes do que esse limite.", campo="max_integrantes"
        )
    for campo, valor in dados.model_dump().items():
        setattr(trabalho, campo, valor)
    db.commit()


def arquivar(db: Session, usuario: Usuario, trabalho_id: int) -> None:
    """Exclusão lógica: o trabalho fica somente leitura e sai da lista padrão."""
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_gerenciar()
    acesso.trabalho.ativo = False
    db.commit()


def reativar(db: Session, usuario: Usuario, trabalho_id: int) -> None:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_gerenciar()
    acesso.trabalho.ativo = True
    db.commit()


def remover_integrante(db: Session, usuario: Usuario, trabalho_id: int, aluno_id: int) -> None:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_gerenciar()
    acesso.exigir_ativo()
    if aluno_id == acesso.trabalho.lider_id:
        raise Conflito("O líder não pode ser removido do grupo.")
    participacao = db.query(Participacao).filter_by(trabalho_id=trabalho_id, aluno_id=aluno_id).one_or_none()
    if participacao is None:
        raise NaoEncontrado("Este aluno não faz parte do grupo.")
    if db.query(Tarefa).filter_by(trabalho_id=trabalho_id, responsavel_id=aluno_id).count():
        raise Conflito("Reatribua as tarefas deste aluno antes de removê-lo do grupo.")
    db.delete(participacao)
    db.commit()


def integrantes(db: Session, usuario: Usuario, trabalho_id: int) -> list[IntegranteOut]:
    acessar_trabalho(db, usuario, trabalho_id)
    return [IntegranteOut.model_validate(p) for p in repo.integrantes(db, trabalho_id)]
