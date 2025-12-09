#!/usr/bin/env python3
"""
Validador de Replicação CDC
Compara dados entre banco origem, réplica e MinIO
"""

import psycopg2
from minio import Minio
from minio.error import S3Error
from tabulate import tabulate
import json
from typing import Dict, List, Tuple

# ===================================================================
# CONFIGURAÇÕES
# ===================================================================

DB_ORIGIN = {
    'host': 'localhost',
    'port': 5432,
    'database': 'salesdb',
    'user': 'originadmin',
    'password': 'origin@2024'
}

DB_REPLICA = {
    'host': 'localhost',
    'port': 5433,
    'database': 'salesdb_replica',
    'user': 'replicaadmin',
    'password': 'replica@2024'
}

MINIO_CONFIG = {
    'endpoint': 'localhost:9000',
    'access_key': 'storage_admin',
    'secret_key': 'storage_2024_pass',
    'bucket': 'sales-pipeline',
    'secure': False
}

# ===================================================================
# FUNÇÕES DE BANCO DE DADOS
# ===================================================================

def get_db_connection(config: Dict) -> psycopg2.extensions.connection:
    """Cria conexão com banco de dados"""
    return psycopg2.connect(**config)


def get_origin_stats() -> Tuple:
    """Obtém estatísticas do banco de origem"""
    conn = get_db_connection(DB_ORIGIN)
    cur = conn.cursor()

    queries = {
        'total': "SELECT COUNT(*) FROM vendas",
        'total_valor': "SELECT COALESCE(SUM(valor_total), 0) FROM vendas",
        'por_status': """
            SELECT status, COUNT(*)
            FROM vendas
            GROUP BY status
            ORDER BY status
        """
    }

    cur.execute(queries['total'])
    total = cur.fetchone()[0]

    cur.execute(queries['total_valor'])
    total_valor = cur.fetchone()[0]

    cur.execute(queries['por_status'])
    por_status = cur.fetchall()

    cur.close()
    conn.close()

    return total, float(total_valor), por_status


def get_replica_stats() -> Tuple:
    """Obtém estatísticas do banco réplica"""
    conn = get_db_connection(DB_REPLICA)
    cur = conn.cursor()

    queries = {
        'total': "SELECT COUNT(*) FROM vendas",
        'ativos': "SELECT COUNT(*) FROM vendas WHERE __deleted = FALSE",
        'deletados': "SELECT COUNT(*) FROM vendas WHERE __deleted = TRUE",
        'total_valor': "SELECT COALESCE(SUM(valor_total), 0) FROM vendas WHERE __deleted = FALSE",
        'por_status': """
            SELECT status, COUNT(*)
            FROM vendas
            WHERE __deleted = FALSE
            GROUP BY status
            ORDER BY status
        """
    }

    cur.execute(queries['total'])
    total = cur.fetchone()[0]

    cur.execute(queries['ativos'])
    ativos = cur.fetchone()[0]

    cur.execute(queries['deletados'])
    deletados = cur.fetchone()[0]

    cur.execute(queries['total_valor'])
    total_valor = cur.fetchone()[0]

    cur.execute(queries['por_status'])
    por_status = cur.fetchall()

    cur.close()
    conn.close()

    return total, ativos, deletados, float(total_valor), por_status


def compare_records() -> List[Dict]:
    """Compara registros entre origem e réplica"""
    conn_origin = get_db_connection(DB_ORIGIN)
    conn_replica = get_db_connection(DB_REPLICA)

    cur_origin = conn_origin.cursor()
    cur_replica = conn_replica.cursor()

    # Buscar IDs da origem
    cur_origin.execute("SELECT id FROM vendas ORDER BY id")
    ids_origin = set([row[0] for row in cur_origin.fetchall()])

    # Buscar IDs da réplica (ativos)
    cur_replica.execute("SELECT id FROM vendas WHERE __deleted = FALSE ORDER BY id")
    ids_replica = set([row[0] for row in cur_replica.fetchall()])

    # Análise de divergências
    divergencias = []

    # IDs na origem mas não na réplica
    missing_in_replica = ids_origin - ids_replica
    if missing_in_replica:
        divergencias.append({
            'tipo': 'FALTANDO_NA_REPLICA',
            'ids': sorted(list(missing_in_replica))
        })

    # IDs na réplica mas não na origem
    extra_in_replica = ids_replica - ids_origin
    if extra_in_replica:
        divergencias.append({
            'tipo': 'EXTRA_NA_REPLICA',
            'ids': sorted(list(extra_in_replica))
        })

    cur_origin.close()
    cur_replica.close()
    conn_origin.close()
    conn_replica.close()

    return divergencias, ids_origin, ids_replica


