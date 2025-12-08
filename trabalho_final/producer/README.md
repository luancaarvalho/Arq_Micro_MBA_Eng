# Producer / Loader – API → Postgres Source

Este diretório contém o código responsável por consumir uma API externa
(`banking.csv`) e popular/atualizar a tabela `customers` no banco `source_db`
(Postgres source).

## Arquivos

- `api_handler.py`  
  Cliente HTTP simples que faz streaming do CSV da API.

- `loader.py`  
  Script que:
  - lê o CSV linha a linha;
  - faz o parsing baseado no schema real;
  - gera um `external_id` determinístico (hash SHA-256 da linha);
  - insere/atualiza registros na tabela `customers` via UPSERT.

## Pré-requisitos

- Containers do projeto rodando:

```bash
docker compose up -d
