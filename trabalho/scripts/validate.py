#!/usr/bin/env python3
"""
Script de validação para verificar dados nos destinos.
"""

import psycopg2
from minio import Minio
import pandas as pd
from io import BytesIO

# Configurações Postgres Destino
PG_DEST_CONFIG = {
    'host': 'localhost',
    'port': 5433,
    'database': 'destdb',
    'user': 'destuser',
    'password': 'destpass',
}

# Configurações MinIO
MINIO_CONFIG = {
    'endpoint': 'localhost:9000',
    'access_key': 'minioadmin',
    'secret_key': 'minioadmin',
    'secure': False,
}

BUCKET_NAME = 'cdc-data'

def validate_postgres():
    """Valida dados no Postgres de destino."""
    print("\n" + "="*60)
    print("VALIDAÇÃO: POSTGRES DESTINO")
    print("="*60)
    
    try:
        conn = psycopg2.connect(**PG_DEST_CONFIG)
        cur = conn.cursor()
        
        # Contar registros por tabela
        tables = ['customers', 'products', 'orders']
        
        for table in tables:
            cur.execute(f"SELECT COUNT(*) FROM {table}")
            count = cur.fetchone()[0]
            print(f"\n✓ Tabela {table}: {count} registros")
            
            # Mostrar alguns registros
            cur.execute(f"SELECT * FROM {table} LIMIT 3")
            rows = cur.fetchall()
            
            if rows:
                cur.execute(f"SELECT column_name FROM information_schema.columns WHERE table_name = '{table}' ORDER BY ordinal_position")
                columns = [col[0] for col in cur.fetchall()]
                
                print(f"  Primeiros registros:")
                for row in rows:
                    print(f"    {dict(zip(columns, row))}")
        
        # Verificar operações CDC
        print("\n--- Estatísticas de Operações CDC ---")
        for table in tables:
            cur.execute(f"SELECT cdc_operation, COUNT(*) FROM {table} GROUP BY cdc_operation")
            ops = cur.fetchall()
            if ops:
                print(f"\n{table}:")
                for op, count in ops:
                    op_name = {'c': 'CREATE', 'u': 'UPDATE', 'd': 'DELETE', 'r': 'READ'}.get(op, op)
                    print(f"  - {op_name}: {count}")
        
        cur.close()
        conn.close()
        print("\n✓ Validação Postgres concluída com sucesso!")
        return True
        
    except Exception as e:
        print(f"\n✗ Erro na validação Postgres: {e}")
        return False

def validate_minio():
    """Valida dados no MinIO."""
    print("\n" + "="*60)
    print("VALIDAÇÃO: MINIO (Object Storage)")
    print("="*60)
    
    try:
        client = Minio(**MINIO_CONFIG)
        
        # Verificar se bucket existe
        if not client.bucket_exists(BUCKET_NAME):
            print(f"✗ Bucket {BUCKET_NAME} não existe!")
            return False
        
        print(f"✓ Bucket {BUCKET_NAME} encontrado")
        
        # Listar objetos
        objects = list(client.list_objects(BUCKET_NAME, recursive=True))
        
        if not objects:
            print("⚠ Nenhum objeto encontrado no bucket")
            return True
        
        print(f"\n✓ Total de arquivos Parquet: {len(objects)}")
        
        # Agrupar por tabela
        tables = {}
        total_size = 0
        
        for obj in objects:
            table = obj.object_name.split('/')[0]
            if table not in tables:
                tables[table] = []
            tables[table].append(obj)
            total_size += obj.size
        
        print(f"✓ Tamanho total: {total_size / 1024:.2f} KB")
        
        print("\n--- Arquivos por Tabela ---")
        for table, objs in tables.items():
            print(f"\n{table}: {len(objs)} arquivo(s)")
            
            # Mostrar últimos arquivos
            for obj in sorted(objs, key=lambda x: x.last_modified, reverse=True)[:3]:
                print(f"  - {obj.object_name}")
                print(f"    Tamanho: {obj.size / 1024:.2f} KB")
                print(f"    Modificado: {obj.last_modified}")
                
                # Ler e mostrar algumas linhas do Parquet
                try:
                    response = client.get_object(BUCKET_NAME, obj.object_name)
                    df = pd.read_parquet(BytesIO(response.read()))
                    print(f"    Registros: {len(df)}")
                    print(f"    Colunas: {list(df.columns)}")
                    response.close()
                    response.release_conn()
                except Exception as e:
                    print(f"    ⚠ Erro ao ler arquivo: {e}")
        
        print("\n✓ Validação MinIO concluída com sucesso!")
        return True
        
    except Exception as e:
        print(f"\n✗ Erro na validação MinIO: {e}")
        return False

def compare_source_and_destinations():
    """Compara contagens entre origem e destinos."""
    print("\n" + "="*60)
    print("COMPARAÇÃO: ORIGEM vs DESTINOS")
    print("="*60)
    
    try:
        # Conectar no banco de origem
        conn_source = psycopg2.connect(
            host='localhost',
            port=5432,
            database='sourcedb',
            user='sourceuser',
            password='sourcepass'
        )
        
        conn_dest = psycopg2.connect(**PG_DEST_CONFIG)
        
        tables = ['customers', 'products', 'orders']
        
        print("\n{:<15} {:<15} {:<15} {:<15}".format("Tabela", "Origem", "Destino PG", "Status"))
        print("-" * 60)
        
        for table in tables:
            # Contar na origem
            cur_source = conn_source.cursor()
            cur_source.execute(f"SELECT COUNT(*) FROM {table}")
            count_source = cur_source.fetchone()[0]
            cur_source.close()
            
            # Contar no destino
            cur_dest = conn_dest.cursor()
            cur_dest.execute(f"SELECT COUNT(*) FROM {table}")
            count_dest = cur_dest.fetchone()[0]
            cur_dest.close()
            
            status = "✓ OK" if count_source == count_dest else "⚠ DIFF"
            
            print("{:<15} {:<15} {:<15} {:<15}".format(
                table, count_source, count_dest, status
            ))
        
        conn_source.close()
        conn_dest.close()
        
        print("\n✓ Comparação concluída!")
        return True
        
    except Exception as e:
        print(f"\n✗ Erro na comparação: {e}")
        return False

def main():
    """Função principal de validação."""
    print("\n" + "="*60)
    print("PIPELINE CDC - VALIDAÇÃO COMPLETA")
    print("="*60)
    
    results = []
    
    # Validar Postgres
    results.append(("Postgres Destino", validate_postgres()))
    
    # Validar MinIO
    results.append(("MinIO", validate_minio()))
    
    # Comparar origem e destinos
    results.append(("Comparação", compare_source_and_destinations()))
    
    # Resumo
    print("\n" + "="*60)
    print("RESUMO DA VALIDAÇÃO")
    print("="*60)
    
    for name, success in results:
        status = "✓ SUCESSO" if success else "✗ FALHA"
        print(f"{name}: {status}")
    
    all_success = all(r[1] for r in results)
    
    if all_success:
        print("\n✓✓✓ TODAS AS VALIDAÇÕES PASSARAM! ✓✓✓")
    else:
        print("\n✗✗✗ ALGUMAS VALIDAÇÕES FALHARAM ✗✗✗")
    
    return 0 if all_success else 1

if __name__ == "__main__":
    exit(main())
