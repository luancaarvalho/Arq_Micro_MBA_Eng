#!/usr/bin/env python3
"""
Consumer Kafka -> MinIO (versão compatível com Python 3.14)
Lê mensagens do tópico CDC e grava arquivos JSON no MinIO
"""

import json
import sys
from datetime import datetime
from confluent_kafka import Consumer, KafkaError
from minio import Minio
from minio.error import S3Error

# Configurações
KAFKA_BOOTSTRAP = 'localhost:9092'
KAFKA_TOPIC = 'cdc.public.clientes'
MINIO_ENDPOINT = 'localhost:9000'
MINIO_ACCESS_KEY = 'minioadmin'
MINIO_SECRET_KEY = 'minioadmin'
MINIO_BUCKET = 'cdc-data'

def setup_minio():
    """Configura MinIO e cria bucket"""
    print("[*] Configurando MinIO...")
    client = Minio(
        MINIO_ENDPOINT,
        access_key=MINIO_ACCESS_KEY,
        secret_key=MINIO_SECRET_KEY,
        secure=False
    )

    # Criar bucket se não existir
    if not client.bucket_exists(MINIO_BUCKET):
        client.make_bucket(MINIO_BUCKET)
        print(f"[OK] Bucket '{MINIO_BUCKET}' criado")
    else:
        print(f"[OK] Bucket '{MINIO_BUCKET}' já existe")

    return client

def setup_kafka():
    """Configura consumer Kafka"""
    print("[*] Configurando Kafka Consumer...")

    import time
    group_id = f'minio-sink-consumer-{int(time.time())}'

    conf = {
        'bootstrap.servers': KAFKA_BOOTSTRAP,
        'group.id': group_id,
        'auto.offset.reset': 'earliest',
        'enable.auto.commit': True
    }

    print(f"[INFO] Group ID: {group_id}")

    consumer = Consumer(conf)
    consumer.subscribe([KAFKA_TOPIC])

    print(f"[OK] Conectado ao topico: {KAFKA_TOPIC}")
    return consumer

def process_message(minio_client, msg):
    """Processa mensagem e grava no MinIO"""
    try:
        # Ignorar mensagens tombstone (DELETE sem payload)
        if msg.value() is None:
            return True

        data = json.loads(msg.value().decode('utf-8'))

        # Extrair dados relevantes
        if 'payload' in data:
            payload = data['payload']
            operation = payload.get('op', 'unknown')

            # Extrair dados do registro
            if operation in ['c', 'r', 'u']:  # create, read, update
                record = payload.get('after', {})
            elif operation == 'd':  # delete
                record = payload.get('before', {})
            else:
                record = {}

            # Criar nome do arquivo com timestamp
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
            record_id = record.get('id', 'unknown')
            filename = f"clientes/{operation}/{timestamp}_{record_id}.json"

            # Preparar dados para salvar
            output = {
                'operation': operation,
                'timestamp': timestamp,
                'source': payload.get('source', {}),
                'data': record
            }

            # Converter para JSON
            json_data = json.dumps(output, indent=2, ensure_ascii=False)
            json_bytes = json_data.encode('utf-8')

            # Upload para MinIO
            from io import BytesIO
            minio_client.put_object(
                MINIO_BUCKET,
                filename,
                BytesIO(json_bytes),
                len(json_bytes),
                content_type='application/json'
            )

            op_names = {
                'c': 'CREATE',
                'r': 'READ',
                'u': 'UPDATE',
                'd': 'DELETE'
            }
            op_name = op_names.get(operation, operation)

            print(f"[OK] Gravado: {filename} | Op: {op_name} | ID: {record_id}")
            return True

    except Exception as e:
        print(f"[ERRO] Erro ao processar mensagem: {e}")
        return False

def main():
    """Função principal"""
    print("=" * 60)
    print("  KAFKA TO MINIO CONSUMER (Python 3.14 Compatible)")
    print("=" * 60)
    print()

    consumer = None
    count = 0

    try:
        # Setup
        minio_client = setup_minio()
        consumer = setup_kafka()

        print()
        print("[*] Consumer iniciado! Aguardando mensagens...")
        print("    (Pressione Ctrl+C para parar)")
        print()

        # Processar mensagens
        while True:
            msg = consumer.poll(timeout=1.0)

            if msg is None:
                continue

            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    continue
                else:
                    print(f"[ERRO] Erro no consumer: {msg.error()}")
                    break

            if process_message(minio_client, msg):
                count += 1
                if count % 10 == 0:
                    print(f"[INFO] Total processado: {count} mensagens")

    except KeyboardInterrupt:
        print()
        print("[*] Consumer parado pelo usuario")
        print(f"[INFO] Total processado: {count} mensagens")
    except Exception as e:
        print(f"[ERRO] Erro fatal: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
    finally:
        if consumer:
            consumer.close()
            print("[OK] Consumer Kafka fechado")

if __name__ == '__main__':
    main()
