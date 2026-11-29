from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import Conflito, NaoEncontrado, RegraViolada
from ..models import Disciplina, Papel, Usuario
from ..repositories import disciplinas as repo
from ..schemas.disciplina import DisciplinaIn, DisciplinaUpdate


def obter(db: Session, disciplina_id: int) -> Disciplina:
    disciplina = db.get(Disciplina, disciplina_id)
    if disciplina is None:
        raise NaoEncontrado("Disciplina não encontrada.")
    return disciplina


def _codigo_livre(db: Session, codigo: str, exceto_id: int | None = None) -> None:
    existente = repo.por_codigo(db, codigo)
    if existente and existente.id != exceto_id:
        raise Conflito("Já existe uma disciplina com este código.", campo="codigo")


def criar(db: Session, dados: DisciplinaIn) -> Disciplina:
    _codigo_livre(db, dados.codigo)
    disciplina = Disciplina(codigo=dados.codigo, nome=dados.nome, ativo=True)
    db.add(disciplina)
    db.commit()
    db.refresh(disciplina)
    return disciplina


def atualizar(db: Session, disciplina_id: int, dados: DisciplinaUpdate) -> Disciplina:
    disciplina = obter(db, disciplina_id)
    _codigo_livre(db, dados.codigo, exceto_id=disciplina.id)
    disciplina.codigo, disciplina.nome = dados.codigo, dados.nome
    if dados.ativo is not None:
        disciplina.ativo = dados.ativo
    db.commit()
    db.refresh(disciplina)
    return disciplina


def desativar(db: Session, disciplina_id: int) -> None:
    """Exclusão lógica: a disciplina some das listas, mas os trabalhos antigos continuam íntegros."""
    disciplina = obter(db, disciplina_id)
    disciplina.ativo = False
    db.commit()


def definir_professores(db: Session, disciplina_id: int, professor_ids: list[int]) -> Disciplina:
    disciplina = obter(db, disciplina_id)
    ids = set(professor_ids)
    professores = list(db.scalars(select(Usuario).where(Usuario.id.in_(ids)))) if ids else []
    invalidos = ids - {p.id for p in professores if p.papel == Papel.PROFESSOR and p.ativo}
    if invalidos:
        raise RegraViolada(
            f"Os usuários {sorted(invalidos)} não são professores ativos.", campo="professor_ids"
        )
    disciplina.professores = professores
    db.commit()
    db.refresh(disciplina)
    return disciplina


def listar(db: Session, **filtros):
    return repo.listar(db, **filtros)


def do_professor(db: Session, professor: Usuario) -> list[Disciplina]:
    return repo.do_professor(db, professor.id)
