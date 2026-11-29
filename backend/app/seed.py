"""Carga inicial (seed): `python -m app.seed`

Cria 1 administrador, 2 professores, 8 alunos, 4 disciplinas, 16 trabalhos e
suas tarefas, convites e comentários. As senhas vêm de variáveis de ambiente
(ADMIN_SENHA e SEED_SENHA), nunca do código.

É idempotente: se o administrador já existir, não faz nada.
"""
import os
import sys
from datetime import timedelta

from sqlalchemy import select

from .core.security import gerar_hash
from .database import SessionLocal
from .models import (
    Comentario,
    Convite,
    Disciplina,
    Papel,
    PapelGrupo,
    Participacao,
    StatusConvite,
    StatusTarefa,
    Tarefa,
    Trabalho,
    Usuario,
)
from .services.util import hoje

DOMINIO = "exemplo.edu.br"

DISCIPLINAS = [
    ("ES2026", "Engenharia de Software"),
    ("BD2026", "Banco de Dados"),
    ("WEB2026", "Desenvolvimento de Aplicações Web"),
    ("IHC2026", "Interação Humano-Computador"),
]

ALUNOS = ["Ana Souza", "Bruno Lima", "Carla Dias", "Diego Rocha", "Elisa Prado", "Felipe Moura",
          "Gabriela Nunes", "Heitor Campos"]

# (nome, disciplina, líder, outros integrantes, dias até a entrega, max_integrantes, descrição)
TRABALHOS = [
    ("Sistema de Biblioteca", "ES2026", 0, [1, 2], 30, 5, "Requisitos, UML e protótipo do sistema de empréstimos."),
    ("Modelagem do banco da clínica", "BD2026", 3, [4], 45, 4, "Modelo conceitual, lógico e scripts SQL."),
    ("Loja de cafés especiais", "WEB2026", 0, [3, 5], 40, 5, "Aplicação full-stack com catálogo e pedidos."),
    ("Avaliação heurística do portal", "IHC2026", 1, [0, 6], 20, 4, "Aplicar as 10 heurísticas de Nielsen."),
    ("Plano de testes do app de caronas", "ES2026", 2, [0], 25, 3, "Casos de teste e matriz de rastreabilidade."),
    ("Normalização do sistema acadêmico", "BD2026", 0, [7], 35, 4, "Levar o esquema até a 3FN e justificar."),
    ("API de agendamento da barbearia", "WEB2026", 4, [0, 1], 50, 5, "API REST com autenticação JWT."),
    ("Protótipo de alta fidelidade", "IHC2026", 5, [0, 2], 28, 4, "Protótipo navegável e teste com usuários."),
    ("Diagramas de sequência do e-commerce", "ES2026", 0, [4, 6], 18, 4, "Fluxos de compra e pagamento simulado."),
    ("Consultas SQL avançadas", "BD2026", 6, [0], 22, 3, "Junções, subconsultas e funções de janela."),
    ("Acessibilidade do site da prefeitura", "IHC2026", 0, [1, 7], 33, 4, "Auditoria WCAG e plano de correções."),
    ("Front-end em React do restaurante", "WEB2026", 7, [0, 5], 38, 5, "Componentes, rotas e consumo de API."),
    ("Estimativas por pontos de função", "ES2026", 1, [2, 3], 27, 4, "Contagem e estimativa de esforço."),
    ("Índices e plano de execução", "BD2026", 2, [5], 31, 3, "Comparar consultas com e sem índices."),
    ("Grupo completo de Web", "WEB2026", 1, [2], 26, 3, "Exemplo de grupo sem vagas para demonstrar o 409."),
    ("Pesquisa com usuários do RU", "IHC2026", 6, [0, 4], 15, 4, "Entrevistas e mapa de empatia."),
]

TAREFAS_PADRAO = [
    ("Levantar requisitos", StatusTarefa.CONCLUIDA),
    ("Modelar diagramas", StatusTarefa.EM_ANDAMENTO),
    ("Revisar com o grupo", StatusTarefa.PENDENTE),
    ("Preparar apresentação", StatusTarefa.PENDENTE),
]


def _senha(var: str) -> str:
    valor = os.environ.get(var)
    if not valor:
        sys.exit(f"Defina a variável de ambiente {var} antes de rodar o seed.")
    return valor


