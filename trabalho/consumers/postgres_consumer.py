#!/usr/bin/env python3
"""
Consumer CDC para gravar dados no Postgres de destino.
Processa eventos de INSERT, UPDATE e DELETE.
"""

import os
import json
import logging
from confluent_kafka import Consumer, KafkaError
import psycopg2

# Configuração de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Configurações do Kafka
KAFKA_CONFIG = {
    'bootstrap.servers': os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'kafka:29092'),
    'group.id': 'postgres-consumer-group',
    'auto.offset.reset': 'earliest',
    'enable.auto.commit': False,
}

# Configurações do Postgres
PG_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'postgres-dest'),
    'port': int(os.getenv('POSTGRES_PORT', 5432)),
    'database': os.getenv('POSTGRES_DB', 'destdb'),
    'user': os.getenv('POSTGRES_USER', 'destuser'),
    'password': os.getenv('POSTGRES_PASSWORD', 'destpass'),
}

# Tópicos CDC
TOPICS = [
    'cdc.public.customers',
    'cdc.public.products',
    'cdc.public.orders'
]

class PostgresConsumer:
    def __init__(self):
        """Inicializa o consumer e conexão com Postgres."""
        self.consumer = Consumer(KAFKA_CONFIG)
        self.consumer.subscribe(TOPICS)
        self.pg_conn = None
        self.connect_postgres()
        logger.info("PostgresConsumer inicializado")
        
    def connect_postgres(self):
        """Conecta ao Postgres de destino."""
        try:
            self.pg_conn = psycopg2.connect(**PG_CONFIG)
            self.pg_conn.autocommit = False
            logger.info("Conectado ao Postgres de destino")
        except Exception as e:
            logger.error(f"Erro ao conectar no Postgres: {e}")
            raise
    
    def get_table_name(self, topic):
        """Extrai o nome da tabela do tópico."""
        # tópico formato: cdc.public.customers -> customers
        return topic.split('.')[-1]
    
    def flatten_value(self, value, field_name=None):
        """Converte valores complexos em tipos simples para PostgreSQL."""
        if value is None:
            return None
        elif isinstance(value, dict):
            # Para timestamps ou structs, pegar o valor interno
            if 'value' in value:
                return value['value']
            # Para outros dicts, converter para string
            return str(value)
        elif isinstance(value, list):
            return str(value)
        elif isinstance(value, int) and field_name and ('_at' in field_name or 'date' in field_name or 'timestamp' in field_name):
            # Converter microsegundos Unix para timestamp PostgreSQL
            # Debezium envia timestamps como microsegundos desde epoch
            from datetime import datetime
            return datetime.fromtimestamp(value / 1000000.0)
        else:
            return value
    
    def process_insert(self, table, data):
        """Processa evento de INSERT."""
        try:
            # Extrair campos do payload e converter valores
            fields = list(data.keys())
            values = [self.flatten_value(data[f], f) for f in fields]
            
            # Adicionar metadados CDC
            fields.extend(['cdc_operation', 'cdc_timestamp'])
            values.extend([data.get('__op', 'c'), data.get('__ts_ms', 0)])
            
            # Construir query com nomes de colunas entre aspas duplas (escaped reserved words)
            placeholders = ','.join(['%s'] * len(fields))
            fields_str = ','.join([f'"{f}"' for f in fields])
            
            query = f"""
                INSERT INTO {table} ({fields_str})
                VALUES ({placeholders})
                ON CONFLICT ("{fields[0]}") DO UPDATE SET
                    {','.join([f'"{f}" = EXCLUDED."{f}"' for f in fields[1:]])}
            """
            
            with self.pg_conn.cursor() as cur:
                cur.execute(query, values)
                self.pg_conn.commit()
                logger.info(f"INSERT processado: {table} - {fields[0]}={values[0]}")
                
        except Exception as e:
            self.pg_conn.rollback()
            logger.error(f"Erro no INSERT: {e}")
            raise
    
    def process_update(self, table, data):
        """Processa evento de UPDATE."""
        try:
            # UPDATE é tratado como upsert
            self.process_insert(table, data)
            logger.info(f"UPDATE processado: {table}")
        except Exception as e:
            logger.error(f"Erro no UPDATE: {e}")
            raise
    
    def process_delete(self, table, data):
        """Processa evento de DELETE."""
        try:
            # Identificar chave primária (primeiro campo)
            pk_field = list(data.keys())[0]
            pk_value = self.flatten_value(data[pk_field], pk_field)
            
            query = f'DELETE FROM {table} WHERE "{pk_field}" = %s'
            
            with self.pg_conn.cursor() as cur:
                cur.execute(query, (pk_value,))
                self.pg_conn.commit()
                logger.info(f"DELETE processado: {table} - {pk_field}={pk_value}")
                
        except Exception as e:
            self.pg_conn.rollback()
            logger.error(f"Erro no DELETE: {e}")
            raise
    
    def process_message(self, msg):
        """Processa uma mensagem CDC."""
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
            
            table = self.get_table_name(topic)
            operation = payload.get('__op', 'r')
            
            # Remover campos de metadados Debezium antes de processar
            data = {k: v for k, v in payload.items() if not k.startswith('__')}
            
            # Processar de acordo com a operação
            if operation in ['c', 'r']:  # Create ou Read (snapshot)
                self.process_insert(table, data)
            elif operation == 'u':  # Update
                self.process_update(table, data)
            elif operation == 'd':  # Delete
                self.process_delete(table, data)
            else:
                logger.warning(f"Operação desconhecida: {operation}")
                
        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}")
            raise
    
    def run(self):
        """Loop principal do consumer."""
        logger.info(f"Iniciando consumer para tópicos: {TOPICS}")
        
        try:
            while True:
                msg = self.consumer.poll(timeout=1.0)
                
                if msg is None:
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
        except Exception as e:
            logger.error(f"Erro no consumer: {e}")
            raise
        finally:
            self.consumer.close()
            if self.pg_conn:
                self.pg_conn.close()
            logger.info("Consumer encerrado")

if __name__ == "__main__":
    consumer = PostgresConsumer()
    consumer.run()
