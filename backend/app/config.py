"""Configuração lida de variáveis de ambiente (nunca de valores fixos no código).

Ver `.env.example` na raiz do repositório.
"""
from functools import lru_cache
from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Obrigatórias: sem valor padrão, a API não sobe se faltarem.
    database_url: str
    jwt_secret: str

    jwt_algoritmo: str = "HS256"
    jwt_expira_minutos: int = 120

    # Origem do front-end liberada no CORS (lista separada por vírgula).
    frontend_origin: str = "http://localhost:5173"

    upload_dir: str = "/data/uploads"
    limite_arquivo_mb: int = 10
    extensoes_permitidas: str = "pdf,png,jpg,jpeg,gif,webp,docx,odt,txt"

    # Ex.: "universidade.edu.br". Vazio = aceita qualquer domínio no cadastro.
    dominio_institucional: str = ""
    fuso_horario: str = "America/Sao_Paulo"

    @property
    def origens_cors(self) -> list[str]:
        return [o.strip() for o in self.frontend_origin.split(",") if o.strip()]

    @property
    def extensoes(self) -> set[str]:
        return {e.strip().lower() for e in self.extensoes_permitidas.split(",") if e.strip()}

    @property
    def tz(self) -> ZoneInfo:
        return ZoneInfo(self.fuso_horario)


@lru_cache
def get_settings() -> Settings:
    return Settings()
