"""CRUD de trabalhos, listagem com busca/filtro/paginação e isolamento dos dados."""
from .conftest import amanha


def test_criador_vira_lider(c):
    r = c.client.get(f"/trabalhos/{c.trab_id}", headers=c.h["lider"])
    corpo = r.json()
    assert corpo["meu_papel"] == "LIDER" and corpo["permissoes"]["gerenciar"] is True
    assert corpo["n_integrantes"] == 3


def test_validacoes_de_criacao(c):
    base = {"nome": "Novo", "disciplina_id": c.disc_id, "descricao": "x", "prazo_entrega": amanha(10)}
    r = c.client.post("/trabalhos", headers=c.h["aluno"], json={**base, "prazo_entrega": amanha(-1)})
    assert r.status_code == 422 and r.json()["erro"]["campos"][0]["campo"] == "prazo_entrega"
    assert c.client.post("/trabalhos", headers=c.h["aluno"], json={**base, "disciplina_id": 999}).status_code == 422
    assert c.client.post("/trabalhos", headers=c.h["aluno"], json={**base, "max_integrantes": 1}).status_code == 422
    assert c.client.post("/trabalhos", headers=c.h["aluno"], json={"nome": ""}).status_code == 422
    assert c.client.post("/trabalhos", headers=c.h["prof"], json=base).status_code == 403


def test_busca_filtro_e_paginacao(c):
    for i in range(11):
        r = c.client.post("/trabalhos", headers=c.h["aluno"], json={
            "nome": f"Projeto {i:02d}", "disciplina_id": c.disc_id, "descricao": "x", "prazo_entrega": amanha(10 + i)})
        assert r.status_code == 201
    h = c.h["aluno"]
    r = c.client.get("/trabalhos?tamanho=5&pagina=3", headers=h).json()
    assert r["total"] == 12 and r["total_paginas"] == 3 and len(r["itens"]) == 2
    r = c.client.get("/trabalhos?busca=projeto 0", headers=h).json()
    assert r["total"] == 10
    r = c.client.get(f"/trabalhos?disciplina_id={c.disc_id + 99}", headers=h).json()
    assert r["total"] == 0 and r["itens"] == []
    assert c.client.get("/trabalhos?pagina=0", headers=h).status_code == 422


def test_aluno_so_ve_os_proprios_trabalhos(c):
    assert c.client.get("/trabalhos", headers=c.h["estranho"]).json()["total"] == 0
    assert c.client.get(f"/trabalhos/{c.trab_id}", headers=c.h["estranho"]).status_code == 403
    assert c.client.get(f"/tarefas/{c.tarefa_id}", headers=c.h["estranho"]).status_code == 403
    assert c.client.get(f"/trabalhos/{c.trab_id}/comentarios", headers=c.h["estranho"]).status_code == 403
    assert c.client.get("/trabalhos/999", headers=c.h["aluno"]).status_code == 404


def test_professor_ve_apenas_trabalhos_das_suas_disciplinas(c):
    assert c.client.get("/trabalhos", headers=c.h["prof"]).json()["total"] == 1
    r = c.client.get(f"/trabalhos/{c.trab_id}", headers=c.h["prof"])
    assert r.status_code == 200 and r.json()["meu_papel"] is None
    assert c.client.get("/trabalhos", headers=c.h["outro_prof"]).json()["total"] == 0
    assert c.client.get(f"/trabalhos/{c.trab_id}", headers=c.h["outro_prof"]).status_code == 403


def test_somente_lider_edita(c):
    dados = {"nome": "Trabalho editado", "disciplina_id": c.disc_id, "descricao": "d", "prazo_entrega": amanha(30),
             "max_integrantes": 4}
    assert c.client.put(f"/trabalhos/{c.trab_id}", headers=c.h["aluno"], json=dados).status_code == 403
    r = c.client.put(f"/trabalhos/{c.trab_id}", headers=c.h["lider"], json=dados)
    assert r.status_code == 200 and r.json()["nome"] == "Trabalho editado"
    r = c.client.put(f"/trabalhos/{c.trab_id}", headers=c.h["lider"], json={**dados, "max_integrantes": 2})
    assert r.status_code == 422  # já tem 3 integrantes
    r = c.client.put(f"/trabalhos/{c.trab_id}", headers=c.h["lider"], json={**dados, "prazo_entrega": amanha(2)})
    assert r.status_code == 422  # há tarefas com prazo depois disso


def test_arquivar_e_reativar(c):
    assert c.client.delete(f"/trabalhos/{c.trab_id}", headers=c.h["aluno"]).status_code == 403
    assert c.client.delete(f"/trabalhos/{c.trab_id}", headers=c.h["lider"]).status_code == 204
    assert c.client.get("/trabalhos", headers=c.h["lider"]).json()["total"] == 0
    assert c.client.get("/trabalhos?situacao=arquivados", headers=c.h["lider"]).json()["total"] == 1
    r = c.client.post(f"/trabalhos/{c.trab_id}/tarefas", headers=c.h["lider"], json={
        "titulo": "Nova", "responsavel_id": c.aluno.id, "prazo": amanha(3)})
    assert r.status_code == 409  # somente leitura
    assert c.client.patch(f"/tarefas/{c.tarefa_id}/status", headers=c.h["aluno"],
                          json={"status": "CONCLUIDA"}).status_code == 409
    assert c.client.post(f"/trabalhos/{c.trab_id}/reativar", headers=c.h["lider"]).status_code == 200
    assert c.client.get("/trabalhos", headers=c.h["lider"]).json()["total"] == 1


def test_remover_integrante(c):
    url = f"/trabalhos/{c.trab_id}/integrantes"
    assert c.client.delete(f"{url}/{c.lider.id}", headers=c.h["lider"]).status_code == 409
    assert c.client.delete(f"{url}/{c.aluno.id}", headers=c.h["lider"]).status_code == 409  # tem tarefa
    c.client.delete(f"/tarefas/{c.tarefa_id}", headers=c.h["lider"])
    assert c.client.delete(f"{url}/{c.aluno.id}", headers=c.h["colega"]).status_code == 403
    assert c.client.delete(f"{url}/{c.aluno.id}", headers=c.h["lider"]).status_code == 204
    assert c.client.get(f"/trabalhos/{c.trab_id}", headers=c.h["aluno"]).status_code == 403
