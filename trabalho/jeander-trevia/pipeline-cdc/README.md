# Pipeline CDC - Sistema de Replicação de Dados em Tempo Real

Pipeline de captura e replicação de dados de vendas usando **Change Data Capture (CDC)**, **Debezium**, **Apache Kafka** e múltiplos destinos de armazenamento.

## 🏗️ Arquitetura

```
PostgreSQL Origem (vendas)
    ↓ [WAL Replication]
Debezium CDC Connector
    ↓ [Event Stream]
Apache Kafka (stream.vendas)
    ↓ ↓
    ↓ └──→ PostgreSQL Réplica (JDBC Sink)
    └─────→ MinIO Object Storage (Consumer Python)
```

## 📋 Componentes

| Componente | Descrição | Porta |
|------------|-----------|-------|
| **pg-origin** | PostgreSQL origem com vendas | 5432 |
| **pg-replica** | PostgreSQL réplica sincronizada | 5433 |
| **kafka-broker** | Apache Kafka event streaming | 9092 |
| **stream-connector** | Debezium Kafka Connect | 8083 |
| **object-storage** | MinIO (S3-compatible) | 9000/9001 |
| **kafka-dashboard** | Kafka UI (interface web) | 8080 |
| **prometheus** | Monitoramento de métricas | 9090 |
| **grafana** | Dashboards e visualizações | 3000 |

## 🚀 Quick Start

### Pré-requisitos

- Docker Desktop (ou Docker Engine + Docker Compose)
- Python 3.8+
- 8GB RAM disponível

### 1. Iniciar Pipeline

```bash
cd pipeline-cdc

# Subir todos os containers
docker-compose up -d

# Aguardar inicialização (1-2 minutos)
docker-compose ps
```

Os conectores CDC serão criados automaticamente.

### 2. Instalar Dependências Python

```bash
# Criar ambiente virtual (recomendado)
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# ou
venv\Scripts\activate  # Windows

# Instalar dependências
pip install -r requirements.txt
```

### 3. Iniciar Consumer MinIO

```bash
cd scripts
python stream_to_storage.py
```

Deixe este terminal aberto. O consumer processará eventos em tempo real.

### 4. Simular Operações

Em outro terminal:

```bash
cd scripts
python simulate_operations.py
```

Use o menu interativo para:
- Inserir novas vendas (CREATE)
- Atualizar vendas existentes (UPDATE)
- Remover vendas (DELETE)
- Executar cenário completo

### 5. Validar Replicação

```bash
cd scripts
python validate_replication.py
```

Este script compara:
- PostgreSQL Origem vs Réplica
- Estatísticas de sincronização
- Arquivos no MinIO

## 📊 Acessos Web

| Interface | URL | Credenciais |
|-----------|-----|-------------|
| Kafka UI | http://localhost:8080 | - |
| MinIO Console | http://localhost:9001 | storage_admin / storage_2024_pass |
| Grafana | http://localhost:3000 | admin / pipeline2024 |
| Prometheus | http://localhost:9090 | - |

## 🗂️ Estrutura do Projeto

```
pipeline-cdc/
├── docker-compose.yml              # Orquestração de containers
├── requirements.txt                # Dependências Python
├── README.md                       # Este arquivo
├── GUIA_COMPLETO.md               # Documentação detalhada
├── config/
│   ├── source-connector.json      # Configuração Debezium Source
│   └── sink-connector.json        # Configuração JDBC Sink
├── scripts/
│   ├── setup-origin.sql           # Inicialização DB origem
│   ├── setup-replica.sql          # Inicialização DB réplica
│   ├── stream_to_storage.py       # Consumer Kafka → MinIO
│   ├── simulate_operations.py     # Simulador de operações
│   └── validate_replication.py    # Validador de sincronização
└── monitoring/
    ├── prometheus/
    │   └── prometheus.yml         # Configuração Prometheus
    └── grafana/
        └── dashboards/            # Dashboards Grafana
```

## 🔄 Fluxo de Dados

### 1. INSERT (Venda Nova)

```
1. App/Script → INSERT INTO vendas
2. PostgreSQL → Grava no WAL (Write-Ahead Log)
3. Debezium → Lê WAL via replication slot
4. Debezium → Publica evento no Kafka (stream.vendas)
5a. JDBC Sink → Consome e grava em pg-replica
5b. Python Consumer → Consome e grava no MinIO
```

**Estrutura MinIO:**
```
vendas/2024/12/08/14/c_20241208_143022_456_123.json
       ^^^^/^^/^^/^^/^ ^^^^^^^^^^^^^^^^^^^ ^^^
       ano  mês dia hr op    timestamp     id
```

### 2. UPDATE (Alteração)

```
1. UPDATE vendas SET status='CONCLUIDA'
2. Evento CDC inclui "before" e "after"
3. Réplica: UPSERT (INSERT ... ON CONFLICT UPDATE)
4. MinIO: Arquivo separado com ambos estados
```

### 3. DELETE (Remoção)

```
1. DELETE FROM vendas WHERE id=X
2. Evento CDC tipo "d" (delete)
3. Réplica: Marca __deleted=TRUE (soft-delete)
4. MinIO: Arquivo com estado "before" na pasta d/
```

