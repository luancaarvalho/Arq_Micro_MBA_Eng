#!/usr/bin/env bash
set -e

# Inicia o Kafka Connect em background
/etc/confluent/docker/run &

echo "⏳ Aguardando Kafka Connect ficar pronto..."
until curl -sf http://localhost:8083/connectors >/dev/null 2>&1; do
    sleep 3
done
echo "✅ Kafka Connect pronto!"

echo "📌 Registrando Debezium..."
curl -s -X POST -H "Content-Type: application/json" \
  --data @/app/connectors/pg-source.json \
  http://localhost:8083/connectors || true

echo "📌 Registrando JDBC Sink..."
curl -s -X POST -H "Content-Type: application/json" \
  --data @/app/connectors/pg-target-sink.json \
  http://localhost:8083/connectors || true

echo "📌 Registrando S3 Sink..."
curl -s -X POST -H "Content-Type: application/json" \
  --data @/app/connectors/s3-sink.json \
  http://localhost:8083/connectors || true

echo "🔥 Bootstrap concluído!"

wait -n
