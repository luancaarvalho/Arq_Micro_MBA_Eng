# Pipeline CDC com Debezium, Kafka e MinIO

Trabalho final – Arquitetura de Microsserviços (MBA Eng. de Dados)  
Pipeline **reprodutível** de CDC (Change Data Capture) usando:

- **Postgres (fonte com replicação lógica)**
- **Debezium Postgres Connector**
- **Kafka + Schema Registry**
- **Loader em Python (API → Postgres + MinIO)**
- **MinIO (S3 compatível) como segundo destino**

---

## 1. Visão geral da arquitetura

Fluxo de alto nível:

1. **Fonte (Postgres Source)**  
   - Tabela `public.customers` com replicação lógica habilitada.  
   - Carga inicial (`source_init.sql`) + loader que lê uma API real e faz UPSERTs.

2. **Debezium (Kafka Connect)**  
   - Conector `pg-source-customers` captura **INSERT/UPDATE/DELETE** de `customers`.  
   - Eventos são publicados no tópico Kafka: **`source.public.customers`** em JSON.

3. **Kafka**  
   - Cluster local com:
     - `zookeeper`
     - `kafka`
     - `schema-registry`
     - `kafka-connect` (imagem customizada com Debezium + JDBC + S3).

4. **Destinos (≥ 2 destinos exigidos no trabalho)**  
   - **Destino 1 – Kafka**: tópico `source.public.customers` com eventos CDC completos (`before/after`).  
   - **Destino 2 – MinIO**: loader grava **batches JSON** em `cdc-bucket/batches/`.

Resultado:  
**Fonte Postgres → Debezium → Kafka → (consumo + landing em MinIO)**

---

## 2. Estrutura do projeto

```text
trabalho_final/
├─ docker-compose.yml
├─ connect-image/
│  └─ Dockerfile                 # Imagem customizada do Kafka Connect (Debezium + JDBC + S3)
├─ loader-job/
│  ├─ Dockerfile                 # Loader (UV + Python)
│  ├─ bootstrap.sh               # Registra automaticamente os conectores no Kafka Connect
│  └─ run-loader.sh              # Orquestra bootstrap + execução do loader
├─ producer/
│  ├─ api_handler.py             # Cliente para API de origem (csv remoto)
│  └─ loader.py                  # Lê API, faz UPSERT em Postgres e grava batches no MinIO
├─ connectors/
│  ├─ pg-source.json             # Conector Debezium Postgres → Kafka
│  └─ s3-sink.json               # (Opcional / não utilizado no fluxo final)
├─ scripts/
│  ├─ source_init.sql            # Criação da tabela + carga inicial (seed-1, seed-2)
│  └─ source_mutations.sql       # Mutations manuais: UPDATE, INSERT, DELETE
└─ README.md                     # Este arquivo
```

> **Obs.:** O Postgres **Target** e o JDBC Sink foram removidos do fluxo final para simplificar.  
> Os dois destinos usados são **Kafka** e **MinIO** (via loader em Python).

---

## 3. Pré‑requisitos

- Docker e Docker Compose instalados
- `curl` e `jq` instalados localmente (para validar conectores / tópicos)
- Porta disponíveis:
  - `5431` (Postgres source)
  - `9092` / `29092` (Kafka)
  - `8081` (Schema Registry)
  - `8083` (Kafka Connect)
  - `8080` (Kafka UI, se habilitado)
  - `9000` e `9001` (MinIO)

---

## 4. Subindo o ambiente

Na raiz do projeto (`trabalho_final/`):

```bash
docker compose up -d --build
```

Isso irá subir:

- `zookeeper`
- `kafka`
- `schema-registry`
- `kafka-connect` (com plugins Debezium + JDBC + S3)
- `postgres-source` (Debezium Postgres)
- `minio`
- `kafka-ui` (UI opcional)
- `loader-job` (executa **uma vez**: bootstrap + loader)

O container **loader-job**:

1. Aguarda o Kafka Connect ficar pronto.
2. Registra o conector Debezium (`pg-source-customers`).
3. Executa o loader (`producer/loader.py`):
   - Lê dados reais da API.
   - Faz UPSERTs na tabela `customers` do Postgres Source.
   - Envia cada batch como JSON para o MinIO (`cdc-bucket/batches/...`).

---

## 5. Permissão de execução dos scripts

Caso queira rodar scripts manualmente (fora do fluxo Docker), dê permissão de execução:

```bash
chmod +x loader-job/run-loader.sh
chmod +x loader-job/bootstrap.sh
```

Se você tiver scripts `.sh` adicionais (como um `run_mutations.sh`), também:

