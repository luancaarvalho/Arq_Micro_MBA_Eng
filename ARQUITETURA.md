# Arquitetura do Pipeline CDC

## Visão Geral

Pipeline de replicação de dados em tempo real usando Change Data Capture (CDC) com Debezium, Kafka e múltiplos destinos.

## Diagrama de Alto Nível

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CAMADA DE FONTE                              │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  PostgreSQL Fonte (porta 5432)                             │     │
│  │  - wal_level=logical (replicação lógica habilitada)        │     │
│  │  - max_wal_senders=1                                       │     │
│  │  - Tabela: public.clientes                                 │     │
│  │  - Write-Ahead Log (WAL) guarda todas as transações        │     │
│  └────────────────────────────────────────────────────────────┘     │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           │ Replication Slot: debezium_slot
                           │ Lê WAL continuamente
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      CAMADA DE CAPTURA (CDC)                         │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  Debezium PostgreSQL Connector (Kafka Connect)             │     │
│  │  - Lê Write-Ahead Log do PostgreSQL                        │     │
│  │  - Transforma transações em eventos CDC                    │     │
│  │  - Publica no tópico: cdc.public.clientes                  │     │
│  │  - Formato: JSON com schema Avro                           │     │
│  └────────────────────────────────────────────────────────────┘     │
└──────────────────────────┬──────────────────────────────────────────┘
                           │
                           │ Eventos CDC (JSON)
                           ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    CAMADA DE STREAMING                               │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  Apache Kafka (porta 9092)                                 │     │
│  │  - Tópico: cdc.public.clientes                             │     │
│  │  - Partições: 1                                            │     │
│  │  - Retenção: 7 dias (default)                              │     │
│  │  - Garantia: At-least-once delivery                        │     │
│  │                                                             │     │
│  │  Zookeeper (porta 2181)                                    │     │
│  │  - Coordenação do cluster Kafka                            │     │
│  │                                                             │     │
│  │  Schema Registry (porta 8081)                              │     │
│  │  - Gerencia schemas Avro                                   │     │
│  │  - Valida compatibilidade                                  │     │
│  │  - Permite evolução de schema                              │     │
│  └────────────────────────────────────────────────────────────┘     │
└────────┬──────────────────────────┬─────────────────────────────────┘
         │                          │
         │                          │
         ▼                          ▼
┌─────────────────────┐    ┌─────────────────────────────┐
│   DESTINO 1         │    │   DESTINO 2                 │
│                     │    │                             │
│  JDBC Sink          │    │  Python Consumer            │
│  Connector          │    │  (kafka-to-minio.py)        │
│  (Kafka Connect)    │    │                             │
│         │           │    │         │                   │
│         ▼           │    │         ▼                   │
│  ┌──────────────┐   │    │  ┌──────────────────┐      │
│  │ PostgreSQL   │   │    │  │ MinIO (S3)       │      │
│  │ Destino      │   │    │  │ porta 9000/9001  │      │
│  │ porta 5433   │   │    │  │                  │      │
│  │              │   │    │  │ Bucket: cdc-data │      │
│  │ Tabela:      │   │    │  │ Estrutura:       │      │
│  │ clientes     │   │    │  │ clientes/        │      │
│  │              │   │    │  │   ├─ c/ (CREATE) │      │
│  │ Replica:     │   │    │  │   ├─ r/ (READ)   │      │
│  │ INSERT/      │   │    │  │   ├─ u/ (UPDATE) │      │
│  │ UPDATE       │   │    │  │   └─ d/ (DELETE) │      │
│  │ DELETE*      │   │    │  │                  │      │
│  └──────────────┘   │    │  └──────────────────┘      │
│                     │    │                             │
│ *Soft-delete        │    │  Arquivos JSON              │
│  (__deleted flag)   │    │  com metadados completos    │
└─────────────────────┘    └─────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    CAMADA DE MONITORAMENTO                           │
│  ┌────────────────────────────────────────────────────────────┐     │
│  │  Kafka UI (porta 8080)                                     │     │
│  │  - Visualização de tópicos e mensagens                     │     │
│  │  - Status dos conectores                                   │     │
│  │  - Consumer groups                                         │     │
│  │                                                             │     │
│  │  MinIO Console (porta 9001)                                │     │
│  │  - Interface web para browser S3                           │     │
│  │  - Upload/download de arquivos                             │     │
│  └────────────────────────────────────────────────────────────┘     │
└─────────────────────────────────────────────────────────────────────┘
```

## Componentes Detalhados

### 1. PostgreSQL Fonte

**Configuração:**
```yaml
environment:
  POSTGRES_USER: sourceuser
  POSTGRES_PASSWORD: sourcepass
  POSTGRES_DB: sourcedb
