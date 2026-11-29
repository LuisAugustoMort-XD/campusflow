"""Testes rodam contra um PostgreSQL real (o mesmo banco da produção),
criado pelas migrations do Alembic. Defina TEST_DATABASE_URL para apontar o banco de testes."""
import os
import tempfile
from datetime import date, timedelta

import pytest

os.environ["DATABASE_URL"] = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://postgres:postgres@localhost:5432/campusflow_teste"
)
os.environ.setdefault("JWT_SECRET", "segredo-somente-para-testes-0123456789abcdef")
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="cf-uploads-")
os.environ["FRONTEND_ORIGIN"] = "http://localhost:5173"

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from app.core.security import gerar_hash  # noqa: E402
from app.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Disciplina, Papel, Usuario  # noqa: E402

SENHA = "senha123"
TABELAS = "comentario, arquivo, tarefa, convite, participacao, trabalho, disciplina_professor, disciplina, usuario"


@pytest.fixture(scope="session", autouse=True)
def banco():
    with engine.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(os.path.dirname(__file__), "..", "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(os.path.dirname(__file__), "..", "alembic"))
    command.upgrade(cfg, "head")
    yield


@pytest.fixture(autouse=True)
def limpar():
    yield
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {TABELAS} RESTART IDENTITY CASCADE"))


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def db():
    s = SessionLocal()
    yield s
    s.close()


_HASH = gerar_hash(SENHA)


def criar_usuario(db, nome, papel=Papel.ALUNO) -> Usuario:
    u = Usuario(nome=nome, email=f"{nome.lower()}@x.edu", senha_hash=_HASH, papel=papel, ativo=True)
    db.add(u)
    db.commit()
    return u


def auth(client, usuario: Usuario) -> dict:
    r = client.post("/auth/login", json={"email": usuario.email, "senha": SENHA})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def amanha(dias=1) -> str:
    return (date.today() + timedelta(days=dias)).isoformat()


class Cenario:
    """Trabalho com líder, dois integrantes, uma tarefa de cada integrante e um professor."""

    def __init__(self, client, db):
        self.client = client
        self.admin = criar_usuario(db, "Admin", Papel.ADMIN)
        self.prof = criar_usuario(db, "Prof", Papel.PROFESSOR)
        self.outro_prof = criar_usuario(db, "Outroprof", Papel.PROFESSOR)
        self.lider = criar_usuario(db, "Lider")
        self.aluno = criar_usuario(db, "Aluno")
        self.colega = criar_usuario(db, "Colega")
        self.estranho = criar_usuario(db, "Estranho")
        disc = Disciplina(codigo="ES", nome="Eng. Software", ativo=True)
        disc.professores = [db.get(Usuario, self.prof.id)]
        db.add(disc)
        db.commit()
        self.disc_id = disc.id

        self.h = {u: auth(client, getattr(self, u)) for u in
                  ("admin", "prof", "outro_prof", "lider", "aluno", "colega", "estranho")}

        r = client.post("/trabalhos", headers=self.h["lider"], json={
            "nome": "Trabalho Um", "disciplina_id": self.disc_id, "descricao": "d",
            "prazo_entrega": amanha(30), "max_integrantes": 4,
        })
        assert r.status_code == 201, r.text
        self.trab_id = r.json()["id"]
        for nome in ("aluno", "colega"):
            r = client.post(f"/trabalhos/{self.trab_id}/convites", headers=self.h["lider"],
                            json={"email": getattr(self, nome).email})
            assert r.status_code == 201, r.text
            r = client.post(f"/convites/{r.json()['id']}/aceitar", headers=self.h[nome])
            assert r.status_code == 200, r.text
        self.tarefa_id = self.nova_tarefa(self.aluno, "Minha")
        self.tarefa_colega_id = self.nova_tarefa(self.colega, "Do colega")

    def nova_tarefa(self, responsavel, titulo):
        r = self.client.post(f"/trabalhos/{self.trab_id}/tarefas", headers=self.h["lider"], json={
            "titulo": titulo, "responsavel_id": responsavel.id, "prazo": amanha(5)})
        assert r.status_code == 201, r.text
        return r.json()["id"]


@pytest.fixture
def c(client, db):
    return Cenario(client, db)
