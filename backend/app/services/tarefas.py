"""UC03 (criar), UC04 (status) e gestão de tarefas pelo líder."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..core.errors import NaoEncontrado, Proibido, RegraViolada
from ..models import Participacao, StatusTarefa, Tarefa, Usuario
from ..repositories import tarefas as repo
from ..schemas.tarefa import PermissoesTarefa, TarefaDetalheOut, TarefaIn, TarefaOut
from ..schemas.usuario import UsuarioResumo
from . import arquivos as arquivos_service
from .permissoes import Acesso, acessar_trabalho
from .util import hoje


def _montar(linha) -> dict:
    tarefa, n_comentarios = linha
    return dict(
        id=tarefa.id,
        trabalho_id=tarefa.trabalho_id,
        trabalho_nome=tarefa.trabalho.nome,
        titulo=tarefa.titulo,
        detalhes=tarefa.detalhes,
        responsavel=UsuarioResumo.model_validate(tarefa.responsavel),
        prazo=tarefa.prazo,
        status=tarefa.status,
        atrasada=tarefa.status != StatusTarefa.CONCLUIDA and tarefa.prazo < hoje(),
        n_comentarios=n_comentarios or 0,
        atualizado_em=tarefa.atualizado_em,
    )


def _obter(db: Session, usuario: Usuario, tarefa_id: int) -> tuple[Acesso, tuple]:
    linha = repo.obter(db, tarefa_id)
    if linha is None:
        raise NaoEncontrado("Tarefa não encontrada.")
    acesso = acessar_trabalho(db, usuario, linha[0].trabalho_id)
    return acesso, linha


def _validar(db: Session, acesso: Acesso, dados: TarefaIn, tarefa: Tarefa | None = None) -> None:
    trabalho = acesso.trabalho
    membro = db.scalar(
        select(Participacao.id).where(
            Participacao.trabalho_id == trabalho.id, Participacao.aluno_id == dados.responsavel_id
        )
    )
    if not membro:
        raise RegraViolada("O responsável precisa ser integrante do grupo.", campo="responsavel_id")
    prazo_mudou = tarefa is None or dados.prazo != tarefa.prazo
    if prazo_mudou and dados.prazo < hoje():
        raise RegraViolada("O prazo da tarefa não pode estar no passado.", campo="prazo")
    if dados.prazo > trabalho.prazo_entrega:
        raise RegraViolada(
            f"O prazo deve ser até a entrega do trabalho ({trabalho.prazo_entrega:%d/%m/%Y}).", campo="prazo"
        )


def listar_do_trabalho(db: Session, usuario: Usuario, trabalho_id: int, **filtros) -> list[TarefaOut]:
    acessar_trabalho(db, usuario, trabalho_id)
    return [TarefaOut(**_montar(linha)) for linha in repo.listar_do_trabalho(db, trabalho_id, **filtros)]


def minhas(db: Session, aluno: Usuario, **filtros):
    linhas, total = repo.listar_do_responsavel(db, aluno.id, **filtros)
    return [TarefaOut(**_montar(linha)) for linha in linhas], total


def detalhe(db: Session, usuario: Usuario, tarefa_id: int) -> TarefaDetalheOut:
    acesso, linha = _obter(db, usuario, tarefa_id)
    tarefa = linha[0]
    ativo = acesso.trabalho.ativo
    return TarefaDetalheOut(
        **_montar(linha),
        permissoes=PermissoesTarefa(
            alterar_status=ativo and acesso.pode_alterar_status(tarefa),
            editar=ativo and acesso.pode_gerenciar,
            comentar=ativo and acesso.pode_comentar(tarefa),
            anexar=ativo and acesso.pode_anexar(tarefa),
        ),
    )


def criar(db: Session, usuario: Usuario, trabalho_id: int, dados: TarefaIn) -> int:
    acesso = acessar_trabalho(db, usuario, trabalho_id)
    acesso.exigir_gerenciar()
    acesso.exigir_ativo()
    _validar(db, acesso, dados)
    tarefa = Tarefa(**dados.model_dump(), trabalho_id=trabalho_id, criada_por_id=usuario.id,
                    status=StatusTarefa.PENDENTE)
    db.add(tarefa)
    db.commit()
    return tarefa.id


def atualizar(db: Session, usuario: Usuario, tarefa_id: int, dados: TarefaIn) -> None:
    acesso, (tarefa, _) = _obter(db, usuario, tarefa_id)
    acesso.exigir_gerenciar()
    acesso.exigir_ativo()
    _validar(db, acesso, dados, tarefa)
    for campo, valor in dados.model_dump().items():
        setattr(tarefa, campo, valor)
    db.commit()


def excluir(db: Session, usuario: Usuario, tarefa_id: int) -> None:
    acesso, (tarefa, _) = _obter(db, usuario, tarefa_id)
    acesso.exigir_gerenciar()
    acesso.exigir_ativo()
    caminhos = [a.caminho for a in arquivos_service.da_tarefa(db, tarefa.id)]
    arquivos_service.excluir_da_tarefa(db, tarefa.id)
    db.delete(tarefa)
    db.commit()
    arquivos_service.apagar_do_disco(caminhos)


def alterar_status(db: Session, usuario: Usuario, tarefa_id: int, status: StatusTarefa) -> None:
    acesso, (tarefa, _) = _obter(db, usuario, tarefa_id)
    acesso.exigir_ativo()
    if not acesso.pode_alterar_status(tarefa):
        raise Proibido("Somente o responsável pela tarefa pode alterar o status.")
    tarefa.status = status
    db.commit()


def obter_para_acesso(db: Session, usuario: Usuario, tarefa_id: int) -> tuple[Acesso, Tarefa]:
    acesso, (tarefa, _) = _obter(db, usuario, tarefa_id)
    return acesso, tarefa
