# CampusFlow

Aplicação web full-stack para organizar **trabalhos acadêmicos em grupo**: o aluno cria o trabalho e vira líder,
convida colegas, distribui tarefas com responsável e prazo, e o grupo acompanha o andamento, troca comentários e
anexa arquivos. O professor acompanha os grupos das suas disciplinas.

Proposta própria (item 2.2 do enunciado), com complexidade equivalente à loja virtual.

| Camada | Tecnologia |
|---|---|
| Banco de dados | PostgreSQL 16, migrations com **Alembic** |
| Back-end | Python 3.13 + **FastAPI**, validação com **Pydantic**, ORM **SQLAlchemy 2** |
| Autenticação | **JWT** (PyJWT) + senha com **bcrypt** |
| Front-end | **React 19 (Vite)**, React Router, Context API, `fetch` |
| Infraestrutura | **Docker Compose** (banco + API + front-end) |
| Qualidade | 32 testes **pytest** contra PostgreSQL + **GitHub Actions** |

---

## Como rodar (Docker)

```bash
cp .env.example .env          # ajuste as senhas e a JWT_SECRET
docker compose up --build
```

| Serviço | Endereço |
|---|---|
| Front-end | http://localhost:5173 |
| API | http://localhost:8000 |
| Swagger | http://localhost:8000/docs |

Ao subir, a API aplica as migrations (`alembic upgrade head`) e roda o seed automaticamente. O seed é idempotente:
nas próximas subidas ele não duplica nada. Para recomeçar do zero: `docker compose down -v`.

### Usuários do seed

Senha dos professores e alunos: valor de `SEED_SENHA` no `.env` (no exemplo, `campusflow123`).
Administrador: `ADMIN_EMAIL` / `ADMIN_SENHA`.

| E-mail | Perfil | Para demonstrar |
|---|---|---|
| `admin@exemplo.edu.br` | Administrador | CRUD de disciplinas, cadastro de professores |
| `professor@exemplo.edu.br` | Professora (ES, BD, IHC) | Acompanhamento e comentários |
| `rui@exemplo.edu.br` | Professor (WEB, IHC) | Outro professor: não vê ES nem BD |
| `ana@exemplo.edu.br` | Aluna, líder de vários trabalhos | Paginação (12 trabalhos), gestão de tarefas |
| `diego@exemplo.edu.br` | Aluno com 2 convites | **Aceitar “Grupo completo de Web” → 409** |
| `bruno@`, `carla@`, `elisa@`, `felipe@`, `gabriela@`, `heitor@` | Alunos | Integrantes |

O seed cria 1 administrador, 2 professores, 8 alunos, 4 disciplinas, 16 trabalhos e 47 tarefas.

## Como rodar sem Docker (desenvolvimento)

Precisa de PostgreSQL rodando localmente.

```bash
# API
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/campusflow
export JWT_SECRET=uma-chave-longa-e-aleatoria-com-32-caracteres-ou-mais
export ADMIN_SENHA=admin12345 SEED_SENHA=campusflow123 UPLOAD_DIR=./uploads
alembic upgrade head && python -m app.seed
uvicorn app.main:app --reload

# Front-end (outro terminal)
cd frontend
npm install
npm run dev            # http://localhost:5173
```

No Windows (PowerShell), troque `export X=...` por `$env:X="..."`.

### Testes

```bash
cd backend
export TEST_DATABASE_URL=postgresql+psycopg://usuario:senha@localhost:5432/campusflow_teste
pytest -q
```

Os testes recriam o banco de teste com as migrations do Alembic a cada execução. No GitHub, o workflow
`.github/workflows/ci.yml` roda os testes com um PostgreSQL de serviço e faz o build do front-end a cada push.

---

## Perfis e permissões

A regra fica na API (`backend/app/services/permissoes.py`); o front-end só esconde o que o usuário não pode usar.

| Ação | Integrante | Líder | Professor da disciplina | Admin |
|---|---|---|---|---|
| Criar trabalho (vira líder) | ✔ | ✔ | — | — |
| Editar, arquivar e reativar o trabalho, convidar, remover integrante | — | ✔ | — | — |
| Criar, editar e excluir tarefas | — | ✔ | — | — |
| Ver tarefas, integrantes e arquivos | ✔ | ✔ | ✔ | — |
| Alterar status da tarefa | só a própria | só a própria | — | — |
| Comentar | só nas próprias tarefas | em tudo | em tudo | — |
| Anexar arquivo | no trabalho e nas próprias tarefas | em tudo | — | — |
| CRUD de disciplinas, cadastro de professores | — | — | — | ✔ |

Sem token, as rotas protegidas devolvem **401**. Com token de um perfil sem permissão, devolvem **403**.

## Requisitos mínimos da proposta própria → onde estão

