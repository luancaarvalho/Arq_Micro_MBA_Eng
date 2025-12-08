#!/usr/bin/env bash
set -e

echo "========================================"
echo "🚀 Executando loader (API → Postgres Source)"
echo "========================================"

# 1) Executa o bootstrap do pipeline (registrar conectores + tópico)
echo "▶️ Rodando bootstrap do Pipeline CDC..."
/app/bootstrap.sh
echo "✔ Bootstrap concluído!"

# 2) Agora executa o loader de dados
echo "▶️ Rodando loader.py..."
uv run python /app/producer/loader.py

echo "🎉 Loader executado com sucesso!"
echo "========================================"