command:
  - "wal_level=logical"           # Habilita replicação lógica
  - "max_wal_senders=1"           # Permite 1 consumidor WAL
  - "max_replication_slots=1"     # 1 slot de replicação
```

**Tabela:**
```sql
CREATE TABLE clientes (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(100) NOT NULL UNIQUE,
    telefone VARCHAR(20),
    cidade VARCHAR(50),
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

**Write-Ahead Log (WAL):**
- Log sequencial de todas as transações
- Usado para crash recovery e replicação
- Debezium lê esse log via replication slot
- LSN (Log Sequence Number) marca posição

### 2. Debezium Source Connector

**Tipo:** PostgreSQL CDC Connector

**Configuração Principal:**
```json
{
  "connector.class": "io.debezium.connector.postgresql.PostgresConnector",
  "database.hostname": "postgres-source",
  "database.port": "5432",
  "database.user": "sourceuser",
  "database.dbname": "sourcedb",
  "database.server.name": "cdc",
  "table.include.list": "public.clientes",
  "plugin.name": "pgoutput",
  "slot.name": "debezium_slot",
  "topic.prefix": "cdc"
}
```

**Funcionamento:**
1. Conecta ao PostgreSQL via replication protocol
2. Cria replication slot `debezium_slot`
3. Lê WAL continuamente
4. Transforma transações em eventos CDC
5. Publica no Kafka

**Formato do Evento CDC:**
```json
{
  "schema": { /* definição Avro */ },
  "payload": {
    "before": { /* estado anterior */ },
    "after": { /* estado novo */ },
    "source": {
      "version": "2.4.2.Final",
      "connector": "postgresql",
      "name": "cdc",
      "ts_ms": 1765120949699,
      "db": "sourcedb",
      "schema": "public",
      "table": "clientes",
      "txId": 742,
      "lsn": 26716872
    },
    "op": "c",  // c=create, u=update, d=delete, r=read
    "ts_ms": 1765120949825
  }
}
```

### 3. Apache Kafka

**Componentes:**

**a) Kafka Broker (porta 9092)**
- Armazena mensagens em tópicos
- Persistência em disco
- Replicação (em cluster)
- Garantias de ordem por partição

**b) Zookeeper (porta 2181)**
- Coordenação do cluster
- Gerencia metadata
- Eleição de líder
- Configuração distribuída

**c) Schema Registry (porta 8081)**
- Armazena schemas Avro
- Valida compatibilidade de schemas
- Versiona mudanças
- Subject: `cdc.public.clientes-value`

**Tópico CDC:**
```
Nome: cdc.public.clientes
Partições: 1
Replication Factor: 1
Retention: 7 dias
Formato: JSON + Schema Avro
```

**Key da Mensagem:**
```json
{
  "schema": { "type": "struct", "fields": [{"field": "id"}] },
  "payload": { "id": 1 }
}
```
Primary key da tabela - garante ordem de eventos do mesmo registro

### 4. Kafka Connect

**Plataforma de Conectores:**
- Framework para source/sink connectors
- Gerencia offsets automaticamente
- Retry logic integrado
- Distributed mode (escalável)

**Conectores Rodando:**

**a) Debezium Source Connector**
- Produtor: PostgreSQL → Kafka

**b) JDBC Sink Connector**
- Consumidor: Kafka → PostgreSQL Destino

**REST API (porta 8083):**
```
GET    /connectors
GET    /connectors/{name}/status
POST   /connectors
DELETE /connectors/{name}
POST   /connectors/{name}/restart
```

### 5. PostgreSQL Destino

**Configuração:**
```yaml
environment:
  POSTGRES_USER: destuser
  POSTGRES_PASSWORD: destpass
  POSTGRES_DB: destdb
```