```bash
chmod +x scripts/run_mutations.sh
```

---

## 6. Scripts SQL da origem (Postgres Source)

Os scripts estão em `scripts/`:

### 6.1. `source_init.sql`

- Cria a tabela `customers`.
- Cria índices.
- Insere duas linhas iniciais (`seed-1` e `seed-2`).

Esse script é montado no container `postgres-source` via `docker-compose.yml`:

```yaml
postgres-source:
  image: debezium/postgres:16
  container_name: postgres-source
  environment:
    POSTGRES_USER: cdc_user
    POSTGRES_PASSWORD: secret
    POSTGRES_DB: source_db
    POSTGRES_INITDB_ARGS: "--data-checksums"
  ports:
    - "5431:5432"
  volumes:
    - ./scripts/source_init.sql:/docker-entrypoint-initdb.d/source_init.sql
```

Ou seja: ao subir o container pela primeira vez, o Postgres já inicia com:

- Tabela `customers`
- Seeds `seed-1` e `seed-2`

### 6.2. `source_mutations.sql`

Script para **demonstrar CDC de UPDATE/INSERT/DELETE**:

- **UPDATE**: altera colunas de `seed-1` (marital, education, emp_var_rate, euribor3m, updated_at).
- **INSERT**: insere um novo cliente `manual-1`.
- **DELETE**: remove o cliente `seed-2`.

Esse script é usado para gerar eventos **`u` (update)** e **`d` (delete)** no Debezium.

---

## 7. Aplicando mutações (./run_mutations)

Depois que o ambiente estiver de pé e o loader já tiver populado a tabela, você deve rodar as mutações para demonstrar o CDC de UPDATE/INSERT/DELETE.

### 7.1. Exemplo de script `scripts/run_mutations.sh`

Um exemplo típico de script (ajuste se necessário no seu projeto):

```bash
#!/usr/bin/env bash
set -e

echo "========================================"
echo "   APLICANDO MUTATIONS NA ORIGEM"
echo "========================================"

docker exec -i postgres-source psql \
  -U cdc_user \
  -d source_db \
  -f /docker-entrypoint-initdb.d/source_mutations.sql

echo "✅ Mutations aplicadas com sucesso!"
```

> **Importante:**  
> No README, o usuário deve ser orientado a:
>
> ```bash
> chmod +x scripts/run_mutations.sh
> ./scripts/run_mutations.sh
> ```

Isso garante a realização de **UPDATE/INSERT/DELETE** na tabela de origem, gerando novos eventos CDC no tópico `source.public.customers`.

---

## 8. Conectores Kafka Connect (Debezium)

Os conectores estão em `connectors/`.

### 8.1. `pg-source.json` – Debezium Postgres Source

Conector principal que captura mudanças da tabela `public.customers`:

- Fonte: `postgres-source:5432`, db `source_db`, user `cdc_user`.
- Tópico de saída: `source.public.customers`.
- Histório de schema em: `schema-changes.customers`.
- Eventos em **JSON** (`JsonConverter`).

O registro desse conector é feito automaticamente pelo `loader-job/bootstrap.sh`:

```bash
echo "🔌 Registrando Debezium Source..."
curl -s -X POST -H "Content-Type: application/json" \
  --data @/app/connectors/pg-source.json \
  http://kafka-connect:8083/connectors || true
```

---

## 9. Validação ponto a ponto

### 9.1. Verificar que o conector está registrado e rodando

```bash
curl -s http://localhost:8083/connectors | jq
```

Saída esperada (exemplo):

```json
["pg-source-customers"]
```

Depois:

```bash
curl -s http://localhost:8083/connectors/pg-source-customers/status | jq
```

Saída esperada (exemplo):

```json
{
  "name": "pg-source-customers",
  "connector": {
    "state": "RUNNING",
    "worker_id": "kafka-connect:8083"
  },
  "tasks": [
    {
      "id": 0,
      "state": "RUNNING",
      "worker_id": "kafka-connect:8083"
    }
  ],
  "type": "source"
}
```

### 9.2. Verificar replication slot no Postgres Source

```bash
docker exec -it postgres-source psql -U cdc_user -d source_db -c "SELECT * FROM pg_replication_slots;"
```

Saída esperada contendo algo como:

```text
 slot_name |  plugin  | ...
-----------+----------+-----
 debezium  | pgoutput | ...
```

### 9.3. Verificar tópicos Kafka

```bash
docker exec -it kafka bash -c \
  "kafka-topics --bootstrap-server kafka:9092 --list"
```

