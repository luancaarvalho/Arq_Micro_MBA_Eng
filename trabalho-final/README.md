# Pipeline CDC End-to-End — Postgres → Kafka → Postgres + DuckDB (via Parquet)

Este projeto implementa um **pipeline completo de Change Data Capture (CDC)** utilizando:

- **Postgres** como banco de dados fonte  
- **Debezium** para captura das mudanças  
- **Kafka** como broker de eventos  
- **Postgres** como primeiro destino (sink)  
- **DuckDB** como segundo destino analítico (populado automaticamente via consumer)  

O pipeline captura automaticamente **INSERT, UPDATE e DELETE** realizados no banco fonte e replica para **dois destinos diferentes**, conforme solicitado no trabalho.

---

## Arquitetura

Fluxo de dados:

Postgres (Fonte)  
→ Debezium (CDC)  
→ Kafka  
→ JDBC Sink → Postgres (Destino 1)  
→ Consumer Python → Parquet → DuckDB (Destino 2)

---

## Tecnologias Utilizadas

- Docker  
- Docker Compose  
- Apache Kafka  
- Debezium  
- PostgreSQL  
- Python  
- Pandas  
- PyArrow  
- DuckDB  

---

## Estrutura do Projeto

```text
trabalho-final/
├── docker-compose.yml
├── requirements.txt
├── connectors/
│   ├── debezium/
│   │   └── postgres-source.json
│   └── sinks/
│       └── postgres-sink.json
├── sql/
│   └── source/
│       ├── 01_create_schema.sql
│       ├── 02_seed_data.sql
│       └── 03_mutations.sql
├── apps/
│   └── parquet_consumer/
│       └── consumer_parquet.py
├── parquet-data/
├── analytics.duckdb
└── README.md
```

---

## Pré-requisitos

- Docker  
- Docker Compose  
- Python 3.9+  
- pip  

---

## 1. Subir a Infraestrutura

Na raiz do projeto:

```bash
docker compose up -d
```

Verificar se os containers estão ativos:

```bash
docker ps
```

---

## 2. Banco Fonte — Criação das Tabelas e Carga Inicial

As tabelas são criadas automaticamente via:

```text
sql/source/01_create_schema.sql
```

A carga inicial é aplicada com:

```text
sql/source/02_seed_data.sql
```

Caso precise rodar manualmente:

```bash
docker exec -i postgres_source psql -U cdc_user -d cdc_db \
  -f /docker-entrypoint-initdb.d/01_create_schema.sql

docker exec -i postgres_source psql -U cdc_user -d cdc_db \
  -f /docker-entrypoint-initdb.d/02_seed_data.sql
```

---

## 3. Criação do Conector Debezium (CDC)

```bash
curl -X POST http://localhost:8083/connectors \
  -H "Content-Type: application/json" \
  -d @connectors/debezium/postgres-source.json
```

Verificar status:

```bash
curl http://localhost:8083/connectors/postgres-cdc-source/status
```

---

## 4. Criar Sink para Postgres (Destino 1)

```bash
curl -X POST http://localhost:8083/connectors \
  -H "Content-Type: application/json" \
  -d @connectors/sinks/postgres-sink.json
```

Verificar status:

```bash
curl http://localhost:8083/connectors/postgres-cdc-sink/status
```

---

## 5. Executar Mutações (INSERT, UPDATE, DELETE)

Arquivo:

```text
sql/source/03_mutations.sql
```

Executar no banco fonte:

```bash
docker exec -i postgres_source psql -U cdc_user -d cdc_db \
  -f /docker-entrypoint-initdb.d/03_mutations.sql
```

---

## 6. Validar no Postgres Destino (Destino 1)

```bash
docker exec -it postgres_sink psql -U sink_user -d sink_db
```

Consultar:

```sql
SELECT * FROM cdc_public_customers;
SELECT * FROM cdc_public_orders;
```

---

## 7. Segundo Destino — DuckDB Automatizado via Consumer

O segundo destino do pipeline é o **DuckDB**, populado **automaticamente a partir dos eventos CDC que chegam no Kafka** por meio de um consumer em Python.

Fluxo:

Kafka (CDC)  
→ Consumer Python  
→ Arquivos Parquet  
→ Arquivos Parquet (camada intermediária) → Inserção automática no arquivo `analytics.duckdb` (destino analítico final)

---

### 7.1 Instalar Dependências

Na raiz do projeto:

```bash
pip install -r requirements.txt
```

---

### 7.2 Executar o Consumer (Parquet + DuckDB)

```bash
python apps/parquet_consumer/consumer_parquet.py
```

Esse consumer:

- Consome os tópicos:
  - `cdc.public.customers`
  - `cdc.public.orders`
- Salva os dados em arquivos Parquet  
- Insere automaticamente os registros no arquivo:
  - `analytics.duckdb`

---

### 7.3 Gerar Eventos CDC

Executar novamente as mutações no banco fonte:

```bash
docker exec -i postgres_source psql -U cdc_user -d cdc_db \
  -f /docker-entrypoint-initdb.d/03_mutations.sql
```

No terminal do consumer, devem aparecer mensagens confirmando a escrita no Parquet e no DuckDB.

---

### 7.4 Validar no DuckDB (Destino Final)

```bash
cd trabalho-final
python
```

```python
import duckdb

con = duckdb.connect("analytics.duckdb")

print(con.execute("SELECT * FROM customers").fetchdf())
print(con.execute("SELECT * FROM orders").fetchdf())
```

Se os dados forem exibidos corretamente, o segundo destino **DuckDB está validado com sucesso**.

---

📌 Observação:

- No **Postgres (destino 1)** os dados ficam no estado final correto (com upsert e delete).  
- No **DuckDB (destino 2)** os dados são armazenados com foco em análise e histórico.  

---

## Evidências de Execução

As evidências de funcionamento do pipeline estão disponíveis na pasta:

docs/

Incluem:
- Print do Kafka UI com os tópicos CDC
- Print das mensagens CDC (INSERT, UPDATE, DELETE)
- Print das consultas no Postgres Sink
- Print das consultas no DuckDB (analytics.duckdb)

## Requisitos do Trabalho Atendidos

- ✅ Pipeline totalmente reprodutível via Docker Compose  
- ✅ CDC com Debezium  
- ✅ Kafka com tópicos ativos  
- ✅ Captura de INSERT, UPDATE e DELETE  
- ✅ Replicação para pelo menos 2 destinos (**Postgres e DuckDB**)  
- ✅ Evidências via consultas SQL e DuckDB  

---

## Autoria

Projeto desenvolvido como trabalho final da disciplina de Arquitetura de Dados — MBA em Engenharia de Dados, pelos alunos:

Rebeca Dieb Holanda Silva - Matrícula 2519094
Fabio Hemerson Araujo de Souza - Matrícula 2519208