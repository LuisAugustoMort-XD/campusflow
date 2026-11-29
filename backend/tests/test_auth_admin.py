"""Autenticação (JWT, hash), perfis e CRUD de disciplinas pelo administrador."""
from sqlalchemy import select

from app.models import Papel, Usuario

from .conftest import auth, criar_usuario


def test_registro_cria_aluno_com_senha_em_hash(client, db):
    r = client.post("/auth/registro", json={"nome": "Nova Aluna", "email": "Nova@X.edu", "senha": "abc12345"})
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["papel"] == "ALUNO" and corpo["email"] == "nova@x.edu"
    assert "senha" not in corpo and "senha_hash" not in corpo
    u = db.scalar(select(Usuario).where(Usuario.email == "nova@x.edu"))
    assert u.senha_hash.startswith("$2b$") and "abc12345" not in u.senha_hash


def test_email_unico(client):
    dados = {"nome": "Fulano", "email": "f@x.edu", "senha": "abc12345"}
    assert client.post("/auth/registro", json=dados).status_code == 201
    r = client.post("/auth/registro", json=dados)
    assert r.status_code == 409
    assert r.json()["erro"]["campos"][0]["campo"] == "email"


def test_validacao_devolve_422_padronizado(client):
    r = client.post("/auth/registro", json={"nome": "A", "email": "invalido", "senha": "123"})
    assert r.status_code == 422
    campos = {c["campo"] for c in r.json()["erro"]["campos"]}
    assert {"nome", "email", "senha"} <= campos


def test_login_devolve_jwt_e_rejeita_senha_errada(client, db):
    u = criar_usuario(db, "Joana")
    r = client.post("/auth/login", json={"email": u.email, "senha": "senha123"})
    assert r.status_code == 200 and r.json()["token_type"] == "bearer"
    assert r.json()["access_token"].count(".") == 2
    assert client.post("/auth/login", json={"email": u.email, "senha": "errada99"}).status_code == 401


def test_token_ausente_ou_invalido_401(client):
    assert client.get("/auth/me").status_code == 401
    r = client.get("/auth/me", headers={"Authorization": "Bearer abc.def.ghi"})
    assert r.status_code == 401
    assert r.json()["erro"]["codigo"] == "NAO_AUTENTICADO"


def test_usuario_desativado_perde_acesso(client, db):
    admin = criar_usuario(db, "Root", Papel.ADMIN)
    u = criar_usuario(db, "Saindo")
    h = auth(client, u)
    client.patch(f"/usuarios/{u.id}", headers=auth(client, admin), json={"ativo": False})
    assert client.get("/auth/me", headers=h).status_code == 401


def test_editar_proprio_perfil(client, db):
    u = criar_usuario(db, "Perfil")
    h = auth(client, u)
    r = client.put("/auth/me", headers=h, json={"nova_senha": "outra1234", "senha_atual": "errada"})
    assert r.status_code == 422
    r = client.put("/auth/me", headers=h, json={"nome": "Perfil Novo", "nova_senha": "outra1234", "senha_atual": "senha123"})
    assert r.status_code == 200 and r.json()["nome"] == "Perfil Novo"
    assert client.post("/auth/login", json={"email": u.email, "senha": "outra1234"}).status_code == 200


def test_rotas_admin_401_sem_token_e_403_para_outros_perfis(client, db):
    aluno = criar_usuario(db, "Comum")
    prof = criar_usuario(db, "Docente", Papel.PROFESSOR)
    corpo = {"codigo": "X1", "nome": "Xis"}
    assert client.get("/usuarios").status_code == 401
    assert client.post("/disciplinas", json=corpo).status_code == 401
    for u in (aluno, prof):
        h = auth(client, u)
        assert client.get("/usuarios", headers=h).status_code == 403
        assert client.post("/disciplinas", headers=h, json=corpo).status_code == 403
        assert client.delete("/disciplinas/1", headers=h).status_code == 403


def test_crud_disciplinas(client, db):
    h = auth(client, criar_usuario(db, "Root", Papel.ADMIN))
    prof = criar_usuario(db, "Docente", Papel.PROFESSOR)
    aluno = criar_usuario(db, "Comum")

    r = client.post("/disciplinas", headers=h, json={"codigo": "bd1", "nome": "Banco de Dados"})
    assert r.status_code == 201 and r.json()["codigo"] == "BD1"
    did = r.json()["id"]
    assert client.post("/disciplinas", headers=h, json={"codigo": "BD1", "nome": "Outra"}).status_code == 409

    r = client.put(f"/disciplinas/{did}", headers=h, json={"codigo": "BD1", "nome": "Banco de Dados I"})
    assert r.status_code == 200 and r.json()["nome"] == "Banco de Dados I"

    assert client.put(f"/disciplinas/{did}/professores", headers=h,
                      json={"professor_ids": [aluno.id]}).status_code == 422
    r = client.put(f"/disciplinas/{did}/professores", headers=h, json={"professor_ids": [prof.id]})
    assert [p["id"] for p in r.json()["professores"]] == [prof.id]

    assert client.delete(f"/disciplinas/{did}", headers=h).status_code == 204
    assert client.get("/disciplinas", headers=h).json()["total"] == 0  # desativada some da lista
    r = client.get("/disciplinas?incluir_inativas=true", headers=h)
    assert r.json()["itens"][0]["ativo"] is False  # mas continua no banco (soft delete)
    assert client.get("/disciplinas?incluir_inativas=true", headers=auth(client, aluno)).status_code == 403


def test_admin_cadastra_professor_e_lista_com_busca(client, db):
    h = auth(client, criar_usuario(db, "Root", Papel.ADMIN))
    r = client.post("/usuarios", headers=h, json={
        "nome": "Prof Novo", "email": "pn@x.edu", "senha": "abc12345", "papel": "PROFESSOR"})
    assert r.status_code == 201 and r.json()["papel"] == "PROFESSOR"
    r = client.get("/usuarios?busca=novo&papel=PROFESSOR", headers=h)
    assert r.json()["total"] == 1
