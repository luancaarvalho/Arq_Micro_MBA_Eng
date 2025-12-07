# Pipeline CDC Fim a Fim

Pipeline de Change Data Capture (CDC) capturando eventos de PostgreSQL e distribuindo para 2 destinos.

## Arquitetura

```
PostgreSQL Source → Debezium → Kafka
                                  ↓
                    ┌─────────────┴────────────┐
                    ↓                          ↓
              Consumer Postgres          Consumer MinIO
                    ↓                          ↓
              PostgreSQL Dest            MinIO (Parquet)
```

**Tecnologias:** Kafka, Debezium, PostgreSQL, MinIO, Python, JSON, Parquet

## Executar

```bash
# 1. Subir infraestrutura
make setup

# 2. Executar mutações (INSERT/UPDATE/DELETE)
make mutate

# 3. Validar dados nos destinos
make validate
```

## Estrutura

```
trabalho/
├── docker-compose.yml              # Infraestrutura completa
├── Makefile                        # Comandos automatizados
├── requirements.txt                # Dependências Python
├── connectors/
│   └── debezium-postgres-source.json
├── consumers/
│   ├── Dockerfile
│   ├── main.py                     # Entry point
│   ├── postgres_consumer.py        # Consumer → Postgres
│   ├── minio_consumer.py           # Consumer → MinIO
│   └── requirements.txt            # Deps dos consumers
└── scripts/
    ├── init-source.sql             # Setup banco origem
    ├── init-dest.sql               # Setup banco destino
    ├── mutations.py                # INSERT/UPDATE/DELETE
    └── validate.py                 # Validação automática
```

## Execução Manual

```bash
# Criar ambiente virtual
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Subir serviços
docker-compose up -d

# Aguardar serviços (Debezium leva ~60s)
sleep 60

# Configurar Debezium
curl -X POST http://localhost:8083/connectors \
  -H "Content-Type: application/json" \
  -d @connectors/debezium-postgres-source.json

# Executar mutações
python scripts/mutations.py

# Validar
python scripts/validate.py
```


## Validação

### PostgreSQL Destino
```bash
docker exec -it postgres-dest psql -U destuser -d destdb

# Queries
SELECT COUNT(*) FROM customers;
SELECT cdc_operation, COUNT(*) FROM customers GROUP BY cdc_operation;
SELECT * FROM customers ORDER BY cdc_timestamp DESC LIMIT 5;
```

### MinIO
- Console: http://localhost:9001 (minioadmin/minioadmin)
- Bucket: `cdc-data`
- Estrutura: `{table}/year={Y}/month={M}/day={D}/*.parquet`

### Kafka
```bash
# Tópicos
docker exec kafka kafka-topics --bootstrap-server localhost:9092 --list | grep cdc

# Consumer lag
docker exec kafka kafka-consumer-groups --bootstrap-server localhost:9092 \
  --describe --group postgres-consumer-group
```

## Comandos Úteis

```bash
make logs           # Ver logs
make psql-source    # Conectar no source
make psql-dest      # Conectar no destino
make clean          # Limpar tudo
```
