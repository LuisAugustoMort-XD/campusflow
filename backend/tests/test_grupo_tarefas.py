"""Convites (incluindo a transação de aceite), tarefas, comentários e arquivos."""
from sqlalchemy import select

from app.models import Convite, Participacao

from .conftest import amanha, auth, criar_usuario

PDF = b"%PDF-1.4\n%teste\n"


# --- Convites e a operação transacional ---------------------------------------
def test_validacoes_do_convite(c):
    url = f"/trabalhos/{c.trab_id}/convites"
    assert c.client.post(url, headers=c.h["lider"], json={"email": "ninguem@x.edu"}).status_code == 422
    assert c.client.post(url, headers=c.h["lider"], json={"email": c.prof.email}).status_code == 422
    assert c.client.post(url, headers=c.h["lider"], json={"email": c.aluno.email}).status_code == 409
    assert c.client.post(url, headers=c.h["aluno"], json={"email": c.estranho.email}).status_code == 403
    assert c.client.post(url, headers=c.h["lider"], json={"email": c.estranho.email}).status_code == 201
    assert c.client.post(url, headers=c.h["lider"], json={"email": c.estranho.email}).status_code == 409


def test_convite_bloqueado_quando_vagas_estao_reservadas(c, client, db):
    # max_integrantes = 4; já há 3 integrantes. Um convite reserva a última vaga.
    url = f"/trabalhos/{c.trab_id}/convites"
    assert client.post(url, headers=c.h["lider"], json={"email": c.estranho.email}).status_code == 201
    outro = criar_usuario(db, "Mais")
    r = client.post(url, headers=c.h["lider"], json={"email": outro.email})
    assert r.status_code == 409 and "vagas" in r.json()["erro"]["mensagem"]


def test_aceite_com_grupo_cheio_devolve_409_e_nao_grava_nada(c, client, db):
    # Simula um convite antigo (de quando havia vaga) e o grupo lotando depois.
    url = f"/trabalhos/{c.trab_id}/convites"
    convite_id = client.post(url, headers=c.h["lider"], json={"email": c.estranho.email}).json()["id"]
    quarto = criar_usuario(db, "Quarto")
    db.add(Participacao(trabalho_id=c.trab_id, aluno_id=quarto.id, papel="INTEGRANTE"))
    db.commit()

    r = client.post(f"/convites/{convite_id}/aceitar", headers=c.h["estranho"])
    assert r.status_code == 409
    assert "completo" in r.json()["erro"]["mensagem"]
    db.expire_all()
    assert db.get(Convite, convite_id).status == "PENDENTE"  # rollback: nada foi alterado
    assert db.scalar(select(Participacao).where(Participacao.aluno_id == c.estranho.id)) is None


def test_aceite_grava_convite_e_participacao_juntos(c, client, db):
    convite_id = client.post(f"/trabalhos/{c.trab_id}/convites", headers=c.h["lider"],
                             json={"email": c.estranho.email}).json()["id"]
    assert [x["id"] for x in client.get("/convites/meus", headers=c.h["estranho"]).json()] == [convite_id]
    assert client.post(f"/convites/{convite_id}/aceitar", headers=c.h["aluno"]).status_code == 404  # não é dele
    r = client.post(f"/convites/{convite_id}/aceitar", headers=c.h["estranho"])
    assert r.status_code == 200 and r.json() == {"trabalho_id": c.trab_id}
    assert db.get(Convite, convite_id).status == "ACEITO"
    assert client.get(f"/trabalhos/{c.trab_id}", headers=c.h["estranho"]).status_code == 200
    assert client.post(f"/convites/{convite_id}/aceitar", headers=c.h["estranho"]).status_code == 409


def test_recusar_e_cancelar(c, client):
    url = f"/trabalhos/{c.trab_id}/convites"
    cid = client.post(url, headers=c.h["lider"], json={"email": c.estranho.email}).json()["id"]
    assert client.post(f"/convites/{cid}/recusar", headers=c.h["estranho"]).status_code == 204
    cid = client.post(url, headers=c.h["lider"], json={"email": c.estranho.email}).json()["id"]
    assert client.delete(f"/convites/{cid}", headers=c.h["aluno"]).status_code == 403
    assert client.delete(f"/convites/{cid}", headers=c.h["lider"]).status_code == 204
    assert client.get("/convites/meus", headers=c.h["estranho"]).json() == []


# --- Tarefas -------------------------------------------------------------------
def test_criar_tarefa_validacoes(c):
    url = f"/trabalhos/{c.trab_id}/tarefas"
    base = {"titulo": "Nova", "responsavel_id": c.aluno.id, "prazo": amanha(3)}
    assert c.client.post(url, headers=c.h["aluno"], json=base).status_code == 403
    assert c.client.post(url, headers=c.h["lider"], json={**base, "responsavel_id": c.estranho.id}).status_code == 422
    assert c.client.post(url, headers=c.h["lider"], json={**base, "prazo": amanha(-1)}).status_code == 422
    assert c.client.post(url, headers=c.h["lider"], json={**base, "prazo": amanha(60)}).status_code == 422
    assert c.client.post(url, headers=c.h["lider"], json={k: v for k, v in base.items() if k != "responsavel_id"}).status_code == 422
    assert c.client.post(url, headers=c.h["lider"], json=base).status_code == 201


