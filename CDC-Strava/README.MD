# 🏃‍♀️CDC Strava -- Pipeline de Change Data Capture com Kafka, Debezium, Postgres e MinIO

Projeto educacional construído para demonstrar, na prática, o
funcionamento de um pipeline de CDC usando dados fake do Strava.

## 🗂️ Sumário

-   [🎯 Objetivo do Projeto](#-objetivo-do-projeto)
-   [🏗 Arquitetura Geral](#-arquitetura-geral)
-   [📁 Estrutura do Repositório](#-estrutura-do-repositório)
-   [🧰 Tecnologias Utilizadas](#-tecnologias-utilizadas)
-   [🚀 Como Executar o Projeto](#-como-executar-o-projeto)
-   [🧪 Como Testar os Eventos CDC](#-como-testar-os-eventos-cdc)
-   [📦 Conectores Kafka Connect](#-conectores-kafka-connect)
-   [🗄️ Scripts SQL](#%EF%B8%8F-scripts-sql)
-   [📝 Exemplos de Eventos](#-exemplos-de-eventos-cdc)
-   [⚠️ Observações Importantes](#%EF%B8%8F-observações-importantes)
-   [👩‍💻 Autora](#-autora)

------------------------------------------------------------------------

# 🎯 Objetivo do Projeto

Este projeto demonstra um pipeline simples e funcional de CDC (Change
Data Capture) aplicando: 
- Captura de mudanças em tabela Postgres (dados fake do Strava) 
- Publicação de eventos CDC no Kafka 
- Uso de sinks no Kafka Connect: 
- 🐘 Postgres (eventos filtrados) 
- 🪣 MinIO (eventos crus)

------------------------------------------------------------------------

# 🏗 Arquitetura Geral

 ![alt text](image.png)
------------------------------------------------------------------------

# 📁 Estrutura do Repositório

    CDC-Strava/
    ├── bash_exec/
    │   ├── 01-exec_init.sh
    │   ├── 02-exec_debezium.sh
    │   ├── 03-exec_cdc.sh
    │   ├── 04-exec_sink_postgres.sh
    │   ├── 05-exec_sink_s3.sh
    │   └── exec_pipeline.sh
    │
    ├── connectors/
    │   ├── sink-postgres-strava.json
    │   ├── sink-s3-strava.json
    │   └── source-postgres-strava.json
    │
    ├── docs/
    │   ├── prints e diagramas diversos
    │   └── arquitetura_CDC_Strava.png
    │
    ├── scripts/
    │   ├── input_strava_init.sql
    │   └── cdc_create_events_change.sql
    │
    ├── docker-compose.yml
    ├── Dockerfile.connect
    └── README.md

------------------------------------------------------------------------

# 🧰 Tecnologias Utilizadas

  Tecnologia          Função
  ------------------- ----------------------------------------
  **Docker**          Ambientes isolados
  **PostgreSQL**      Fonte de dados fake + destino filtrado
  **Kafka**           Mensageria para eventos CDC
  **Debezium**        Captura de mudanças
  **Kafka Connect**   Execução de conectores
  **MinIO**           Armazenamento S3-like
  **Bash Scripts**    Automação do pipeline

------------------------------------------------------------------------

# 🚀 Como Executar o Projeto

## 1️⃣ Subir o ambiente

    bash bash_exec/01-exec_init.sh

ou:

    docker compose up -d

## 2️⃣ Popular dados fake

    bash bash_exec/03-exec_cdc.sh

## 3️⃣ Criar conector Debezium

    bash bash_exec/02-exec_debezium.sh

## 4️⃣ Criar sinks

    bash bash_exec/04-exec_sink_postgres.sh
    bash bash_exec/05-exec_sink_s3.sh 

------------------------------------------------------------------------

# 🧪 Como Testar os Eventos CDC

### Consumir mensagens no Kafka:

    docker exec -it kafka_cdc_strava kafka-console-consumer   --bootstrap-server localhost:9092   --topic strava.activities   --from-beginning

### Ver arquivos crus no MinIO:

Acessar: http://localhost:9011

------------------------------------------------------------------------

# 📦 Conectores Kafka Connect

## 🔹 source-postgres-strava.json

Monitora tabela Postgres e envia eventos CDC ao Kafka.

## 🔹 sink-postgres-strava.json

Grava eventos filtrados (I/U) no Postgres.

## 🔹 sink-s3-strava.json

Grava eventos crus (I/U/D) no MinIO.

------------------------------------------------------------------------

# 🗄️ Scripts SQL

  --------------------------------------------------------------------------
  Script                           Descrição
  -------------------------------- -----------------------------------------
  `input_strava_init.sql`          Cria & insere dados fake

  `cdc_create_events_change.sql`   Configura estruturas auxiliares para CDC
  --------------------------------------------------------------------------

------------------------------------------------------------------------

# 📝 Exemplos de Eventos CDC

Disponíveis em `docs/`: - INSERT - UPDATE - DELETE

------------------------------------------------------------------------

# ⚠️ Observações Importantes

-   Todos os dados são fake.
-   Projeto totalmente local.
-   Configurações podem variar conforme seu docker-compose.

------------------------------------------------------------------------

# 👩‍💻 Autora

Rayane Correia — Analytics Engineer | Pós-graduação em Engenharia de Dados – UNIFOR