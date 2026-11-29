"""Regras de acesso de um usuário a um trabalho.

Centralizadas aqui para que todos os serviços apliquem exatamente as mesmas regras:

- Integrante: vê o trabalho; altera status, comenta e anexa só nas próprias tarefas
  (anexos gerais do trabalho também são permitidos).
- Líder: tudo do integrante + gerencia trabalho, integrantes e tarefas; comenta e anexa em tudo.
- Professor da disciplina: vê tudo e comenta em tudo; não altera nada.
- Qualquer outro usuário (inclusive admin): sem acesso aos dados do grupo.
"""
from dataclasses import dataclass

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from ..core.errors import Conflito, NaoEncontrado, Proibido
from ..models import Papel, PapelGrupo, Participacao, Tarefa, Trabalho, Usuario, disciplina_professor


@dataclass
class Acesso:
    usuario: Usuario
    trabalho: Trabalho
    papel_grupo: PapelGrupo | None
    professor: bool

    @property
    def membro(self) -> bool:
        return self.papel_grupo is not None

    @property
    def lider(self) -> bool:
        return self.papel_grupo == PapelGrupo.LIDER

    @property
    def pode_ver(self) -> bool:
        return self.membro or self.professor

    @property
    def pode_gerenciar(self) -> bool:
        return self.lider

    def pode_comentar(self, tarefa: Tarefa | None = None) -> bool:
        if self.professor or self.lider:
            return True
        return self.membro and tarefa is not None and tarefa.responsavel_id == self.usuario.id

    def pode_anexar(self, tarefa: Tarefa | None = None) -> bool:
        if self.lider:
            return True
        return self.membro and (tarefa is None or tarefa.responsavel_id == self.usuario.id)

    def pode_alterar_status(self, tarefa: Tarefa) -> bool:
        return self.membro and tarefa.responsavel_id == self.usuario.id

    # --- verificações que levantam erro -----------------------------------
    def exigir_gerenciar(self) -> None:
        if not self.pode_gerenciar:
            raise Proibido("Apenas o líder do trabalho pode realizar esta ação.")

    def exigir_ativo(self) -> None:
        if not self.trabalho.ativo:
            raise Conflito("Este trabalho está arquivado. Reative-o para fazer alterações.")


def montar_acesso(db: Session, usuario: Usuario, trabalho: Trabalho) -> Acesso:
    papel = None
    if usuario.papel == Papel.ALUNO:
        papel = db.scalar(
            select(Participacao.papel).where(
                Participacao.trabalho_id == trabalho.id, Participacao.aluno_id == usuario.id
            )
        )
    professor = usuario.papel == Papel.PROFESSOR and bool(
        db.scalar(
            select(
                exists().where(
                    disciplina_professor.c.disciplina_id == trabalho.disciplina_id,
                    disciplina_professor.c.professor_id == usuario.id,
                )
            )
        )
    )
    return Acesso(usuario, trabalho, PapelGrupo(papel) if papel else None, professor)


def acessar_trabalho(db: Session, usuario: Usuario, trabalho_id: int) -> Acesso:
    """Carrega o trabalho e garante que o usuário pode vê-lo (404 se não existe, 403 se não tem acesso)."""
    trabalho = db.get(Trabalho, trabalho_id)
    if trabalho is None:
        raise NaoEncontrado("Trabalho não encontrado.")
    acesso = montar_acesso(db, usuario, trabalho)
    if not acesso.pode_ver:
        raise Proibido("Você não tem acesso a este trabalho.")
    return acesso
