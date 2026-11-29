#!/bin/sh
# Sobe a API do zero: aplica as migrations, roda o seed (idempotente) e inicia o servidor.
set -e
echo "Aplicando migrations..."
alembic upgrade head
echo "Carga inicial..."
python -m app.seed
exec uvicorn app.main:app --host 0.0.0.0 --port 8000
