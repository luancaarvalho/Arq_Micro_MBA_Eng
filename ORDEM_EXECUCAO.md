# Ordem de Execução do Projeto CDC

## Pré-requisitos

Antes de começar, certifique-se de ter:
- Docker Desktop instalado e rodando
- Python 3.8+ instalado
- PowerShell (Windows)
- Mínimo 8GB RAM disponível

## Passo a Passo Completo

### 1. Clonar o Repositório

```bash
git clone <url-do-repositorio>
cd CDC
```

### 2. Subir a Infraestrutura

```powershell
# Subir todos os containers
docker-compose up -d

# Aguardar todos os serviços iniciarem (1-2 minutos)
docker-compose ps
```

**Serviços que devem estar UP:**
- zookeeper
- kafka
- schema-registry
- kafka-connect
- postgres-source
- postgres-destination
- minio
- kafka-ui

### 3. Configurar Conectores CDC

```powershell
# Executar script de configuração
.\scripts\setup-connectors.ps1
```

**O que este script faz:**
- Aguarda Kafka Connect estar pronto
- Cria Debezium Source Connector (PostgreSQL → Kafka)
- Cria JDBC Sink Connector (Kafka → PostgreSQL)
- Verifica status dos conectores

**Resultado esperado:**
```
Conectores criados:
- postgres-source-connector: RUNNING
- postgres-sink-connector: RUNNING
```

### 4. Instalar Dependências Python

```powershell
# Instalar bibliotecas necessárias
pip install -r requirements.txt
```

**Bibliotecas instaladas:**
- confluent-kafka (consumer Kafka)
- minio (client S3)

### 5. Iniciar Consumer MinIO

```powershell
# Em um terminal separado
cd scripts
python kafka-to-minio.py
```

**Deixe este terminal aberto!**

**O que está rodando:**
- Consumer lendo tópico `cdc.public.clientes`
- Gravando arquivos JSON no MinIO
- Processando em tempo real

### 6. Executar Mutações (Testar CDC)

```powershell
# Em outro terminal
.\scripts\executar-mutacoes.ps1
```

**O que este script faz:**
- 3 INSERTs (novos clientes)
- 3 UPDATEs (alterações)
- 1 DELETE (remoção)

**Aguarda 5 segundos e mostra instruções de validação**

### 7. Validar Replicação

```powershell
# Validar dados nos destinos
.\scripts\validar-replicacao.ps1
```

**O que este script mostra:**
- Total de registros no PostgreSQL Fonte
- Total de registros no PostgreSQL Destino
- Dados completos em ambos os bancos
- Instruções para acessar MinIO

### 8. Verificar Dados no MinIO

**Acesse o console web:**
- URL: http://localhost:9001
- Login: minioadmin
- Senha: minioadmin

**Navegue:**
1. Buckets → `cdc-data`
2. Pasta `clientes/`
3. Veja subpastas:
   - `c/` - CREATE (INSERTs)
   - `r/` - READ (snapshot inicial)
   - `u/` - UPDATE (alterações)
   - `d/` - DELETE (remoções)

### 9. Monitorar via Kafka UI

**Acesse:**
- URL: http://localhost:8080

**Visualize:**
- Topics → `cdc.public.clientes`
- Messages (mensagens CDC em tempo real)
- Connectors → Status dos conectores

## Comandos Úteis Durante Execução

### Verificar Status dos Containers

```powershell
docker-compose ps
```

### Ver Logs em Tempo Real

```powershell
# Logs do Kafka Connect (conectores)
docker logs kafka-connect -f

# Logs do PostgreSQL Fonte
docker logs postgres-source -f
```

### Verificar Conectores

```powershell
# Listar conectores
curl http://localhost:8083/connectors

# Status detalhado
curl http://localhost:8083/connectors/postgres-source-connector/status
curl http://localhost:8083/connectors/postgres-sink-connector/status
```

### Consultar Bancos Manualmente

```powershell
# PostgreSQL Fonte
docker exec postgres-source psql -U sourceuser -d sourcedb -c "SELECT * FROM clientes;"

# PostgreSQL Destino
docker exec postgres-destination psql -U destuser -d destdb -c "SELECT * FROM clientes;"
```

### Testar Manualmente

```powershell
# INSERT
docker exec postgres-source psql -U sourceuser -d sourcedb -c "INSERT INTO clientes (nome, email, cidade) VALUES ('Teste', 'teste@email.com', 'SP');"

# UPDATE
docker exec postgres-source psql -U sourceuser -d sourcedb -c "UPDATE clientes SET cidade = 'RJ' WHERE id = 1;"

# DELETE
docker exec postgres-source psql -U sourceuser -d sourcedb -c "DELETE FROM clientes WHERE id = 3;"
```

## Troubleshooting

### Containers não sobem

```powershell
# Ver logs de erro
docker-compose logs

# Reiniciar tudo
docker-compose down
docker-compose up -d
```

### Conectores com erro

```powershell
# Ver status
curl http://localhost:8083/connectors/postgres-source-connector/status

# Reiniciar conector
curl -X POST http://localhost:8083/connectors/postgres-source-connector/restart

# Recriar conectores
.\scripts\setup-connectors.ps1
```

### Consumer Python com erro

```powershell
# Verificar se dependências estão instaladas
pip list | grep -E "confluent-kafka|minio"

# Reinstalar
pip install --upgrade confluent-kafka minio
```

### Dados não replicam

```powershell
# 1. Verificar slot de replicação
docker exec postgres-source psql -U sourceuser -d sourcedb -c "SELECT * FROM pg_replication_slots;"

# 2. Verificar tópicos Kafka
docker exec kafka kafka-topics --list --bootstrap-server localhost:29092

# 3. Ver mensagens no Kafka
docker exec kafka kafka-console-consumer --bootstrap-server localhost:29092 --topic cdc.public.clientes --from-beginning --max-messages 5
```

## Parar o Ambiente

### Parar sem remover dados

```powershell
docker-compose stop
```

### Parar e remover tudo (limpar)

```powershell
docker-compose down -v
```

### Reiniciar do zero

```powershell
# Limpar tudo
docker-compose down -v

# Subir novamente
docker-compose up -d

# Reconfigurar
.\scripts\setup-connectors.ps1

# Reiniciar consumer
cd scripts
python kafka-to-minio.py
```

## Ordem de Desligamento Seguro

1. Parar consumer Python (Ctrl+C)
2. Parar containers: `docker-compose stop`
3. (Opcional) Remover volumes: `docker-compose down -v`

## Resumo da Ordem Completa

```powershell
# 1. Subir infraestrutura
docker-compose up -d

# 2. Configurar CDC
.\scripts\setup-connectors.ps1

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Iniciar consumer (terminal separado)
cd scripts
python kafka-to-minio.py

# 5. Executar mutações (outro terminal)
.\scripts\executar-mutacoes.ps1

# 6. Validar replicação
.\scripts\validar-replicacao.ps1

# 7. Acessar interfaces web
# - Kafka UI: http://localhost:8080
# - MinIO: http://localhost:9001
```

**Tempo total:** ~5-10 minutos

**Pronto para demonstração!**
