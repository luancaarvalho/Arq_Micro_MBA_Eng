#!/usr/bin/env python3
"""
Stream to Storage Consumer
Consome eventos CDC do Kafka e armazena no MinIO com estrutura por data
Estrutura: /YYYY/MM/DD/HH/operation_timestamp_id.json
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any

from confluent_kafka import Consumer, KafkaError
from minio import Minio
from minio.error import S3Error

# ===================================================================
# CONFIGURAÇÕES
# ===================================================================

CONFIG = {
    'kafka': {
        'bootstrap_servers': os.getenv('KAFKA_BOOTSTRAP', 'localhost:9092'),
        'topic': os.getenv('KAFKA_TOPIC', 'stream.vendas'),
        'group_id': f'storage-consumer-{datetime.now().strftime("%Y%m%d_%H%M%S")}',
        'auto_offset_reset': 'earliest',
        'enable_auto_commit': True,
        'auto_commit_interval_ms': 5000
    },
    'minio': {
        'endpoint': os.getenv('MINIO_ENDPOINT', 'localhost:9000'),
        'access_key': os.getenv('MINIO_ACCESS_KEY', 'storage_admin'),
        'secret_key': os.getenv('MINIO_SECRET_KEY', 'storage_2024_pass'),
        'bucket': os.getenv('MINIO_BUCKET', 'sales-pipeline'),
        'secure': os.getenv('MINIO_SECURE', 'false').lower() == 'true'
    },
    'consumer': {
        'base_path': 'vendas',
        'poll_timeout': 1.0,
        'stats_interval': 25
    }
}

OPERATION_NAMES = {
    'c': 'CREATE',
    'r': 'SNAPSHOT',
    'u': 'UPDATE',
    'd': 'DELETE'
}

# ===================================================================
# CLASSES
# ===================================================================

class StorageManager:
    """Gerenciador de armazenamento MinIO"""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.client = self._initialize_client()
        self._ensure_bucket_exists()

    def _initialize_client(self) -> Minio:
        """Inicializa cliente MinIO"""
        print(f"[INFO] Conectando ao MinIO: {self.config['endpoint']}")
        return Minio(
            self.config['endpoint'],
            access_key=self.config['access_key'],
            secret_key=self.config['secret_key'],
            secure=self.config['secure']
        )

    def _ensure_bucket_exists(self):
        """Garante que o bucket existe"""
        bucket_name = self.config['bucket']
        try:
            if not self.client.bucket_exists(bucket_name):
                self.client.make_bucket(bucket_name)
                print(f"[OK] Bucket '{bucket_name}' criado com sucesso")
            else:
                print(f"[OK] Bucket '{bucket_name}' já existe")
        except S3Error as e:
            print(f"[ERRO] Falha ao verificar/criar bucket: {e}")
            raise

    def store_event(self, event_data: Dict[str, Any], operation: str,
                    record_id: Any, timestamp: datetime) -> bool:
        """
        Armazena evento no MinIO com estrutura hierárquica por data
        Estrutura: vendas/YYYY/MM/DD/HH/operation_timestamp_id.json
        """
        try:
            # Criar path hierárquico baseado na data
            date_path = timestamp.strftime('%Y/%m/%d/%H')
            timestamp_str = timestamp.strftime('%Y%m%d_%H%M%S_%f')[:-3]  # ms precision

            # Nome do arquivo
            filename = f"{operation}_{timestamp_str}_{record_id}.json"

            # Path completo
            object_path = f"{CONFIG['consumer']['base_path']}/{date_path}/{filename}"

            # Serializar dados
            json_data = json.dumps(event_data, indent=2, ensure_ascii=False, default=str)
            json_bytes = json_data.encode('utf-8')

            # Upload para MinIO
            from io import BytesIO
            self.client.put_object(
                self.config['bucket'],
                object_path,
                BytesIO(json_bytes),
                len(json_bytes),
                content_type='application/json',
                metadata={
                    'operation': operation,
                    'record_id': str(record_id),
                    'timestamp': timestamp.isoformat()
                }
            )

            return True, object_path

        except Exception as e:
            print(f"[ERRO] Falha ao armazenar evento: {e}")
            return False, None


class StreamConsumer:
    """Consumer de eventos CDC do Kafka"""

    def __init__(self, kafka_config: Dict[str, Any], storage: StorageManager):
        self.config = kafka_config
        self.storage = storage
        self.consumer = self._initialize_consumer()
        self.stats = {
            'processed': 0,
            'errors': 0,
            'tombstones': 0,
            'by_operation': {'c': 0, 'r': 0, 'u': 0, 'd': 0, 'unknown': 0}
        }

    def _initialize_consumer(self) -> Consumer:
        """Inicializa consumer Kafka"""
        conf = {
            'bootstrap.servers': self.config['bootstrap_servers'],
            'group.id': self.config['group_id'],
            'auto.offset.reset': self.config['auto_offset_reset'],
            'enable.auto.commit': self.config['enable_auto_commit']
        }

        print(f"[INFO] Inicializando Kafka Consumer")
        print(f"       Tópico: {self.config['topic']}")
        print(f"       Group ID: {self.config['group_id']}")

        consumer = Consumer(conf)
        consumer.subscribe([self.config['topic']])

        return consumer

    def process_message(self, msg) -> bool:
        """Processa mensagem individual"""
        try:
            # Ignorar mensagens tombstone (DELETE sem payload)
            if msg.value() is None:
                self.stats['tombstones'] += 1
                return True

            # Parse JSON
            data = json.loads(msg.value().decode('utf-8'))

            # Extrair dados do CDC
            if 'payload' not in data:
                return True  # Mensagem de controle, ignorar

            payload = data['payload']
            operation = payload.get('op', 'unknown')

            # Extrair registro baseado na operação
            if operation in ['c', 'r', 'u']:
                record = payload.get('after', {})
            elif operation == 'd':
                record = payload.get('before', {})
            else:
                record = {}

            if not record:
                return True

            # Informações do evento
            record_id = record.get('id', 'unknown')
            source_info = payload.get('source', {})

            # Timestamp do evento
            event_timestamp = datetime.now()

            # Preparar dados para armazenamento
            event_data = {
                'metadata': {
                    'operation': OPERATION_NAMES.get(operation, operation),
                    'operation_code': operation,
                    'timestamp': event_timestamp.isoformat(),
                    'source': {
                        'connector': source_info.get('connector'),
                        'version': source_info.get('version'),
                        'database': source_info.get('db'),
                        'schema': source_info.get('schema'),
                        'table': source_info.get('table'),
                        'lsn': source_info.get('lsn'),
                        'txId': source_info.get('txId'),
                        'ts_ms': source_info.get('ts_ms')
                    }
                },
                'record': record
            }

            # Se for UPDATE, incluir estado anterior
            if operation == 'u' and 'before' in payload:
                event_data['previous_record'] = payload['before']

            # Armazenar no MinIO
            success, object_path = self.storage.store_event(
                event_data, operation, record_id, event_timestamp
            )

            if success:
                self.stats['processed'] += 1
                self.stats['by_operation'][operation] = \
                    self.stats['by_operation'].get(operation, 0) + 1

                op_name = OPERATION_NAMES.get(operation, operation)
                print(f"[OK] {op_name:10} | ID: {record_id:5} | Path: {object_path}")

                return True
            else:
                self.stats['errors'] += 1
                return False

        except Exception as e:
            print(f"[ERRO] Falha ao processar mensagem: {e}")
            self.stats['errors'] += 1
            return False

    def print_stats(self):
        """Imprime estatísticas"""
        print("\n" + "="*70)
        print("  ESTATÍSTICAS DO CONSUMER")
        print("="*70)
        print(f"  Total Processado:  {self.stats['processed']}")
        print(f"  Erros:             {self.stats['errors']}")
        print(f"  Tombstones:        {self.stats['tombstones']}")
        print("\n  Por Operação:")
        for op_code, count in self.stats['by_operation'].items():
            if count > 0:
                op_name = OPERATION_NAMES.get(op_code, op_code)
                print(f"    {op_name:10}: {count}")
        print("="*70 + "\n")

    def run(self):
        """Loop principal do consumer"""
        print("\n" + "="*70)
        print("  STREAM TO STORAGE CONSUMER")
        print("="*70)
        print("\n[INFO] Consumer iniciado! Aguardando eventos...")
        print("[INFO] Pressione Ctrl+C para parar\n")

        stats_counter = 0

        try:
            while True:
                msg = self.consumer.poll(timeout=CONFIG['consumer']['poll_timeout'])

                if msg is None:
                    continue

                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        continue
                    else:
                        print(f"[ERRO] Erro no consumer: {msg.error()}")
                        break

                self.process_message(msg)

                stats_counter += 1
                if stats_counter >= CONFIG['consumer']['stats_interval']:
                    self.print_stats()
                    stats_counter = 0

        except KeyboardInterrupt:
            print("\n[INFO] Consumer parado pelo usuário")
            self.print_stats()
        except Exception as e:
            print(f"\n[ERRO] Erro fatal: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
        finally:
            self.consumer.close()
            print("[OK] Consumer Kafka fechado")


# ===================================================================
# MAIN
# ===================================================================

def main():
    """Função principal"""
    try:
        # Inicializar componentes
        storage = StorageManager(CONFIG['minio'])
        consumer = StreamConsumer(CONFIG['kafka'], storage)

        # Executar consumer
        consumer.run()

    except Exception as e:
        print(f"[ERRO] Falha na inicialização: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