**Conector JDBC Sink:**
```json
{
  "connector.class": "io.debezium.connector.jdbc.JdbcSinkConnector",
  "connection.url": "jdbc:postgresql://postgres-destination:5432/destdb",
  "topics": "cdc.public.clientes",
  "table.name.format": "clientes",
  "insert.mode": "upsert",
  "primary.key.mode": "record_key",
  "delete.enabled": "true",
  "transforms": "unwrap",
  "transforms.unwrap.type": "io.debezium.transforms.ExtractNewRecordState",
  "transforms.unwrap.delete.handling.mode": "none"
}
```

**Transformação ExtractNewRecordState:**
```
Antes: {"before": {...}, "after": {...}, "op": "c"}
Depois: {...dados do "after"...}
```

**Modo UPSERT:**
```sql
INSERT INTO clientes (...) VALUES (...)
ON CONFLICT (id) DO UPDATE SET ...
```

**Tratamento de DELETE:**
- Adiciona coluna `__deleted`
- Marca registro como deletado (soft-delete)
- Não remove fisicamente

### 6. MinIO (S3-compatible)

**Portas:**
- 9000: API S3
- 9001: Console Web

**Credenciais:**
- Access Key: minioadmin
- Secret Key: minioadmin

**Bucket:** `cdc-data`

**Estrutura:**
```
cdc-data/
└── clientes/
    ├── c/  # CREATE (INSERTs)
    │   └── 20251207_142132_762452_6.json
    ├── r/  # READ (snapshot inicial)
    │   └── 20251207_142132_518866_1.json
    ├── u/  # UPDATE (alterações)
    │   └── 20251207_142132_906786_1.json
    └── d/  # DELETE (remoções)
        └── 20251207_142133_051564_3.json
```

**Formato do Arquivo:**
```json
{
  "operation": "c",
  "timestamp": "20251207_142132_762452",
  "source": {
    "version": "2.4.2.Final",
    "connector": "postgresql",
    "table": "clientes",
    "lsn": 26716875
  },
  "data": {
    "id": 6,
    "nome": "Fernanda Lima",
    "email": "fernanda.lima@email.com",
    "cidade": "Fortaleza"
  }
}
```

### 7. Consumer Python (kafka-to-minio.py)

**Biblioteca:** confluent-kafka

**Funcionamento:**
```python
# 1. Conecta ao Kafka
consumer = Consumer({
    'bootstrap.servers': 'localhost:9092',
    'group.id': 'minio-sink-consumer-{timestamp}',
    'auto.offset.reset': 'earliest'
})

# 2. Subscribe no tópico
consumer.subscribe(['cdc.public.clientes'])

# 3. Processa mensagens
while True:
    msg = consumer.poll(timeout=1.0)
    if msg:
        # Extrai dados
        # Grava no MinIO
        minio_client.put_object(...)
```

**Group ID Dinâmico:**
- Usa timestamp no group ID
- Força processar todas as mensagens desde o início
- Útil para reprocessamento

**Tratamento de Tombstone:**
```python
if msg.value() is None:
    return True  # Ignora tombstone (DELETE sem payload)
```

## Fluxo de Dados Detalhado

### Cenário 1: INSERT

```
1. Aplicação: INSERT INTO clientes VALUES (...)
   ↓
2. PostgreSQL: Grava no WAL (LSN: 26716875)
   ↓
3. Debezium: Lê WAL via replication slot
   ↓
4. Debezium: Cria evento CDC
   {
     "op": "c",
     "after": {"id": 1, "nome": "João", ...}
   }
   ↓
5. Debezium: Registra schema no Schema Registry
   ↓
6. Debezium: Publica no Kafka (tópico: cdc.public.clientes)
   ↓
7a. JDBC Sink: Consome mensagem
    ↓
    Transforma: ExtractNewRecordState
    ↓
    Gera SQL: INSERT ... ON CONFLICT UPDATE
    ↓
    Executa: PostgreSQL Destino
    ↓
    Commit offset: Kafka

7b. Python Consumer: Consome mensagem
    ↓
    Extrai: operation='c', data={...}
    ↓
    Cria arquivo: clientes/c/20251207_142132_6.json
    ↓
    Upload: MinIO
```

