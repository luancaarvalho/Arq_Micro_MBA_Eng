# Script para executar mutacoes (INSERT/UPDATE/DELETE) no banco fonte

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "EXECUTANDO MUTACOES CDC" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[*] Executando mutacoes no banco fonte..." -ForegroundColor Yellow
Write-Host ""

# Executar arquivo SQL de mutacoes
Get-Content "$PSScriptRoot\mutacoes.sql" | docker exec -i postgres-source psql -U sourceuser -d sourcedb

Write-Host ""
Write-Host "==========================================" -ForegroundColor Green
Write-Host "MUTACOES CONCLUIDAS!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Green
Write-Host ""
Write-Host "Aguarde 5 segundos para a replicacao acontecer..." -ForegroundColor Yellow
Start-Sleep -Seconds 5
Write-Host ""
Write-Host "[OK] Pronto! Verifique os dados nos destinos:" -ForegroundColor Green
Write-Host "  1. PostgreSQL Destino" -ForegroundColor White
Write-Host "  2. MinIO Console (http://localhost:9001)" -ForegroundColor White
Write-Host ""
