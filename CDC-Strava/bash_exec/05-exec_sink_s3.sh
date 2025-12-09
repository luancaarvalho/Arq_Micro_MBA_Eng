#!/usr/bin/env bash
set -euo pipefail

echo "===================================================="
echo " 🌩 Aplicando configuração do conector S3 Sink → MinIO"
echo "===================================================="

curl -s -X POST http://localhost:8083/connectors \
    -H "Content-Type: application/json" \
    -d @connectors/sink-s3-strava.json || true

echo
echo "🔎 Status do conector:"
curl -s http://localhost:8083/connectors/sink-s3-strava/status
echo
echo "===================================================="
