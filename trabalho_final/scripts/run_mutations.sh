#!/usr/bin/env bash
set -e

echo "======================================"
echo "  Aplicando mutations no Postgres Source"
echo "======================================"

docker exec -i postgres-source \
  psql -U cdc_user -d source_db \
  -f /docker-entrypoint-initdb.d/source_mutations.sql

echo "✅ Mutações aplicadas com sucesso!"
