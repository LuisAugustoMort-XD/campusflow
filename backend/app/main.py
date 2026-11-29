from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .core.errors import registrar_handlers
from .routers import auth, disciplinas, trabalhos, usuarios
from .routers.outros import arquivos_router, convites_router, tarefas_router

DESCRICAO = """
API do **CampusFlow**: organização de trabalhos acadêmicos em grupo.

**Como testar aqui no Swagger**
1. `POST /auth/login` com um usuário do seed (ex.: `ana@exemplo.edu.br`).
2. Copie o `access_token`, clique em **Authorize** e cole o token.

**Perfis**: aluno (líder ou integrante, por trabalho), professor e administrador.

Todos os erros seguem o formato `{"erro": {"codigo", "mensagem", "campos"}}`.
"""

app = FastAPI(
    title="CampusFlow API",
    version="2.0.0",
    description=DESCRICAO,
    openapi_tags=[
        {"name": "Autenticação", "description": "Cadastro, login (JWT) e perfil"},
        {"name": "Trabalhos", "description": "CRUD de trabalhos com busca, filtro e paginação"},
        {"name": "Grupo", "description": "Integrantes e convites (inclui a transação de aceite)"},
        {"name": "Tarefas", "description": "Tarefas, responsáveis, prazos e status"},
        {"name": "Comentários"},
        {"name": "Arquivos"},
        {"name": "Disciplinas", "description": "CRUD de disciplinas (escrita: administrador)"},
        {"name": "Usuários (admin)"},
    ],
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().origens_cors,  # somente a origem do front-end
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

registrar_handlers(app)

for r in (
    auth.router, trabalhos.router, convites_router, tarefas_router, arquivos_router,
    disciplinas.router, usuarios.router,
):
    app.include_router(r)


@app.get("/saude", tags=["Infra"], summary="Verificação de saúde")
def saude():
    return {"status": "ok"}