def test_somente_responsavel_altera_status(c):
    url = f"/tarefas/{c.tarefa_id}/status"
    r = c.client.patch(url, headers=c.h["aluno"], json={"status": "EM_ANDAMENTO"})
    assert r.status_code == 200 and r.json()["status"] == "EM_ANDAMENTO"
    for quem in ("colega", "lider", "prof"):
        assert c.client.patch(url, headers=c.h[quem], json={"status": "CONCLUIDA"}).status_code == 403
    assert c.client.patch(url, headers=c.h["aluno"], json={"status": "FEITO"}).status_code == 422


def test_minhas_tarefas_e_lista_do_trabalho(c):
    r = c.client.get("/tarefas/minhas", headers=c.h["aluno"]).json()
    assert r["total"] == 1 and r["itens"][0]["titulo"] == "Minha"
    c.client.patch(f"/tarefas/{c.tarefa_id}/status", headers=c.h["aluno"], json={"status": "CONCLUIDA"})
    assert c.client.get("/tarefas/minhas", headers=c.h["aluno"]).json()["total"] == 0
    assert c.client.get("/tarefas/minhas?status=CONCLUIDA", headers=c.h["aluno"]).json()["total"] == 1
    assert c.client.get("/tarefas/minhas", headers=c.h["prof"]).status_code == 403
    todas = c.client.get(f"/trabalhos/{c.trab_id}/tarefas", headers=c.h["colega"]).json()
    assert {t["titulo"] for t in todas} == {"Minha", "Do colega"}
    det = c.client.get(f"/trabalhos/{c.trab_id}", headers=c.h["lider"]).json()
    assert det["progresso"] == 50 and det["contagem"]["CONCLUIDA"] == 1


def test_editar_e_excluir_tarefa(c):
    dados = {"titulo": "Reatribuída", "responsavel_id": c.colega.id, "prazo": amanha(6)}
    assert c.client.put(f"/tarefas/{c.tarefa_id}", headers=c.h["aluno"], json=dados).status_code == 403
    r = c.client.put(f"/tarefas/{c.tarefa_id}", headers=c.h["lider"], json=dados)
    assert r.status_code == 200 and r.json()["responsavel"]["id"] == c.colega.id
    assert c.client.delete(f"/tarefas/{c.tarefa_id}", headers=c.h["lider"]).status_code == 204
    assert c.client.get(f"/tarefas/{c.tarefa_id}", headers=c.h["lider"]).status_code == 404


# --- Comentários ------------------------------------------------------------------
def test_regras_de_comentario(c):
    url = f"/trabalhos/{c.trab_id}/comentarios"
    for quem in ("prof", "lider"):
        assert c.client.post(url, headers=c.h[quem], json={"texto": "geral"}).status_code == 201
        assert c.client.post(url, headers=c.h[quem], json={"texto": "t", "tarefa_id": c.tarefa_colega_id}).status_code == 201
    assert c.client.post(url, headers=c.h["aluno"], json={"texto": "minha", "tarefa_id": c.tarefa_id}).status_code == 201
    assert c.client.post(url, headers=c.h["aluno"], json={"texto": "x", "tarefa_id": c.tarefa_colega_id}).status_code == 403
    assert c.client.post(url, headers=c.h["aluno"], json={"texto": "geral"}).status_code == 403
    assert c.client.post(url, headers=c.h["outro_prof"], json={"texto": "x"}).status_code == 403
    assert c.client.post(url, headers=c.h["lider"], json={"texto": "   "}).status_code == 422
    assert len(c.client.get(url, headers=c.h["aluno"]).json()) == 2
    assert len(c.client.get(f"{url}?tarefa_id={c.tarefa_id}", headers=c.h["aluno"]).json()) == 1


# --- Arquivos ------------------------------------------------------------------------
def _enviar(c, quem, nome, conteudo, tarefa_id=None):
    dados = {"tarefa_id": str(tarefa_id)} if tarefa_id else {}
    return c.client.post(f"/trabalhos/{c.trab_id}/arquivos", headers=c.h[quem],
                         files={"arquivo": (nome, conteudo)}, data=dados)


def test_upload_download_e_permissoes(c):
    r = _enviar(c, "aluno", "relatorio.pdf", PDF)
    assert r.status_code == 201
    aid = r.json()["id"]
    d = c.client.get(f"/arquivos/{aid}", headers=c.h["prof"])
    assert d.status_code == 200 and d.content == PDF
    assert c.client.get(f"/arquivos/{aid}", headers=c.h["estranho"]).status_code == 403
    assert c.client.get(f"/arquivos/{aid}").status_code == 401
    assert c.client.delete(f"/arquivos/{aid}", headers=c.h["colega"]).status_code == 403
    assert c.client.delete(f"/arquivos/{aid}", headers=c.h["lider"]).status_code == 204


def test_upload_rejeita_formato_conteudo_e_tamanho(c, monkeypatch):
    assert _enviar(c, "aluno", "virus.exe", b"MZ").status_code == 400
    assert _enviar(c, "aluno", "falso.pdf", b"nao sou pdf").status_code == 400
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "limite_arquivo_mb", 1)
    assert _enviar(c, "aluno", "grande.pdf", PDF + b"0" * (1024 * 1024)).status_code == 413
    assert _enviar(c, "aluno", "a.pdf", PDF, tarefa_id=c.tarefa_colega_id).status_code == 403
    assert _enviar(c, "prof", "a.pdf", PDF).status_code == 403


def test_cors_somente_para_o_front(client):
    ok = client.options("/trabalhos", headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "GET"})
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:5173"
    ruim = client.options("/trabalhos", headers={"Origin": "http://malicioso.com", "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in ruim.headers


def test_swagger_disponivel(client):
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    exemplo = spec["components"]["schemas"]["LoginIn"]["example"]
    assert exemplo["email"]
