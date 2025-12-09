# Guia Completo - Pipeline CDC de Vendas

## 📚 Índice

1. [Visão Geral](#visão-geral)
2. [Arquitetura Detalhada](#arquitetura-detalhada)
3. [Componentes](#componentes)
4. [Fluxo de Dados](#fluxo-de-dados)
5. [Conceitos CDC](#conceitos-cdc)
6. [Configurações Avançadas](#configurações-avançadas)
7. [Performance e Otimização](#performance-e-otimização)
8. [Produção](#produção)

---

## Visão Geral

Este pipeline implementa **Change Data Capture (CDC)** para capturar e replicar mudanças em tempo real de um banco de dados PostgreSQL para múltiplos destinos.

### Tecnologias Principais

- **Debezium 2.4** - CDC Connector
- **Apache Kafka 7.5** - Event Streaming
- **PostgreSQL 15** - Database
- **MinIO** - Object Storage (S3-compatible)
- **Prometheus + Grafana** - Monitoring

### Características

✅ **Replicação em Tempo Real** - Latência de 2-5 segundos
✅ **Múltiplos Destinos** - PostgreSQL réplica + MinIO
✅ **Zero Impacto** - Lê WAL sem afetar produção
✅ **Tolerante a Falhas** - Retoma de onde parou
✅ **Escalável** - Suporta múltiplas tabelas e partições

---

## Arquitetura Detalhada

### Diagrama Completo

```
┌─────────────────────────────────────────────────────────────────┐
│                    CAMADA DE DADOS DE ORIGEM                    │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  PostgreSQL Origin (pg-origin:5432)                      │  │
│  │                                                           │  │
│  │  Database: salesdb                                       │  │
│  │  Tabela: vendas                                          │  │
│  │                                                           │  │
│  │  WAL Config:                                             │  │
│  │  • wal_level=logical                                     │  │
│  │  • max_wal_senders=3                                     │  │
│  │  • max_replication_slots=3                               │  │
│  │                                                           │  │
│  │  Dados Iniciais: 10 vendas de exemplo                   │  │
│  └──────────────────────────────────────────────────────────┘  │
│                             │                                   │
└─────────────────────────────┼───────────────────────────────────┘
                              │
                              │ Logical Replication Protocol
                              │ (Replication Slot: sales_replication_slot)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CAMADA DE CAPTURA CDC                        │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Debezium Connector (stream-connector:8083)              │  │
│  │                                                           │  │
│  │  Conector: sales-cdc-source                              │  │
│  │  Tipo: PostgresConnector                                 │  │
│  │  Plugin: pgoutput                                        │  │
│  │                                                           │  │
│  │  Funcionalidades:                                        │  │
│  │  • Lê WAL continuamente                                  │  │
│  │  • Converte para eventos CDC                             │  │
│  │  • Publica no Kafka                                      │  │
│  │  • Heartbeat a cada 10s                                  │  │
│  │  • Snapshot inicial (inicial mode)                       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                             │                                   │
└─────────────────────────────┼───────────────────────────────────┘
                              │
                              │ Eventos CDC (JSON + Schema)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    CAMADA DE STREAMING                          │
│                                                                 │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  Apache Kafka (kafka-broker:9092)                        │  │
│  │                                                           │  │
│  │  Tópico: stream.vendas                                   │  │
│  │  Partições: 1 (padrão)                                   │  │
│  │  Retenção: 7 dias                                        │  │
│  │  Formato: JSON com Schema Registry                       │  │
│  │                                                           │  │
│  │  Dependências:                                           │  │
│  │  • Zookeeper (coordenação)                               │  │
│  │  • Schema Registry (schemas Avro)                        │  │
│  └──────────────────────────────────────────────────────────┘  │
│                             │                                   │
└─────────────────────────────┼───────────────────────────────────┘
                              │
                ┌─────────────┴─────────────┐
                │                           │
                ▼                           ▼
┌──────────────────────────┐  ┌──────────────────────────────┐
│    DESTINO 1: RÉPLICA    │  │    DESTINO 2: STORAGE        │
│                          │  │                              │
│  JDBC Sink Connector     │  │  Python Consumer             │
│  (sales-jdbc-sink)       │  │  (stream_to_storage.py)      │
│                          │  │                              │
│  Transformações:         │  │  Estrutura por Data:         │
│  • ExtractNewRecordState │  │  vendas/YYYY/MM/DD/HH/       │
│  • UPSERT mode           │  │    op_timestamp_id.json      │
│  • Soft-delete           │  │                              │
│                          │  │  Metadados Completos:        │
│         ▼                │  │  • Operação (c/r/u/d)        │
│  ┌──────────────────┐    │  │  • Timestamp                 │
│  │ PostgreSQL       │    │  │  • Source info (LSN, txId)   │
│  │ Replica          │    │  │  • Before/After states       │
│  │ (pg-replica)     │    │  │                              │
│  │                  │    │  │         ▼                    │
│  │ salesdb_replica  │    │  │  ┌──────────────────────┐   │
│  │                  │    │  │  │ MinIO                │   │
│  │ Tabela: vendas   │    │  │  │ (object-storage)     │   │
│  │ (com __deleted)  │    │  │  │                      │   │
│  └──────────────────┘    │  │  │ Bucket:              │   │
│                          │  │  │ sales-pipeline       │   │
└──────────────────────────┘  │  └──────────────────────┘   │
                              └──────────────────────────────┘

┌─────────────────────────────────────────────────────────────────┐
│                    CAMADA DE MONITORAMENTO                      │
│                                                                 │
│  ┌────────────────────┐  ┌────────────────────────────────┐   │
│  │  Prometheus        │  │  Grafana                       │   │
│  │  (9090)            │  │  (3000)                        │   │
│  │                    │  │                                │   │
│  │  Métricas:         │  │  Dashboards:                   │   │
│  │  • Kafka JMX       │  │  • Kafka Performance           │   │
│  │  • Connect JMX     │  │  • Replication Lag             │   │
│  │  • Custom metrics  │  │  • Error Rates                 │   │
│  └────────────────────┘  └────────────────────────────────┘   │
│                                                                 │
│  ┌────────────────────────────────────────────────────────┐   │
│  │  Kafka UI (8080)                                       │   │
│  │  • Visualizar tópicos e mensagens                      │   │
│  │  • Status conectores                                   │   │
│  │  • Consumer groups                                     │   │
│  └────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
```

---

## Componentes

### 1. PostgreSQL Origin (pg-origin)

**Função:** Banco de dados de origem com dados de vendas

**Configuração WAL:**
```sql
wal_level = logical          -- Habilita replicação lógica
max_wal_senders = 3          -- Até 3 consumidores WAL
max_replication_slots = 3    -- Até 3 slots
shared_buffers = 256MB       -- Buffer de memória
effective_cache_size = 1GB   -- Cache estimado
```

**Tabela Vendas:**
- `id` - PK auto-incremento
- `codigo_venda` - Código único (VND-YYYYMMDD-XXXX)
- `produto` - Nome do produto
- `quantidade` - Quantidade vendida
- `preco_unitario` - Preço por unidade
- `valor_total` - Calculado automaticamente
- `vendedor` - Nome do vendedor
- `cliente` - Nome do cliente
- `regiao` - Região da venda
- `status` - PENDENTE, PROCESSANDO, CONCLUIDA, CANCELADA
- `data_venda` - Timestamp da venda
- `ultima_atualizacao` - Atualizado via trigger

**Write-Ahead Log (WAL):**
- Log sequencial de todas as transações
- Usado para crash recovery e replicação
- Debezium lê via replication slot
- LSN (Log Sequence Number) marca posição

### 2. Debezium Connector (stream-connector)

**Função:** Captura mudanças do WAL e publica no Kafka

**Source Connector (sales-cdc-source):**
```json
{
  "connector.class": "PostgresConnector",
  "plugin.name": "pgoutput",
  "slot.name": "sales_replication_slot",
  "publication.name": "sales_publication",
  "topic.prefix": "pipeline",
  "snapshot.mode": "initial",
  "heartbeat.interval.ms": "10000"
}
```

**Formato do Evento:**
```json
{
  "schema": { /* Avro schema */ },
  "payload": {
    "before": { /* estado anterior (UPDATE/DELETE) */ },
    "after": { /* estado novo (INSERT/UPDATE) */ },
    "source": {
      "connector": "postgresql",
      "db": "salesdb",
      "table": "vendas",
      "lsn": 26716872,
      "txId": 742
    },
    "op": "c",  // c=create, u=update, d=delete, r=read
    "ts_ms": 1702923456789
  }
}
```

### 3. Apache Kafka (kafka-broker)

**Função:** Event streaming platform

**Tópico: stream.vendas**
- Criado automaticamente via regex router
- Key: ID da venda (garante ordem)
- Partições: 1 (escalável conforme necessário)
- Retenção: 7 dias

**Zookeeper:**
- Coordenação do cluster
- Metadata management
- Leader election

**Schema Registry:**
- Armazena schemas Avro
- Versionamento
- Compatibilidade

### 4. JDBC Sink Connector (sales-jdbc-sink)

**Função:** Consome Kafka e grava em PostgreSQL réplica

**Configuração:**
```json
{
  "connector.class": "JdbcSinkConnector",
  "insert.mode": "upsert",
  "primary.key.mode": "record_key",
  "delete.enabled": "true",
  "transforms": "unwrap,addDeletedFlag"
}
```

**Transformações:**
1. **ExtractNewRecordState** - Remove envelope CDC
2. **UPSERT** - INSERT ... ON CONFLICT UPDATE
3. **Soft-delete** - Marca __deleted=true em DELETEs

### 5. Python Consumer (stream_to_storage.py)

**Função:** Consome Kafka e armazena no MinIO

**Estrutura de Pastas:**
```
vendas/
  └── 2024/
      └── 12/
          └── 08/
              └── 14/
                  ├── c_20241208_143022_456_123.json  (CREATE)
                  ├── u_20241208_143045_789_123.json  (UPDATE)
                  └── d_20241208_143100_012_125.json  (DELETE)
```

**Formato do Arquivo:**
```json
{
  "metadata": {
    "operation": "CREATE",
    "operation_code": "c",
    "timestamp": "2024-12-08T14:30:22.456",
    "source": {
      "connector": "postgresql",
      "lsn": 26716872,
      "txId": 742
    }
  },
  "record": {
    "id": 123,
    "codigo_venda": "VND-20241208-1234",
    "produto": "Notebook Dell",
    "valor_total": 6599.80
  }
}
```

**Group ID Dinâmico:**
- Usa timestamp no group ID
- Força processar desde o início
- Útil para reprocessamento

### 6. MinIO (object-storage)

**Função:** Object storage S3-compatible

**Características:**
- API compatível com S3
- Console web (porta 9001)
- Bucket: sales-pipeline
- Retention policies configuráveis

### 7. Monitoring Stack

**Prometheus:**
- Coleta métricas JMX do Kafka
- Métricas do Kafka Connect
- Retention de 15 dias

**Grafana:**
- Dashboards pré-configurados
- Alertas (configurável)
- Login: admin/pipeline2024

**Kafka UI:**
- Interface web para Kafka
- Visualizar mensagens
- Gerenciar conectores

---

## Fluxo de Dados

### Cenário 1: INSERT

```
1. App/Script:
   INSERT INTO vendas (codigo_venda, produto, ...)
   VALUES ('VND-001', 'Notebook', ...);

2. PostgreSQL:
   • Grava transação no WAL
   • Commit
   • LSN incrementado

3. Debezium:
   • Lê WAL via replication slot
   • Detecta INSERT (op='c')
   • Cria evento CDC
   • Registra schema no Schema Registry

4. Kafka:
   • Recebe evento
   • Armazena em stream.vendas
   • Partition baseada na key (id)

5a. JDBC Sink:
    • Consome evento
    • ExtractNewRecordState → extrai "after"
    • Gera: INSERT ... ON CONFLICT (id) DO UPDATE
    • Executa em pg-replica
    • Commit offset

5b. Python Consumer:
    • Consome evento
    • Extrai metadata e record
    • Cria path: vendas/2024/12/08/14/
    • Upload JSON para MinIO
    • Imprime log
```

**Latência típica:** 2-5 segundos (end-to-end)

### Cenário 2: UPDATE

```
1. UPDATE vendas SET status='CONCLUIDA' WHERE id=123;

2. Evento CDC inclui:
   "before": {"id": 123, "status": "PROCESSANDO", ...}
   "after": {"id": 123, "status": "CONCLUIDA", ...}

3. JDBC Sink:
   • UPSERT atualiza registro

4. Python:
   • Arquivo separado com ambos estados
   • pasta: vendas/YYYY/MM/DD/HH/u_*.json
```

### Cenário 3: DELETE

```
1. DELETE FROM vendas WHERE id=125;

2. Debezium emite 2 mensagens:

   Msg 1 (DELETE):
   {
     "op": "d",
     "before": {"id": 125, ...},
     "after": null
   }

   Msg 2 (TOMBSTONE):
   {
     "key": {"id": 125},
     "value": null
   }

3. JDBC Sink:
   • Não faz DELETE físico
   • UPDATE vendas SET __deleted=true WHERE id=125

4. Python:
   • Msg 1: Grava arquivo com estado "before"
   • Msg 2: Ignora tombstone
```

---

## Conceitos CDC

### At-Least-Once Delivery

**Garantia:** Cada mensagem é entregue pelo menos uma vez

**Funcionamento:**
```
PostgreSQL → Debezium:
  • Replication slot mantém LSN
  • Se Debezium cair, retoma do último LSN lido

Debezium → Kafka:
  • Retry até confirmar gravação
  • Kafka retorna offset

Kafka → Consumers:
  • Commit offset após processar
  • Se consumer cair, reprocessa última mensagem
```

**Consequência:** Mensagem pode ser duplicada

**Mitigação:** Operações idempotentes (UPSERT)

### Ordenação de Eventos

**Garantia:** Ordem preservada **por chave** (PK)

**Como funciona:**
- Mesma chave → mesma partição
- Ordem garantida dentro da partição

**Exemplo:**
```
Registro ID=123:
  1. INSERT  (offset 100)
  2. UPDATE  (offset 105)
  3. DELETE  (offset 110)

Garantido processar nessa ordem exata
```

### Snapshot Inicial

**Primeira execução:**
1. Debezium tira snapshot da tabela
2. Gera eventos tipo "r" (read)
3. Depois passa para streaming mode

**Modes:**
- `initial`: Snapshot + streaming (padrão)
- `never`: Só streaming
- `initial_only`: Só snapshot

---

## Configurações Avançadas

### Adicionar Mais Tabelas

```json
// source-connector.json
{
  "table.include.list": "public.vendas,public.produtos,public.clientes"
}
```

Cada tabela gera tópico separado:
- `stream.vendas`
- `stream.produtos`
- `stream.clientes`

### Escalar Kafka

**Adicionar partições:**
```bash
docker exec kafka-broker kafka-topics \
  --alter \
  --topic stream.vendas \
  --partitions 3 \
  --bootstrap-server localhost:9092
```

**Paralelismo:**
- Múltiplos consumers no mesmo group
- Cada consumer processa partições diferentes

### Transformações Customizadas

**Single Message Transform (SMT):**
```json
{
  "transforms": "unwrap,addTimestamp,maskPII",
  "transforms.maskPII.type": "org.example.MaskPII",
  "transforms.maskPII.fields": "email,telefone"
}
```

### Schema Evolution

**Adicionar coluna:**
```sql
ALTER TABLE vendas ADD COLUMN observacoes TEXT;
```

✅ Compatível - Schema Registry aceita

**Remover coluna:**
⚠️ Cuidado - Consumers precisam suportar

**Solução:**
- Adicionar como nullable
- Deprecar (não remover)
- Versionar schema

---

## Performance e Otimização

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

### Tuning PostgreSQL

```
# postgresql.conf
shared_buffers = 256MB
effective_cache_size = 1GB
checkpoint_timeout = 10min
max_wal_size = 2GB
```

### Tuning Kafka

```
# server.properties
num.partitions = 3
replication.factor = 2
min.insync.replicas = 1
log.retention.hours = 168
```

### Tuning Debezium

```json
{
  "max.batch.size": "2048",
  "max.queue.size": "8192",
  "poll.interval.ms": "1000"
}
```

---

## Produção

### Checklist de Segurança

- [ ] SSL/TLS em todas as conexões
- [ ] Autenticação forte (SASL, mTLS)
- [ ] Secrets management (Vault)
- [ ] Network policies
- [ ] Criptografia em repouso
- [ ] Audit logging
- [ ] Firewall rules

### Alta Disponibilidade

**Kafka:**
- Múltiplos brokers
- Replication factor ≥ 3
- Min in-sync replicas = 2

**PostgreSQL:**
- Streaming replication
- Failover automático (Patroni)
- Connection pooling (PgBouncer)

**Debezium:**
- Distributed mode
- Múltiplos workers
- Auto-rebalance

### Monitoring

**Métricas Críticas:**
- Consumer lag
- Replication slot size
- Connector errors
- Throughput
- Latência end-to-end

**Alertas:**
- Lag > 1000 mensagens
- Connector FAILED
- Disk usage > 80%
- Replication slot > 1GB

---

**Desenvolvido como demonstração educacional de Pipeline CDC**