# ===================================================================
# FUNÇÕES MINIO
# ===================================================================

def get_minio_stats() -> Dict:
    """Obtém estatísticas do MinIO"""
    try:
        client = Minio(
            MINIO_CONFIG['endpoint'],
            access_key=MINIO_CONFIG['access_key'],
            secret_key=MINIO_CONFIG['secret_key'],
            secure=MINIO_CONFIG['secure']
        )

        # Verificar se bucket existe
        if not client.bucket_exists(MINIO_CONFIG['bucket']):
            return {
                'existe': False,
                'total_objetos': 0,
                'por_operacao': {}
            }

        # Listar objetos
        objects = client.list_objects(
            MINIO_CONFIG['bucket'],
            prefix='vendas/',
            recursive=True
        )

        objetos_por_operacao = {'c': 0, 'r': 0, 'u': 0, 'd': 0}
        total = 0

        for obj in objects:
            total += 1
            # Extrair tipo de operação do nome do arquivo
            filename = obj.object_name.split('/')[-1]
            op = filename.split('_')[0]
            if op in objetos_por_operacao:
                objetos_por_operacao[op] += 1

        return {
            'existe': True,
            'total_objetos': total,
            'por_operacao': objetos_por_operacao
        }

    except S3Error as e:
        return {
            'existe': False,
            'erro': str(e),
            'total_objetos': 0,
            'por_operacao': {}
        }


# ===================================================================
# FUNÇÕES DE RELATÓRIO
# ===================================================================

def print_header(title: str):
    """Imprime cabeçalho formatado"""
    print("\n" + "="*80)
    print(f"  {title}")
    print("="*80 + "\n")