**Latência típica:** 2-5 segundos

### Cenário 2: UPDATE

```
1. UPDATE clientes SET nome='João Silva' WHERE id=1
   ↓
2. Evento CDC:
   {
     "op": "u",
     "before": {"id": 1, "nome": "João"},
     "after": {"id": 1, "nome": "João Silva"}
   }
   ↓
3. JDBC Sink: UPDATE clientes SET nome='João Silva' WHERE id=1
   ↓
4. Python: Grava clientes/u/20251207_142200_1.json
```

### Cenário 3: DELETE

```
1. DELETE FROM clientes WHERE id=1
   ↓
2. Eventos CDC (2 mensagens):

   Msg 1: {
     "op": "d",
     "before": {"id": 1, "nome": "João Silva"}
   }

   Msg 2: {
     "key": {"id": 1},
     "value": null  // Tombstone
   }
   ↓
3. JDBC Sink:
   - Recebe evento "d"
   - Adiciona coluna __deleted = true
   - Não deleta fisicamente
   ↓
4. Python:
   - Processa Msg 1: Grava clientes/d/20251207_142300_1.json
   - Ignora Msg 2: Tombstone
```

## Garantias e Consistência

### At-Least-Once Delivery

**PostgreSQL → Debezium:**
- Replication slot mantém posição
- Se Debezium cair, retoma de onde parou

**Debezium → Kafka:**
- Retry até confirmar gravação
- Kafka retorna offset após gravar

**Kafka → Consumers:**
- Commit offset só após processar
- Se consumer cair, reprocessa última mensagem

**Consequência:** Mensagem pode ser duplicada
**Mitigação:** Operações idempotentes (UPSERT)

### Ordenação

**Garantia:** Ordem preservada **por chave** (primary key)

**Kafka:**
- Mesma chave → mesma partição
- Ordem garantida dentro da partição

**Exemplo:**
```
Registro ID=1:
  INSERT (offset 10)
  UPDATE (offset 15)
  DELETE (offset 20)

Garantido processar nessa ordem
```

### Durabilidade

**PostgreSQL:** WAL em disco
**Kafka:** Mensagens em disco
**MinIO:** Arquivos em disco

**Sistema tolera:**
- Crash de containers
- Reinicializações
- Perda de rede temporária

## Escalabilidade

### Escalar Leitura do WAL

Adicionar mais tabelas:
```json
"table.include.list": "public.clientes,public.pedidos,public.produtos"
```

Cada tabela → tópico separado:
- `cdc.public.clientes`
- `cdc.public.pedidos`
- `cdc.public.produtos`

### Escalar Kafka

**Adicionar partições:**
```
cdc.public.clientes:
  - Partition 0
  - Partition 1
  - Partition 2
```

**Balanceamento:**
- Key (primary key) define partição
- Hash(key) % num_partitions

**Paralelismo:**
- Múltiplos consumers no mesmo group
- Cada consumer processa partições diferentes

### Escalar Destinos

**Adicionar mais consumers:**
- Elasticsearch (busca)
- ClickHouse (analytics)
- DuckDB (queries SQL)
- Snowflake (data warehouse)

Todos consomem do mesmo tópico Kafka

## Monitoramento

### Métricas Kafka Connect

```bash
curl http://localhost:8083/connectors/postgres-source-connector/status
```

**Métricas importantes:**
- State: RUNNING / FAILED
- Offset lag: Diferença entre WAL e Kafka
- Errors: Últimos erros

### Métricas Kafka