def main() -> None:
    db = SessionLocal()
    admin_email = os.environ.get("ADMIN_EMAIL", f"admin@{DOMINIO}").lower()
    if db.scalar(select(Usuario).where(Usuario.email == admin_email)):
        print("Seed já aplicado; nada a fazer.")
        return

    hash_admin = gerar_hash(_senha("ADMIN_SENHA"))
    hash_demo = gerar_hash(_senha("SEED_SENHA"))
    d0 = hoje()

    admin = Usuario(nome="Administrador", email=admin_email, senha_hash=hash_admin, papel=Papel.ADMIN, ativo=True)
    prof_helena = Usuario(nome="Profa. Helena Martins", email=f"professor@{DOMINIO}", senha_hash=hash_demo,
                          papel=Papel.PROFESSOR, ativo=True)
    prof_rui = Usuario(nome="Prof. Rui Alves", email=f"rui@{DOMINIO}", senha_hash=hash_demo,
                       papel=Papel.PROFESSOR, ativo=True)
    alunos = [
        Usuario(nome=n, email=f"{n.split()[0].lower()}@{DOMINIO}", senha_hash=hash_demo, papel=Papel.ALUNO, ativo=True)
        for n in ALUNOS
    ]
    db.add_all([admin, prof_helena, prof_rui, *alunos])

    disciplinas = {c: Disciplina(codigo=c, nome=n, ativo=True) for c, n in DISCIPLINAS}
    disciplinas["ES2026"].professores = [prof_helena]
    disciplinas["BD2026"].professores = [prof_helena]
    disciplinas["WEB2026"].professores = [prof_rui]
    disciplinas["IHC2026"].professores = [prof_rui, prof_helena]
    db.add_all(disciplinas.values())
    db.flush()

    for i, (nome, cod, lider_i, outros, dias, maximo, descricao) in enumerate(TRABALHOS):
        lider = alunos[lider_i]
        t = Trabalho(nome=nome, descricao=descricao, prazo_entrega=d0 + timedelta(days=dias),
                     max_integrantes=maximo, ativo=True, disciplina_id=disciplinas[cod].id, lider_id=lider.id)
        db.add(t)
        db.flush()
        membros = [lider] + [alunos[j] for j in outros]
        db.add(Participacao(trabalho_id=t.id, aluno_id=lider.id, papel=PapelGrupo.LIDER))
        for m in membros[1:]:
            db.add(Participacao(trabalho_id=t.id, aluno_id=m.id, papel=PapelGrupo.INTEGRANTE))

        # Tarefas: varia a quantidade e o andamento entre os trabalhos
        for k, (titulo, status) in enumerate(TAREFAS_PADRAO[: 2 + i % 3]):
            if i % 4 == 3 and status != StatusTarefa.PENDENTE:
                status = StatusTarefa.CONCLUIDA
            db.add(Tarefa(
                trabalho_id=t.id, titulo=titulo, detalhes="", status=status,
                responsavel_id=membros[k % len(membros)].id, criada_por_id=lider.id,
                prazo=min(t.prazo_entrega, d0 + timedelta(days=5 + 4 * k)),
            ))
        if i == 0:
            db.flush()
            primeira = db.scalar(select(Tarefa).where(Tarefa.trabalho_id == t.id, Tarefa.status == StatusTarefa.EM_ANDAMENTO))
            db.add(Comentario(trabalho_id=t.id, tarefa_id=primeira.id, autor_id=prof_helena.id,
                              texto="Lembrem de incluir o ator Bibliotecário no diagrama."))
            db.add(Comentario(trabalho_id=t.id, autor_id=lider.id,
                              texto="Pessoal, reunião rápida na quinta após a aula."))
            # Diego tem um convite pendente para este trabalho
            db.add(Convite(trabalho_id=t.id, convidado_id=alunos[3].id, convidado_por_id=lider.id,
                           status=StatusConvite.PENDENTE))
        if nome == "Grupo completo de Web":
            # Convite antigo para um grupo que já lotou: aceitar devolve 409
            db.add(Participacao(trabalho_id=t.id, aluno_id=alunos[6].id, papel=PapelGrupo.INTEGRANTE))
            db.add(Convite(trabalho_id=t.id, convidado_id=alunos[3].id, convidado_por_id=lider.id,
                           status=StatusConvite.PENDENTE))

    db.commit()
    print(f"Seed aplicado: 1 admin, 2 professores, {len(alunos)} alunos, "
          f"{len(DISCIPLINAS)} disciplinas, {len(TRABALHOS)} trabalhos.")


if __name__ == "__main__":
    main()