## 📈 Monitoramento

### Verificar Status dos Conectores

```bash
# Listar conectores
curl http://localhost:8083/connectors

# Status do source
curl http://localhost:8083/connectors/sales-cdc-source/status

# Status do sink
curl http://localhost:8083/connectors/sales-jdbc-sink/status
```

### Métricas Kafka

Acesse **Kafka UI**: http://localhost:8080

- Topics e mensagens
- Consumer groups e lag
- Status dos conectores
- Schemas registrados

### Dashboards Grafana

Acesse **Grafana**: http://localhost:3000

- Login: `admin` / `pipeline2024`
- Dashboards de performance
- Latência de replicação
- Volume de eventos

## 🛠️ Comandos Úteis

### Docker

```bash
# Ver logs de um serviço
docker-compose logs -f stream-connector
docker-compose logs -f kafka-broker

# Reiniciar um serviço
docker-compose restart stream-connector

# Parar tudo
docker-compose stop

# Reiniciar do zero (apaga volumes!)
docker-compose down -v
docker-compose up -d
```

### Banco de Dados

```bash
# Conectar ao banco origem
docker exec -it pg-origin-db psql -U originadmin -d salesdb

# Conectar ao banco réplica
docker exec -it pg-replica-db psql -U replicaadmin -d salesdb_replica

# Queries úteis
SELECT * FROM vendas ORDER BY id DESC LIMIT 10;
SELECT COUNT(*), status FROM vendas GROUP BY status;
```

### Kafka

```bash
# Listar tópicos
docker exec kafka-broker kafka-topics --list \
  --bootstrap-server localhost:9092

# Consumir mensagens
docker exec kafka-broker kafka-console-consumer \
  --bootstrap-server localhost:9092 \
  --topic stream.vendas \
  --from-beginning
```

## 🔧 Troubleshooting

### Conectores com Erro

```bash
# Verificar status
curl http://localhost:8083/connectors/sales-cdc-source/status

# Reiniciar conector
curl -X POST http://localhost:8083/connectors/sales-cdc-source/restart

# Ver logs detalhados
docker logs debezium-stream-connector -f
```

### Replicação Não Funciona

```bash
# 1. Verificar replication slot no PostgreSQL
docker exec pg-origin-db psql -U originadmin -d salesdb \
  -c "SELECT * FROM pg_replication_slots;"

# 2. Verificar se tópico Kafka existe
docker exec kafka-broker kafka-topics --list \
  --bootstrap-server localhost:9092

# 3. Verificar consumer group
docker exec kafka-broker kafka-consumer-groups --list \
  --bootstrap-server localhost:9092
```

### Consumer Python com Erro

```bash
# Verificar conexão Kafka
telnet localhost 9092

# Verificar conexão MinIO
curl http://localhost:9000/minio/health/live

# Reinstalar dependências
pip install --upgrade -r requirements.txt
```

## 🧪 Testes de CDC

### Teste Básico

```bash
# 1. Inserir venda
docker exec pg-origin-db psql -U originadmin -d salesdb -c \
  "INSERT INTO vendas (codigo_venda, produto, quantidade, preco_unitario, vendedor, cliente, regiao)
   VALUES ('VND-TEST-001', 'Produto Teste', 1, 99.90, 'Teste', 'Cliente Teste', 'Sul');"

# 2. Aguardar 5 segundos

# 3. Verificar réplica
docker exec pg-replica-db psql -U replicaadmin -d salesdb_replica -c \
  "SELECT * FROM vendas WHERE codigo_venda='VND-TEST-001';"

# 4. Verificar MinIO Console
# http://localhost:9001 → bucket sales-pipeline → vendas/
```

### Teste de Carga

```python
# Use o simulador
python scripts/simulate_operations.py

# Opção 4: Cenário completo
# - Insere 5 vendas
# - Atualiza 3 vendas
# - Remove 2 vendas
```

## 📚 Documentação Adicional

- [GUIA_COMPLETO.md](GUIA_COMPLETO.md) - Arquitetura detalhada e conceitos
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) - Soluções para problemas comuns

## 🎯 Casos de Uso

Este pipeline é ideal para:

- ✅ **Data Lakes em Tempo Real** - Alimentar data lakes com dados transacionais
- ✅ **Disaster Recovery** - Manter réplica sincronizada para backup
- ✅ **Auditoria e Compliance** - Rastrear todas as mudanças
- ✅ **Analytics em Tempo Real** - Processar eventos para dashboards
- ✅ **Migração de Sistemas** - Sincronizar dados entre sistemas
- ✅ **Event Sourcing** - Manter histórico completo de eventos

## 🔐 Segurança

**⚠️ AMBIENTE DE DESENVOLVIMENTO**

Este setup usa credenciais padrão e comunicação não-criptografada.

Para **produção**, implemente:

- SSL/TLS em todas as conexões
- Autenticação forte (SASL, OAuth)
- Secrets management (Vault, AWS Secrets Manager)
- Network policies e firewalls
- Criptografia de dados em repouso

## 📝 Licença

Este projeto é fornecido como material educacional.

## 🤝 Contribuindo

Melhorias e sugestões são bem-vindas!

---

**Desenvolvido como demonstração de Pipeline CDC com tecnologias modernas**