Via Kafka UI (http://localhost:8080):
- Messages per second
- Consumer lag
- Disk usage
- Replication status

### Logs

```bash
# Debezium
docker logs kafka-connect -f

# PostgreSQL
docker logs postgres-source -f

# Python Consumer
# Saída direta no terminal
```

## Segurança

### Comunicação

**Atual (dev):**
- PLAINTEXT (sem SSL)
- Credenciais em plaintext

**Produção:**
- Kafka: SSL/TLS + SASL
- PostgreSQL: SSL required
- MinIO: HTTPS
- Schema Registry: Authentication

### Isolamento

**Network:**
```yaml
networks:
  cdc-network:
    driver: bridge
```

Todos os containers na mesma rede privada

### Credenciais

**PostgreSQL Fonte:**
- User: sourceuser
- Pass: sourcepass

**PostgreSQL Destino:**
- User: destuser
- Pass: destpass

**MinIO:**
- Access: minioadmin
- Secret: minioadmin

## Limitações Conhecidas

### 1. DELETE no PostgreSQL Destino

**Problema:** JDBC Sink não faz DELETE físico

**Comportamento:**
- Adiciona coluna `__deleted`
- Marca como true
- Mantém dados (soft-delete)

**Workaround:**
- Job periódico: `DELETE FROM clientes WHERE __deleted = true`
- Consumer Python customizado (igual ao MinIO)

### 2. Schema Evolution

**Adicionar coluna:** OK
```sql
ALTER TABLE clientes ADD COLUMN telefone VARCHAR(20);
```

**Remover coluna:** Cuidado
- Debezium detecta mudança
- Consumers precisam suportar

**Solução:**
- Adicionar como nullable
- Deprecar (não remover)
- Versionar schema no Schema Registry

### 3. Backpressure

**Se destinos ficarem lentos:**
- Kafka acumula mensagens (buffer)
- Consumer lag aumenta
- Disco do Kafka cresce

**Mitigação:**
- Monitorar consumer lag
- Escalar destinos
- Aumentar partições Kafka

## Performance

### Latência

**Típica:** 2-5 segundos

**Breakdown:**
- PostgreSQL WAL → Debezium: ~500ms
- Debezium → Kafka: ~100ms
- Kafka → Consumers: ~50ms
- Consumers → Destinos: ~1-3s

### Throughput

**PostgreSQL WAL:**
- Suporta milhares de tx/s
- Bottleneck: I/O do disco

**Debezium:**
- ~10k eventos/s por conector
- Limitado por I/O do PostgreSQL

**Kafka:**
- Milhões de mensagens/s
- Escalável horizontalmente

**Consumers:**
- JDBC Sink: ~1k inserts/s
- Python: ~500 uploads/s (MinIO)

### Tuning

**PostgreSQL:**
```
shared_buffers = 256MB
effective_cache_size = 1GB
checkpoint_timeout = 10min
```

**Kafka:**
```
num.partitions = 3
replication.factor = 2
min.insync.replicas = 1
```

**Debezium:**
```
max.batch.size = 2048
max.queue.size = 8192
```

## Recuperação de Desastres

### Cenário 1: PostgreSQL Fonte Cai

**Impacto:**
- Aplicação para de funcionar
- Debezium para de ler WAL

**Recuperação:**
```bash
docker-compose restart postgres-source
```

**Retomada:**
- Debezium retoma do último LSN lido
- Nenhum dado perdido (WAL persistido)

### Cenário 2: Kafka Cai

**Impacto:**
- Debezium não consegue publicar
- Consumers não recebem eventos

**Recuperação:**
```bash
docker-compose restart kafka zookeeper
```

**Retomada:**
- Debezium retoma publicação
- Mensagens acumuladas no WAL são processadas

### Cenário 3: Consumer Python Cai

**Impacto:**
- MinIO para de receber arquivos
- PostgreSQL Destino continua funcionando

**Recuperação:**
```bash
python scripts/kafka-to-minio.py
```

**Retomada:**
- Processa todas as mensagens desde o início (group ID dinâmico)
- Arquivos são recriados

### Cenário 4: PostgreSQL Destino Cai

**Impacto:**
- JDBC Sink falha
- Mensagens acumulam no Kafka

**Recuperação:**
```bash
docker-compose restart postgres-destination
```

**Retomada:**
- JDBC Sink retoma do último offset
- Processa mensagens acumuladas

## Conclusão

Arquitetura **robusta, escalável e resiliente** para replicação de dados em tempo real:

- ✅ Zero impacto no banco fonte (lê logs)
- ✅ Buffer durável (Kafka)
- ✅ Múltiplos destinos simultâneos
- ✅ Tolerante a falhas
- ✅ Escalável horizontalmente
- ✅ Padrão da indústria (Netflix, Uber, LinkedIn)

**Ideal para:**
- Data Lakes em tempo real
- Disaster Recovery
- Auditoria e Compliance
- Migração de sistemas
- Sincronização multi-cloud
