#!/usr/bin/env bash
set -e

echo "========================================"
echo "🔥  Bootstrap do Pipeline CDC começou..."
echo "========================================"

# Aguardar Kafka Connect
echo "⏳ Aguardando Kafka Connect responder..."
until curl -sf http://kafka-connect:8083/connectors >/dev/null 2>&1; do
    echo "   Ainda não disponível... tentando novamente..."
    sleep 3
done
echo "✅ Kafka Connect disponível!"

echo "🔌 Registrando Debezium Source..."
curl -s -X POST -H "Content-Type: application/json" \
    --data @/app/connectors/pg-source.json \
    http://kafka-connect:8083/connectors || true

echo "========================================"
echo "🔥 Bootstrap concluído!"
echo "========================================"
