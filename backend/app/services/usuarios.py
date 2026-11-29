from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from ..config import get_settings
from ..core.errors import Conflito, NaoAutenticado, NaoEncontrado, RegraViolada
from ..core.security import criar_token, gerar_hash, verificar_senha
from ..models import Papel, Participacao, Usuario, disciplina_professor
from ..repositories import usuarios as repo
from ..schemas.usuario import PerfilIn, RegistroIn, UsuarioAdminIn, UsuarioAdminUpdate


def _validar_dominio(email: str) -> None:
    dominio = get_settings().dominio_institucional.strip().lower()
    if dominio and not email.endswith("@" + dominio):
        raise RegraViolada(f"Use seu e-mail institucional (@{dominio}).", campo="email")


def _criar(db: Session, dados: RegistroIn, papel: Papel) -> Usuario:
    if repo.por_email(db, dados.email):
        raise Conflito("Já existe uma conta com este e-mail.", campo="email")
    usuario = Usuario(
        nome=dados.nome.strip(), email=dados.email, senha_hash=gerar_hash(dados.senha), papel=papel, ativo=True
    )
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario


def registrar(db: Session, dados: RegistroIn) -> Usuario:
    """Cadastro público: sempre cria um ALUNO."""
    _validar_dominio(dados.email)
    return _criar(db, dados, Papel.ALUNO)


def autenticar(db: Session, email: str, senha: str) -> tuple[Usuario, str, int]:
    usuario = repo.por_email(db, email)
    if usuario is None or not verificar_senha(senha, usuario.senha_hash):
        raise NaoAutenticado("E-mail ou senha incorretos.")
    if not usuario.ativo:
        raise NaoAutenticado("Esta conta foi desativada.")
    token, expira = criar_token(usuario.id, usuario.papel)
    return usuario, token, expira


def atualizar_perfil(db: Session, usuario: Usuario, dados: PerfilIn) -> Usuario:
    if dados.nome:
        usuario.nome = dados.nome.strip()
    if dados.nova_senha:
        if not dados.senha_atual or not verificar_senha(dados.senha_atual, usuario.senha_hash):
            raise RegraViolada("Senha atual incorreta.", campo="senha_atual")
        usuario.senha_hash = gerar_hash(dados.nova_senha)
    db.commit()
    db.refresh(usuario)
    return usuario


# --- Administração -----------------------------------------------------------
def _tem_vinculos(db: Session, usuario: Usuario) -> bool:
    participa = db.scalar(select(exists().where(Participacao.aluno_id == usuario.id)))
    leciona = db.scalar(select(exists().where(disciplina_professor.c.professor_id == usuario.id)))
    return bool(participa or leciona)


def criar_por_admin(db: Session, dados: UsuarioAdminIn) -> Usuario:
    return _criar(db, dados, dados.papel)


def atualizar_por_admin(db: Session, admin: Usuario, usuario_id: int, dados: UsuarioAdminUpdate) -> Usuario:
    usuario = db.get(Usuario, usuario_id)
    if usuario is None:
        raise NaoEncontrado("Usuário não encontrado.")
    if usuario.id == admin.id and (dados.ativo is False or (dados.papel and dados.papel != Papel.ADMIN)):
        raise Conflito("Você não pode desativar ou rebaixar a própria conta.")
    if dados.papel and dados.papel != usuario.papel and _tem_vinculos(db, usuario):
        raise Conflito("Não é possível mudar o perfil de quem já participa de grupos ou leciona disciplinas.")
    if dados.nome is not None:
        usuario.nome = dados.nome.strip()
    if dados.papel is not None:
        usuario.papel = dados.papel
    if dados.ativo is not None:
        usuario.ativo = dados.ativo
    db.commit()
    db.refresh(usuario)
    return usuario


def listar(db: Session, **filtros):
    return repo.listar(db, **filtros)
