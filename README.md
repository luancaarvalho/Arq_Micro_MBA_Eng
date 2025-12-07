# Projeto de Pipeline de Dados: Captura de Mudança (CDC) para Data Lake e DW

Este projeto tenta implementar uma pipeline de dados em tempo real utilizando **Change Data Capture (CDC)** com Debezium e Apache Kafka Connect. O objetivo é replicar dados de uma base de dados transacional (PostgreSQL Source) para dois destinos distintos: um Data Lake (MinIO/S3) e um Data Warehouse de Replicação (PostgreSQL Destino).

## Arquitetura do Projeto

A arquitetura utiliza o Docker Compose para orquestrar os componentes de dados, permitindo que os eventos vão do PostgreSQL de origem para o Kafka e, depois sejam distribuídos para o PostgreSQL de destino e para o MinIO.


| Componente | Função |
| :--- | :--- |
| **PostgreSQL Source** | Banco de dados transacional de origem (dados de produtos). |
| **Kafka / Zookeeper** | Message broker central para transporte de eventos. |
| **Kafka Connect** | Framework para orquestrar os conectores. |
| **PostgreSQL Destino** | Banco de dados de destino para replicação de dados (DW). |
| **MinIO** | Servidor de armazenamento de objetos compatível com S3 (Data Lake). |

---

## Status e Detalhes dos Conectores

Três conectores foram configurados no Kafka Connect: um Source (Origem) e dois Sinks (Destino).

### 1. Source Connector (PostgreSQL para Kafka)

* **Nome:** `nike-products-source`
* **Conector:** `io.debezium.connector.postgresql.PostgresConnector`
* **Função:** Captura alterações na tabela `nike.public.nike_products`.

### 2. Sink Connector: Data Warehouse (Kafka para PostgreSQL Destino)

* **Nome:** `postgres-sink`
* **Conector:** `io.debezium.connector.jdbc.JdbcSinkConnector`
* **Configuração Chave:** Utiliza SMT (`ExtractNewRecordState`) para limpar o formato Debezium e insere/atualiza (`upsert`) no PostgreSQL de destino.

### 3. Sink Connector: Data Lake (Kafka para MinIO/S3)

* **Nome:** `minio-s3-sink`
* **Conector:** `io.confluent.connect.s3.S3SinkConnector`
* **Função:** Persiste eventos JSON no bucket `datalake` do MinIO.
* **Status:** **Não consegui implementar por conta de um erro que não consegui resolver**

---

## Falha na pipeline

### O Problema: Loop de Redirecionamento 301

Quando o kafla mandava uma solicitação para o MinIO, ele respondia com um **código de status 301 (Redirecionamento)**.

**Erro detalhado**
> `Error: The bucket you are attempting to access must be addressed using the specified endpoint. (Service: S3, Status Code: 301)`

### Esforços Técnicos Realizados

Tentei aplicar essas soluções, porém não consegui resolver o problema de incompatiilidade:
* Configuração do `s3.path.style.access: true` no conector.
* Configuração do `s3.addressing.style: path` no conector.
* Uso do **IP fixo** do container MinIO (`172.18.0.4`) no `s3.endpoint`.
* Configuração da variável de ambiente `MINIO_SERVER_URL` no Docker Compose.