| Requisito (2.2) | Como foi atendido |
|---|---|
| JWT e 2 ou mais perfis com permissões distintas | 3 perfis (aluno, professor, admin), mais o papel de líder em cada trabalho. Login devolve JWT; bcrypt; e-mail único |
| 5 ou mais entidades com 1:N e uma N:N ou mestre-detalhe | 9 tabelas. N:N `disciplina_professor` e `participacao`; mestre-detalhe trabalho → tarefas (ver `docs/modelagem.md`) |
| CRUD completo de 2 ou mais entidades | **Disciplinas** (admin: criar, listar, editar, desativar) e **Trabalhos** (líder: criar, listar, editar, arquivar). Tarefas também têm CRUD |
| Listagem com busca, filtro e paginação | `GET /trabalhos?busca=&disciplina_id=&situacao=&pagina=&tamanho=` e a tela **Trabalhos** (filtros na URL) |
| Operação transacional em várias tabelas com regra de consistência | **Aceitar convite**: trava o trabalho, confere as vagas e grava convite e participação juntos; grupo cheio → **409** e rollback |
| Usuário comum acessa apenas os próprios dados | Aluno só vê os trabalhos de que participa; professor só os das suas disciplinas; outros recebem 403 |

## Requisitos não funcionais

| Requisito | Onde |
|---|---|
| Execução reprodutível (`docker compose up` + seed) | `docker-compose.yml`, `backend/entrypoint.sh`, `backend/app/seed.py` |
| Nenhuma senha ou chave no código; `.env.example` | `app/config.py` exige `DATABASE_URL` e `JWT_SECRET`; o seed lê `ADMIN_SENHA`/`SEED_SENHA` |
| Consultas parametrizadas | Todas via SQLAlchemy (`app/repositories/`) |
| Responsivo (360 px e desktop) | Menu recolhível; tabelas viram cartões no celular; sem rolagem horizontal em 360 px |
| Acessibilidade básica | HTML semântico, `label` em todos os campos, erros ligados por `aria-describedby`, link “pular para o conteúdo”, foco visível, `aria-live` nos avisos |
| Carregando, erro e lista vazia | Componentes `Carregando`, `MensagemErro` e `EstadoVazio` em todas as telas que usam a API |
| Swagger com exemplos | http://localhost:8000/docs (exemplos nos schemas e códigos de erro documentados) |
| REST e códigos de status | 200, 201, 204, 400, 401, 403, 404, 409, 413, 422 |
| Camadas | `routers/` → `schemas/` → `services/` (regras) → `repositories/` e `models.py` |
| Erros centralizados em JSON | `app/core/errors.py`: `{"erro": {"codigo", "mensagem", "campos"}}` |
| CORS só para o front-end | `FRONTEND_ORIGIN` no `.env` |

## Rotas principais da API

| Método e rota | Acesso | Finalidade |
|---|---|---|
| `POST /auth/registro` | Público | Criar conta de aluno |
| `POST /auth/login` | Público | Autenticar e devolver o JWT |
| `GET/PUT /auth/me` | Logado | Ver e editar o próprio perfil |
| `GET /disciplinas` | Logado | Listar disciplinas ativas (busca e paginação) |
| `POST/PUT/DELETE /disciplinas` | Admin | Gerenciar disciplinas (DELETE = desativar) |
| `PUT /disciplinas/{id}/professores` | Admin | Vincular professores (N:N) |
| `GET/POST/PATCH /usuarios` | Admin | Listar, cadastrar e ativar/desativar usuários |
| `GET /trabalhos?busca=&disciplina_id=&situacao=&pagina=` | Aluno/Professor | Listagem paginada com busca e filtro |
| `POST /trabalhos` | Aluno | Criar trabalho (o criador vira líder) |
| `GET/PUT/DELETE /trabalhos/{id}` | Membro/Professor · Líder | Detalhe, editar, arquivar |
| `POST /trabalhos/{id}/convites` | Líder | Convidar aluno pelo e-mail |
| `POST /convites/{id}/aceitar` | Aluno convidado | **Transação** com controle de vagas (409 se cheio) |
| `GET/POST /trabalhos/{id}/tarefas` | Membro · Líder | Listar e criar tarefas |
| `PATCH /tarefas/{id}/status` | Responsável | Alterar o status |
| `GET /tarefas/minhas` | Aluno | Tarefas do aluno logado (paginada) |
| `GET/POST /trabalhos/{id}/comentarios` | Conforme a regra | Comentários |
| `GET/POST /trabalhos/{id}/arquivos`, `GET /arquivos/{id}` | Conforme a regra | Upload e download protegido |

## Estrutura

```
backend/
  alembic/versions/0001_inicial.py   esquema do banco (única forma de criá-lo)
  app/
    main.py                          app, CORS, handlers de erro, rotas
    config.py                        configuração via variáveis de ambiente
    models.py                        modelos SQLAlchemy
    core/                            segurança (JWT, bcrypt), dependências, erros
    schemas/                         entrada/saída Pydantic (com exemplos do Swagger)
    services/                        regras de negócio e permissões
    repositories/                    consultas
    routers/                         rotas REST
    seed.py                          carga inicial
  tests/                             pytest (32 testes)
frontend/
  src/
    api/client.js                    fetch + JWT + erros padronizados
    context/                         AuthContext e ConvitesContext
    components/                      CardTrabalho, Paginacao, Campo, FormTrabalho, FormTarefa, ...
    pages/                           telas (inclui pages/admin)
docs/
  modelagem.md, der.png              DER, modelo lógico e decisões
```
