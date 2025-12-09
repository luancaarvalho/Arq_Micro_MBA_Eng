#!/usr/bin/env python3
"""
Simulador de Operações de Vendas
Executa INSERTs, UPDATEs e DELETEs no banco de origem para testar CDC
"""

import psycopg2
import time
import random
from datetime import datetime
from typing import List, Tuple

# ===================================================================
# CONFIGURAÇÕES
# ===================================================================

DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'salesdb',
    'user': 'originadmin',
    'password': 'origin@2024'
}

# ===================================================================
# DADOS PARA SIMULAÇÃO
# ===================================================================

PRODUTOS = [
    ('Notebook Lenovo ThinkPad', 4599.90),
    ('Mouse Razer DeathAdder', 279.90),
    ('Teclado Corsair K95 RGB', 899.00),
    ('Monitor Samsung 32" Curved', 2299.00),
    ('Webcam Razer Kiyo Pro', 899.90),
    ('Headset SteelSeries Arctis', 649.90),
    ('SSD Kingston 2TB NVMe', 899.90),
    ('Cadeira Herman Miller', 6599.00),
    ('Impressora Epson EcoTank', 1799.00),
    ('Roteador Asus AX6000', 1299.90),
    ('Switch Cisco 24 Portas', 2499.00),
    ('Tablet Samsung Galaxy Tab', 1899.00),
    ('Smartwatch Apple Watch', 3299.00),
    ('Drone DJI Mini 3', 3599.00),
    ('Câmera Sony Alpha', 8999.00)
]

VENDEDORES = [
    'Carlos Mendes',
    'Ana Paula Silva',
    'Roberto Santos',
    'Fernanda Costa',
    'Juliana Almeida',
    'Marcos Oliveira',
    'Patricia Lima',
    'Rafael Souza'
]

CLIENTES = [
    'TechCorp Solutions',
    'Digital Innovations Ltda',
    'Smart Business Group',
    'Future Systems Inc',
    'Global Tech Partners',
    'Innovation Hub Brasil',
    'Premium Office Store',
    'Enterprise Solutions Co',
    'Modern Workspace Ltd',
    'Tech Supply Chain'
]

REGIOES = ['Sudeste', 'Sul', 'Nordeste', 'Centro-Oeste', 'Norte']

STATUS_OPTIONS = ['PENDENTE', 'PROCESSANDO', 'CONCLUIDA', 'CANCELADA']

# ===================================================================
# FUNÇÕES
# ===================================================================

def get_connection():
    """Cria conexão com o banco de dados"""
    return psycopg2.connect(**DB_CONFIG)


def execute_query(query: str, params: Tuple = None, fetch: bool = False):
    """Executa query no banco"""
    conn = get_connection()
    cur = conn.cursor()
    try:
        cur.execute(query, params)
        if fetch:
            result = cur.fetchall()
        else:
            result = None
        conn.commit()
        return result
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        cur.close()
        conn.close()


def gerar_codigo_venda() -> str:
    """Gera código único de venda"""
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    random_num = random.randint(1000, 9999)
    return f"VND-{timestamp}-{random_num}"


def insert_vendas(quantidade: int = 5):
    """Insere novas vendas"""
    print(f"\n{'='*70}")
    print(f"  INSERINDO {quantidade} NOVAS VENDAS")
    print(f"{'='*70}\n")

    for i in range(quantidade):
        produto, preco = random.choice(PRODUTOS)
        qtd = random.randint(1, 10)
        vendedor = random.choice(VENDEDORES)
        cliente = random.choice(CLIENTES)
        regiao = random.choice(REGIOES)
        status = random.choice(['PENDENTE', 'PROCESSANDO'])

        codigo = gerar_codigo_venda()

        query = """
        INSERT INTO vendas (codigo_venda, produto, quantidade, preco_unitario,
                           vendedor, cliente, regiao, status)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id, codigo_venda, produto, valor_total
        """

        result = execute_query(
            query,
            (codigo, produto, qtd, preco, vendedor, cliente, regiao, status),
            fetch=True
        )

        venda_id, codigo, prod, total = result[0]
        print(f"[INSERT] ID: {venda_id:5} | {codigo} | {prod[:40]:40} | R$ {total:10.2f}")

        time.sleep(0.5)  # Delay para não sobrecarregar

    print(f"\n[OK] {quantidade} vendas inseridas com sucesso!\n")


def update_vendas(quantidade: int = 3):
    """Atualiza vendas existentes"""
    print(f"\n{'='*70}")
    print(f"  ATUALIZANDO {quantidade} VENDAS")
    print(f"{'='*70}\n")

    # Buscar vendas para atualizar
    query = """
    SELECT id, codigo_venda, produto, status
    FROM vendas
    WHERE status != 'CANCELADA'
    ORDER BY RANDOM()
    LIMIT %s
    """
    vendas = execute_query(query, (quantidade,), fetch=True)

    if not vendas:
        print("[AVISO] Nenhuma venda encontrada para atualizar\n")
        return

    for venda_id, codigo, produto, status_atual in vendas:
        # Escolher novo status (diferente do atual)
        novos_status = [s for s in STATUS_OPTIONS if s != status_atual]
        novo_status = random.choice(novos_status)

        query = """
        UPDATE vendas
        SET status = %s
        WHERE id = %s
        RETURNING id, codigo_venda, status
        """

        result = execute_query(query, (novo_status, venda_id), fetch=True)
        vid, cod, new_st = result[0]

        print(f"[UPDATE] ID: {vid:5} | {cod} | {status_atual:12} → {new_st:12}")

        time.sleep(0.5)

    print(f"\n[OK] {len(vendas)} vendas atualizadas com sucesso!\n")