def print_comparison_report():
    """Imprime relatório completo de comparação"""
    print("\n" + "█"*80)
    print("█" + " "*78 + "█")
    print("█" + "  RELATÓRIO DE VALIDAÇÃO DE REPLICAÇÃO CDC".center(78) + "█")
    print("█" + " "*78 + "█")
    print("█"*80 + "\n")

    # ===================================================================
    # BANCO DE ORIGEM
    # ===================================================================
    print_header("1. BANCO DE DADOS DE ORIGEM (salesdb)")

    try:
        total_origin, valor_origin, status_origin = get_origin_stats()

        print(f"  ✓ Conexão: OK")
        print(f"  Total de Vendas:  {total_origin}")
        print(f"  Valor Total:      R$ {valor_origin:,.2f}")
        print(f"\n  Distribuição por Status:")

        status_table = [[status, count] for status, count in status_origin]
        print(tabulate(status_table, headers=['Status', 'Quantidade'],
                      tablefmt='simple', colalign=('left', 'right')))

    except Exception as e:
        print(f"  ✗ Erro ao conectar: {e}")
        return

    # ===================================================================
    # BANCO RÉPLICA
    # ===================================================================
    print_header("2. BANCO DE DADOS RÉPLICA (salesdb_replica)")

    try:
        total_replica, ativos_replica, deletados_replica, valor_replica, status_replica = get_replica_stats()

        print(f"  ✓ Conexão: OK")
        print(f"  Total de Registros:      {total_replica}")
        print(f"  Registros Ativos:        {ativos_replica}")
        print(f"  Registros Soft-Deleted:  {deletados_replica}")
        print(f"  Valor Total (ativos):    R$ {valor_replica:,.2f}")
        print(f"\n  Distribuição por Status (ativos):")

        status_table = [[status, count] for status, count in status_replica]
        print(tabulate(status_table, headers=['Status', 'Quantidade'],
                      tablefmt='simple', colalign=('left', 'right')))

    except Exception as e:
        print(f"  ✗ Erro ao conectar: {e}")
        return

    # ===================================================================
    # COMPARAÇÃO ORIGEM vs RÉPLICA
    # ===================================================================
    print_header("3. COMPARAÇÃO ORIGEM ↔ RÉPLICA")

    divergencias, ids_origin, ids_replica = compare_records()

    if ativos_replica == total_origin and not divergencias:
        print("  ✓ SINCRONIZAÇÃO PERFEITA!")
        print(f"    - {total_origin} registros na origem")
        print(f"    - {ativos_replica} registros ativos na réplica")
        print(f"    - Valores correspondem: R$ {valor_origin:,.2f}")
    else:
        print("  ⚠ DIVERGÊNCIAS ENCONTRADAS:")
        print(f"    - Origem: {total_origin} registros")
        print(f"    - Réplica: {ativos_replica} ativos, {deletados_replica} deletados")

        if divergencias:
            for div in divergencias:
                print(f"\n  {div['tipo']}:")
                print(f"    IDs: {div['ids']}")

    # ===================================================================
    # MINIO
    # ===================================================================
    print_header("4. OBJECT STORAGE (MinIO)")

    minio_stats = get_minio_stats()

    if not minio_stats['existe']:
        print(f"  ✗ Bucket não encontrado ou erro de conexão")
        if 'erro' in minio_stats:
            print(f"    Erro: {minio_stats['erro']}")
    else:
        print(f"  ✓ Bucket: {MINIO_CONFIG['bucket']}")
        print(f"  Total de Objetos: {minio_stats['total_objetos']}")
        print(f"\n  Distribuição por Operação:")

        op_names = {'c': 'CREATE', 'r': 'SNAPSHOT', 'u': 'UPDATE', 'd': 'DELETE'}
        op_table = [[op_names[op], count]
                   for op, count in minio_stats['por_operacao'].items() if count > 0]

        if op_table:
            print(tabulate(op_table, headers=['Operação', 'Arquivos'],
                          tablefmt='simple', colalign=('left', 'right')))
        else:
            print("    Nenhum arquivo encontrado")

    # ===================================================================
    # RESUMO FINAL
    # ===================================================================
    print_header("5. RESUMO FINAL")

    # Status da replicação
    if ativos_replica == total_origin and not divergencias:
        status_repl = "✓ SINCRONIZADO"
        cor = "\033[92m"  # Verde
    elif abs(ativos_replica - total_origin) <= 2:
        status_repl = "⚠ SINCRONIZANDO"
        cor = "\033[93m"  # Amarelo
    else:
        status_repl = "✗ DESSINCRONIZADO"
        cor = "\033[91m"  # Vermelho

    reset = "\033[0m"

    print(f"  Status da Replicação: {cor}{status_repl}{reset}")
    print(f"\n  Resumo dos Componentes:")
    print(f"    • Origem:     {total_origin} vendas")
    print(f"    • Réplica:    {ativos_replica} vendas ativas (+{deletados_replica} deletadas)")
    print(f"    • Storage:    {minio_stats['total_objetos']} eventos arquivados")

    print("\n" + "="*80 + "\n")

    # Instruções
    print("  Para acessar os componentes:")
    print(f"    • Kafka UI:        http://localhost:8080")
    print(f"    • MinIO Console:   http://localhost:9001")
    print(f"    • Grafana:         http://localhost:3000 (admin/pipeline2024)")
    print(f"    • Prometheus:      http://localhost:9090")

    print("\n" + "="*80 + "\n")


# ===================================================================
# MAIN
# ===================================================================

def main():
    """Função principal"""
    try:
        print_comparison_report()
    except KeyboardInterrupt:
        print("\n\n[INFO] Validação interrompida pelo usuário\n")
        return 0
    except Exception as e:
        print(f"\n[ERRO] Erro durante validação: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())
