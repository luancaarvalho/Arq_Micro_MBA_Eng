# Pipeline CDC com Debezium e Kafka

Pipeline de replicação de dados usando Change Data Capture (CDC), Debezium, Kafka e múltiplos destinos.

## Arquitetura

```
PostgreSQL (Fonte) --> Debezium --> Kafka --> PostgreSQL (Destino)
                                          \--> MinIO (S3)
```

## Pré-requisitos

- Docker Desktop instalado
- Python 3.8+
- PowerShell (Windows)
- 8GB RAM disponível

## Estrutura do Projeto

```
CDC/
├── docker-compose.yml
├── README.md
├── requirements.txt
├── connectors/
│   ├── debezium-source-connector.json
│   └── postgres-sink-connector.json
└── scripts/
    ├── init-source.sql
    ├── init-destination.sql
    ├── setup-connectors.ps1
    ├── executar-mutacoes.ps1
    ├── validar-replicacao.ps1
    ├── mutacoes.sql
    └── kafka-to-minio.py
```

## Como Executar

### 1. Subir os containers

```powershell
docker-compose up -d
```

Aguarde 1-2 minutos para todos os serviços iniciarem. Os conectores CDC serão criados automaticamente.

Verifique o status:

```powershell
docker-compose ps
```

### 2. Iniciar consumer MinIO (segundo destino)

```powershell
# Instalar dependências Python
pip install -r requirements.txt

# Executar consumer
cd scripts
python kafka-to-minio.py
```

Deixe este terminal aberto. O consumer processará mensagens em tempo real.

### 3. Executar mutações (INSERT/UPDATE/DELETE)

Em outro terminal, execute o script de mutações:

```powershell
.\scripts\executar-mutacoes.ps1
```

Este script executa automaticamente:
- 3 INSERTs (novos clientes)
- 3 UPDATEs (alterações em clientes existentes)
- 1 DELETE (remoção de cliente)

**Comandos manuais (opcional):**
```powershell
# INSERT
docker exec postgres-source psql -U sourceuser -d sourcedb -c "INSERT INTO clientes (nome, email, cidade) VALUES ('Novo Cliente', 'novo@email.com', 'São Paulo');"

# UPDATE
docker exec postgres-source psql -U sourceuser -d sourcedb -c "UPDATE clientes SET cidade = 'Rio de Janeiro' WHERE id = 1;"

# DELETE
docker exec postgres-source psql -U sourceuser -d sourcedb -c "DELETE FROM clientes WHERE id = 3;"
```

### 4. Validar replicação

Execute o script de validação:

```powershell
.\scripts\validar-replicacao.ps1
```

Este script compara os dados em:
- PostgreSQL Fonte
- PostgreSQL Destino
- MinIO (instruções de acesso)

**Validação manual:**
```powershell
# PostgreSQL Destino
docker exec postgres-destination psql -U destuser -d destdb -c "SELECT * FROM clientes;"

# MinIO
# Acesse: http://localhost:9001
# Login: minioadmin / minioadmin
# Navegue: bucket cdc-data > pasta clientes/
```

## Acessos

| Serviço | URL | Credenciais |
|---------|-----|-------------|
| Kafka UI | http://localhost:8080 | - |
| MinIO Console | http://localhost:9001 | minioadmin / minioadmin |
| PostgreSQL Fonte | localhost:5432 | sourceuser / sourcepass |
| PostgreSQL Destino | localhost:5433 | destuser / destpass |

## Portas Utilizadas

- 5432: PostgreSQL Fonte
- 5433: PostgreSQL Destino
- 8080: Kafka UI
- 8081: Schema Registry
- 8083: Kafka Connect
- 9000: MinIO API
- 9001: MinIO Console
- 9092: Kafka Broker

## Comandos Úteis

```powershell
# Ver logs de um serviço
docker-compose logs -f kafka-connect

# Ver logs da criação dos conectores
docker-compose logs setup-connectors

# Parar tudo
docker-compose stop

# Reiniciar do zero
docker-compose down -v
docker-compose up -d

# Recriar conectores manualmente (opcional)
.\scripts\setup-connectors.ps1

# Ver conectores criados
curl http://localhost:8083/connectors

# Ver status de um conector
curl http://localhost:8083/connectors/postgres-source-connector/status

# Listar tópicos Kafka
docker exec kafka kafka-topics --list --bootstrap-server localhost:29092

# Consumir mensagens Kafka
docker exec kafka kafka-console-consumer --bootstrap-server localhost:29092 --topic cdc.public.clientes --from-beginning
```

## Demonstração de CDC

1. Verifique dados iniciais nos destinos
2. Execute INSERT/UPDATE/DELETE no banco fonte
3. Aguarde 2-5 segundos
4. Verifique que os dados foram replicados automaticamente para:
   - PostgreSQL destino (via JDBC Sink)
   - MinIO (via consumer Python)

## Troubleshooting
a
**Conectores com erro:**
```powershell
curl http://localhost:8083/connectors/postgres-source-connector/status
curl -X POST http://localhost:8083/connectors/postgres-source-connector/restart
```

**Replicação não funciona:**
```powershell
# Verificar slot de replicação
docker exec postgres-source psql -U sourceuser -d sourcedb -c "SELECT * FROM pg_replication_slots;"

# Ver logs
docker logs kafka-connect -f
```

**Limpar e reiniciar:**
```powershell
docker-compose down -v
docker-compose up -d
# Conectores serão criados automaticamente
```