def delete_vendas(quantidade: int = 2):
    """Remove vendas (soft-delete no destino)"""
    print(f"\n{'='*70}")
    print(f"  REMOVENDO {quantidade} VENDAS")
    print(f"{'='*70}\n")

    # Buscar vendas para deletar
    query = """
    SELECT id, codigo_venda, produto, valor_total
    FROM vendas
    ORDER BY RANDOM()
    LIMIT %s
    """
    vendas = execute_query(query, (quantidade,), fetch=True)

    if not vendas:
        print("[AVISO] Nenhuma venda encontrada para deletar\n")
        return

    for venda_id, codigo, produto, total in vendas:
        query = "DELETE FROM vendas WHERE id = %s"
        execute_query(query, (venda_id,))

        print(f"[DELETE] ID: {venda_id:5} | {codigo} | {produto[:40]:40} | R$ {total:10.2f}")

        time.sleep(0.5)

    print(f"\n[OK] {len(vendas)} vendas removidas com sucesso!\n")


def mostrar_estatisticas():
    """Mostra estatísticas do banco"""
    print(f"\n{'='*70}")
    print(f"  ESTATÍSTICAS DO BANCO DE DADOS")
    print(f"{'='*70}\n")

    queries = {
        'Total de Vendas': "SELECT COUNT(*) FROM vendas",
        'Valor Total': "SELECT ROUND(SUM(valor_total)::numeric, 2) FROM vendas",
        'Por Status': """
            SELECT status, COUNT(*), ROUND(SUM(valor_total)::numeric, 2)
            FROM vendas
            GROUP BY status
            ORDER BY status
        """
    }

    # Total e Valor
    total = execute_query(queries['Total de Vendas'], fetch=True)[0][0]
    valor = execute_query(queries['Valor Total'], fetch=True)[0][0]

    print(f"  Total de Vendas:     {total}")
    print(f"  Valor Total:         R$ {valor:,.2f}")
    print(f"\n  Por Status:")

    status_data = execute_query(queries['Por Status'], fetch=True)
    for status, count, valor_st in status_data:
        print(f"    {status:15}: {count:3} vendas | R$ {valor_st:,.2f}")

    print(f"\n{'='*70}\n")


def menu_interativo():
    """Menu interativo para simulações"""
    while True:
        print("\n" + "="*70)
        print("  SIMULADOR DE OPERAÇÕES CDC - VENDAS")
        print("="*70)
        print("\n  Escolha uma opção:")
        print("\n  [1] Inserir vendas (CREATE)")
        print("  [2] Atualizar vendas (UPDATE)")
        print("  [3] Remover vendas (DELETE)")
        print("  [4] Executar cenário completo (INSERT + UPDATE + DELETE)")
        print("  [5] Mostrar estatísticas")
        print("  [0] Sair")
        print("\n" + "="*70)

        escolha = input("\n  >> Opção: ").strip()

        if escolha == '1':
            qtd = input("  >> Quantidade de vendas para inserir [5]: ").strip()
            qtd = int(qtd) if qtd.isdigit() else 5
            insert_vendas(qtd)

        elif escolha == '2':
            qtd = input("  >> Quantidade de vendas para atualizar [3]: ").strip()
            qtd = int(qtd) if qtd.isdigit() else 3
            update_vendas(qtd)

        elif escolha == '3':
            qtd = input("  >> Quantidade de vendas para remover [2]: ").strip()
            qtd = int(qtd) if qtd.isdigit() else 2
            delete_vendas(qtd)

        elif escolha == '4':
            print("\n[INFO] Executando cenário completo...")
            insert_vendas(5)
            time.sleep(2)
            update_vendas(3)
            time.sleep(2)
            delete_vendas(2)
            print("\n[OK] Cenário completo executado!")

        elif escolha == '5':
            mostrar_estatisticas()

        elif escolha == '0':
            print("\n[INFO] Encerrando simulador...\n")
            break

        else:
            print("\n[ERRO] Opção inválida!\n")


# ===================================================================
# MAIN
# ===================================================================

def main():
    """Função principal"""
    try:
        # Testar conexão
        print("\n[INFO] Testando conexão com o banco...")
        conn = get_connection()
        conn.close()
        print("[OK] Conexão estabelecida com sucesso!\n")

        # Iniciar menu
        menu_interativo()

    except psycopg2.OperationalError as e:
        print(f"\n[ERRO] Não foi possível conectar ao banco de dados:")
        print(f"       {e}")
        print("\n[INFO] Verifique se o container pg-origin está rodando:")
        print("       docker ps | grep pg-origin\n")
        return 1
    except KeyboardInterrupt:
        print("\n\n[INFO] Simulador interrompido pelo usuário\n")
        return 0
    except Exception as e:
        print(f"\n[ERRO] Erro inesperado: {e}\n")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == '__main__':
    exit(main())