Deve aparecer:

```text
__consumer_offsets
_schemas
connect-configs
connect-offsets
connect-status
source.public.customers
```

### 9.4. Ler eventos CDC do tópico `source.public.customers`

```bash
docker exec -it kafka bash -c \
  "kafka-console-consumer --bootstrap-server kafka:9092 \
   --topic source.public.customers \
   --from-beginning --max-messages 5"
```

Saída esperada (JSON similar a):

```json
{"before":null,"after":{"id":1,"external_id":"seed-1", ...},"op":"r", ...}
{"before":null,"after":{"id":2,"external_id":"seed-2", ...},"op":"r", ...}
{"before":null,"after":{"id":3,...},"op":"c", ...}
...
```

Depois de rodar `./scripts/run_mutations.sh`, novas mensagens devem aparecer com:

- `op = "u"` → atualização (`UPDATE`).
- `op = "d"` → deleção (`DELETE`).

---

## 10. Validando MinIO (segundo destino)

### 10.1. Acessando o MinIO

Abra no navegador:

- **Console MinIO:** `http://localhost:9001`  
  - Usuário: `minioadmin`  
  - Senha: `minioadmin`

Você deve ver:

- Bucket **`cdc-bucket`**
- Dentro dele, a pasta **`batches/`** com arquivos semelhantes a:

```text
batches/batch_1.json
batches/batch_2.json
...
```

Cada arquivo `batch_X.json` contém **um array JSON** com os registros do batch que o loader processou.

---

## 11. Reexecutando o loader (opcional)

Se quiser rodar o loader novamente (por exemplo, para repopular DB ou gravar novos batches no MinIO):

```bash
docker rm -f loader-job
docker compose up loader-job
```

O container `loader-job` roda uma vez e sai (não é um serviço longo).

---

## 12. Checklist do trabalho (como o projeto atende)

- ✅ **Pipeline reprodutível**  
  - `docker-compose.yml` + imagens customizadas (`connect-image`, `loader-job`).

- ✅ **Fonte com replicação lógica (Postgres Source)**  
  - Imagem `debezium/postgres:16`, replicação lógica habilitada.
  - Tabela `customers` criada por `source_init.sql`.

- ✅ **Debezium → Kafka (CDC com INSERT/UPDATE/DELETE)**  
  - Conector `pg-source-customers` publicando no tópico `source.public.customers`.

- ✅ **≥ 2 destinos**  
  - Destino 1: **Kafka** – tópico CDC.  
  - Destino 2: **MinIO** – batches JSON gravados por `producer/loader.py`.

- ✅ **Scripts de carga inicial e mutações**  
  - `scripts/source_init.sql` (criação + seeds).  
  - `scripts/source_mutations.sql` (UPDATE/INSERT/DELETE).

- ✅ **Validação**  
  - Comandos de consulta no Postgres Source.  
  - Comandos `curl` + `kafka-console-consumer` para inspecionar eventos CDC.  
  - Console MinIO para ver arquivos JSON.

---

## 13. Passo a passo resumido para o avaliador

1. Clonar o repositório:
   ```bash
   git clone <URL_DO_REPO>
   cd trabalho_final
   ```

2. Subir tudo:
   ```bash
   docker compose up -d --build
   ```

3. (Opcional) Garantir permissão de execução local:
   ```bash
   chmod +x loader-job/run-loader.sh
   chmod +x loader-job/bootstrap.sh
   chmod +x scripts/run_mutations.sh  # se quiser aplicar mutations via script
   ```

4. Verificar Debezium e tópico Kafka:
   ```bash
   curl -s http://localhost:8083/connectors | jq
   curl -s http://localhost:8083/connectors/pg-source-customers/status | jq
   docker exec -it kafka bash -c "kafka-topics --bootstrap-server kafka:9092 --list"
   ```

5. Rodar mutations na origem:
   ```bash
   ./scripts/run_mutations.sh
   ```

6. Ler eventos CDC (incluindo UPDATE/DELETE):
   ```bash
   docker exec -it kafka bash -c \
     "kafka-console-consumer --bootstrap-server kafka:9092 \
      --topic source.public.customers \
      --from-beginning --max-messages 20"
   ```

7. Abrir MinIO:
   - `http://localhost:9001`
   - Usuário: `minioadmin`
   - Senha: `minioadmin`
   - Ver bucket `cdc-bucket` → pasta `batches/`.

---

Pronto 🎯  
Este README documenta o pipeline CDC fim a fim, mostra como reproduzir o ambiente, como validar CDC no Kafka e como verificar o segundo destino (MinIO).