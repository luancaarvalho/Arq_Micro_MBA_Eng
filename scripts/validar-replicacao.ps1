# Script para validar replicacao nos 2 destinos

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "VALIDANDO REPLICACAO CDC" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

# PostgreSQL Fonte
Write-Host "[1] POSTGRESQL FONTE" -ForegroundColor Yellow
Write-Host "----------------------------" -ForegroundColor Gray
docker exec postgres-source psql -U sourceuser -d sourcedb -c "SELECT COUNT(*) as total FROM clientes;"
docker exec postgres-source psql -U sourceuser -d sourcedb -c "SELECT id, nome, email, cidade FROM clientes ORDER BY id;"

Write-Host ""

# PostgreSQL Destino
Write-Host "[2] POSTGRESQL DESTINO" -ForegroundColor Yellow
Write-Host "----------------------------" -ForegroundColor Gray
docker exec postgres-destination psql -U destuser -d destdb -c "SELECT COUNT(*) as total FROM clientes;"
docker exec postgres-destination psql -U destuser -d destdb -c "SELECT id, nome, email, cidade FROM clientes ORDER BY id;"

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "[OK] VALIDACAO CONCLUIDA" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "[3] MINIO (S3)" -ForegroundColor Yellow
Write-Host "----------------------------" -ForegroundColor Gray
Write-Host "Acesse: http://localhost:9001" -ForegroundColor White
Write-Host "Login: minioadmin / minioadmin" -ForegroundColor White
Write-Host "Navegue: bucket 'cdc-data' > pasta 'clientes/'" -ForegroundColor White
Write-Host ""
