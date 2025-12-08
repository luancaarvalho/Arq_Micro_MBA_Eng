# Script PowerShell para configurar conectores no Windows

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Configurando Conectores Debezium" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# Aguardar o Kafka Connect estar pronto
Write-Host "Aguardando Kafka Connect estar pronto..." -ForegroundColor Yellow
$ready = $false
while (-not $ready) {
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8083/connectors" -UseBasicParsing -ErrorAction SilentlyContinue
        if ($response.StatusCode -eq 200) {
            $ready = $true
        }
    } catch {
        Write-Host "Kafka Connect ainda nao esta pronto. Aguardando..." -ForegroundColor Yellow
        Start-Sleep -Seconds 5
    }
}

Write-Host "Kafka Connect esta pronto!" -ForegroundColor Green
Write-Host ""

# Criar o conector source (Debezium)
Write-Host "Criando conector SOURCE (Debezium PostgreSQL)..." -ForegroundColor Yellow
$sourceConnector = Get-Content -Path "../connectors/debezium-source-connector.json" -Raw
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8083/connectors" `
        -Method Post `
        -ContentType "application/json" `
        -Body $sourceConnector
    Write-Host "Conector SOURCE criado com sucesso!" -ForegroundColor Green
} catch {
    Write-Host "Erro ao criar conector SOURCE: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "Aguardando snapshot inicial (10 segundos)..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

# Criar o conector sink (Postgres Destination)
Write-Host "Criando conector SINK (PostgreSQL Destino)..." -ForegroundColor Yellow
$sinkConnector = Get-Content -Path "../connectors/postgres-sink-connector.json" -Raw
try {
    $response = Invoke-RestMethod -Uri "http://localhost:8083/connectors" `
        -Method Post `
        -ContentType "application/json" `
        -Body $sinkConnector
    Write-Host "Conector SINK criado com sucesso!" -ForegroundColor Green
} catch {
    Write-Host "Erro ao criar conector SINK: $_" -ForegroundColor Red
}

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Conectores criados:" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

$connectors = Invoke-RestMethod -Uri "http://localhost:8083/connectors"
$connectors | ForEach-Object { Write-Host "- $_" -ForegroundColor White }

Write-Host ""
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Status dos conectores:" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

foreach ($connector in $connectors) {
    Write-Host "Conector: $connector" -ForegroundColor Yellow
    $status = Invoke-RestMethod -Uri "http://localhost:8083/connectors/$connector/status"
    $status | ConvertTo-Json -Depth 5
    Write-Host ""
}

Write-Host "==========================================" -ForegroundColor Cyan
Write-Host "Configuracao concluida!" -ForegroundColor Green
Write-Host "==========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Proximos passos:" -ForegroundColor Cyan
Write-Host "  1. Acesse Kafka UI: http://localhost:8080" -ForegroundColor White
Write-Host "  2. Verifique os conectores em 'Kafka Connect'" -ForegroundColor White
Write-Host "  3. Execute mutacoes: .\scripts\executar-mutacoes.ps1" -ForegroundColor White
Write-Host "  4. Valide replicacao: .\scripts\validar-replicacao.ps1" -ForegroundColor White
