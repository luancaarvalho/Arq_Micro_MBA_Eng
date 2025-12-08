#!/usr/bin/env python3
"""
Consumer CDC para gravar dados no MinIO em formato Parquet.
Agrupa eventos por tabela e faz flush periódico.
"""

import os
import json
import logging
from datetime import datetime
from confluent_kafka import Consumer, KafkaError
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from minio import Minio
from minio.error import S3Error
from io import BytesIO

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configurações do Kafka
KAFKA_CONFIG = {
    'bootstrap.servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092'),
    'group.id': 'minio-consumer-group',
    'auto.offset.reset': 'earliest',
    'enable.auto.commit': False,
}

# Configurações do MinIO
MINIO_CONFIG = {
    'endpoint': os.getenv('MINIO_ENDPOINT', 'minio:9000'),
    'access_key': os.getenv('MINIO_ACCESS_KEY', 'minioadmin'),
    'secret_key': os.getenv('MINIO_SECRET_KEY', 'minioadmin'),
    'secure': False,
}

BUCKET_NAME = os.getenv('MINIO_BUCKET', 'cdc-data')

# Tópicos CDC
TOPICS = [
    'cdc.public.customers',
    'cdc.public.products',
    'cdc.public.orders'
]

# Buffer para acumular eventos antes de gravar
FLUSH_INTERVAL = 100  # Gravar a cada N mensagens
FLUSH_TIME = 60  # ou a cada N segundos

class MinIOConsumer:
    def __init__(self):
        """Inicializa o consumer e cliente MinIO."""
        self.consumer = Consumer(KAFKA_CONFIG)
        self.consumer.subscribe(TOPICS)
        self.minio_client = None
        self.buffers = {topic: [] for topic in TOPICS}
        self.message_counts = {topic: 0 for topic in TOPICS}
        self.last_flush = datetime.now()
        self.connect_minio()
        logger.info("MinIOConsumer inicializado")
        
    def connect_minio(self):
        """Conecta ao MinIO e cria bucket se não existir."""
        try:
            self.minio_client = Minio(**MINIO_CONFIG)
            
            # Criar bucket se não existir
            if not self.minio_client.bucket_exists(BUCKET_NAME):
                self.minio_client.make_bucket(BUCKET_NAME)
                logger.info(f"Bucket {BUCKET_NAME} criado")
            else:
                logger.info(f"Bucket {BUCKET_NAME} já existe")
                
        except S3Error as e:
            logger.error(f"Erro ao conectar no MinIO: {e}")
            raise
    
    def get_table_name(self, topic):
        """Extrai o nome da tabela do tópico."""
        return topic.split('.')[-1]
    
    def process_message(self, msg):
        """Adiciona mensagem ao buffer."""
        try:
            topic = msg.topic()
            value_bytes = msg.value()
            
            if value_bytes is None:
                logger.warning(f"Mensagem tombstone recebida no tópico {topic}")
                return
            
            # Parse JSON - Debezium envia {schema: {...}, payload: {...}}
            message = json.loads(value_bytes.decode('utf-8'))
            
            # Extrair payload (onde estão os dados reais)
            payload = message.get('payload', message)
            
            # Adicionar ao buffer
            self.buffers[topic].append(payload)
            self.message_counts[topic] += 1
            
            # Verificar se deve fazer flush
            if (self.message_counts[topic] >= FLUSH_INTERVAL or 
                (datetime.now() - self.last_flush).seconds >= FLUSH_TIME):
                self.flush_buffer(topic)
                
        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}")
            raise
    
    def flush_buffer(self, topic):
        """Grava buffer no MinIO em formato Parquet."""
        if not self.buffers[topic]:
            return
        
        try:
            table = self.get_table_name(topic)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            
            # Converter para DataFrame
            df = pd.DataFrame(self.buffers[topic])
            
            # Criar arquivo Parquet em memória
            buffer = BytesIO()
            df.to_parquet(buffer, engine='pyarrow', compression='snappy', index=False)
            buffer.seek(0)
            
            # Upload para MinIO
            object_name = f"{table}/year={datetime.now().year}/month={datetime.now().month:02d}/day={datetime.now().day:02d}/{table}_{timestamp}.parquet"
            
            self.minio_client.put_object(
                bucket_name=BUCKET_NAME,
                object_name=object_name,
                data=buffer,
                length=buffer.getbuffer().nbytes,
                content_type='application/octet-stream'
            )
            
            logger.info(f"✓ Gravado {len(self.buffers[topic])} registros: {object_name}")
            
            # Limpar buffer
            self.buffers[topic] = []
            self.message_counts[topic] = 0
            self.last_flush = datetime.now()
            
        except Exception as e:
            logger.error(f"Erro ao gravar no MinIO: {e}")
            raise
    
    def flush_all_buffers(self):
        """Grava todos os buffers."""
        for topic in TOPICS:
            if self.buffers[topic]:
                self.flush_buffer(topic)
    
    def run(self):
        """Loop principal do consumer."""
        logger.info(f"Iniciando consumer para tópicos: {TOPICS}")
        
        try:
            while True:
                msg = self.consumer.poll(timeout=1.0)
                
                if msg is None:
                    # Flush periódico quando não há mensagens
                    if (datetime.now() - self.last_flush).seconds >= FLUSH_TIME:
                        self.flush_all_buffers()
                    continue
                
                if msg.error():
                    if msg.error().code() == KafkaError._PARTITION_EOF:
                        logger.debug(f"Fim da partição: {msg.topic()} [{msg.partition()}]")
                    else:
                        logger.error(f"Erro no consumer: {msg.error()}")
                    continue
                
                # Processar mensagem
                self.process_message(msg)
                
                # Commit do offset
                self.consumer.commit(asynchronous=False)
                
        except KeyboardInterrupt:
            logger.info("Consumer interrompido pelo usuário")
            self.flush_all_buffers()
        except Exception as e:
            logger.error(f"Erro no consumer: {e}")
            raise
        finally:
            self.flush_all_buffers()
            self.consumer.close()
            logger.info("Consumer encerrado")

if __name__ == "__main__":
    consumer = MinIOConsumer()
    consumer.run()
