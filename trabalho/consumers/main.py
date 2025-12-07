#!/usr/bin/env python3
"""
Script principal que inicia o consumer apropriado baseado na variável de ambiente.
"""

import os
import sys
import time

# Aguardar um pouco para garantir que Debezium criou os tópicos
time.sleep(10)

CONSUMER_TYPE = os.getenv('CONSUMER_TYPE', 'postgres')

if CONSUMER_TYPE == 'postgres':
    from postgres_consumer import PostgresConsumer
    consumer = PostgresConsumer()
    consumer.run()
elif CONSUMER_TYPE == 'minio':
    from minio_consumer import MinIOConsumer
    consumer = MinIOConsumer()
    consumer.run()
else:
    print(f"Tipo de consumer inválido: {CONSUMER_TYPE}")
    sys.exit(1)
