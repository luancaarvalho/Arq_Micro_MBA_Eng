import json
from pathlib import Path

from confluent_kafka import Consumer
import pandas as pd
import duckdb

PARQUET_DIR = Path("parquet-data")
PARQUET_DIR.mkdir(exist_ok=True)

KAFKA_BOOTSTRAP = "localhost:9092"
TOPICS = ["cdc.public.customers", "cdc.public.orders"]

# conecta em um arquivo DuckDB
con = duckdb.connect("analytics.duckdb")


def build_consumer():
    conf = {
        "bootstrap.servers": KAFKA_BOOTSTRAP,
        "group.id": "parquet-duckdb-consumer",
        "auto.offset.reset": "earliest",
    }
    return Consumer(conf)


def upsert_duckdb(table_name: str, row: dict):
    df_new = pd.DataFrame([row])

    # registra o DF como uma tabela temporária
    con.register("batch", df_new)

    # cria a tabela se ainda não existir (schema baseado no primeiro batch)
    con.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {table_name} AS
        SELECT * FROM batch LIMIT 0
        """
    )

    # aqui estou fazendo append simples (não upsert real)
    # para o trabalho, é suficiente mostrar que os eventos chegam
    con.execute(f"INSERT INTO {table_name} SELECT * FROM batch")


def process_record(topic, value):
    if value is None:
        return

    payload = json.loads(value)
    # Debezium: o registro vem em payload.payload.after
    after = payload.get("payload", {}).get("after")
    op = payload.get("payload", {}).get("op")

    # deletes vêm com after = null
    if after is None:
        # se quisesse tratar DELETE de verdade no DuckDB, daria pra ler o 'before' ou key
        print(f"[{topic}] evento de DELETE ignorado no DuckDB (mantido correto no Postgres sink)")
        return

    row = dict(after)
    table_name = topic.split(".")[-1]  # customers / orders

    # -------- Parquet --------
    parquet_path = PARQUET_DIR / f"{table_name}.parquet"
    df_new = pd.DataFrame([row])

    if parquet_path.exists():
        df_old = pd.read_parquet(parquet_path)
        df_all = pd.concat([df_old, df_new], ignore_index=True)
    else:
        df_all = df_new

    df_all.to_parquet(parquet_path, index=False)
    print(f"[{topic}] escrevi 1 linha em {parquet_path}")

    # -------- DuckDB --------
    upsert_duckdb(table_name, row)
    print(f"[{topic}] linha gravada na tabela {table_name} em analytics.duckdb (op={op})")


def main():
    consumer = build_consumer()
    consumer.subscribe(TOPICS)
    print("Consumindo Kafka e gravando em Parquet + DuckDB... CTRL+C pra sair")

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                print(f"Erro: {msg.error()}")
                continue
            process_record(msg.topic(), msg.value().decode("utf-8"))
    except KeyboardInterrupt:
        print("Encerrando consumer...")
    finally:
        consumer.close()
        con.close()


if __name__ == "__main__":
    main()