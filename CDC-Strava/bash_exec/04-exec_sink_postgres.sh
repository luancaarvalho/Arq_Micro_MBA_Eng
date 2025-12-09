#!/usr/bin/env bash
set -euo pipefail

echo "===================================================="
echo " 💾 Aplicando configuração do connector JDBC Sink -> Postgres destino"
echo "===================================================="

# Cria o conector (se já existir, o erro 409 é ignorado)
curl -s -X POST http://localhost:8083/connectors \
    -H "Content-Type: application/json" \
    -d @connectors/sink-postgres-strava.json || true

echo
echo "🔎 Status atual do conector:"
curl -s http://localhost:8083/connectors/sink-postgres-strava/status
echo
echo "===================================================="
