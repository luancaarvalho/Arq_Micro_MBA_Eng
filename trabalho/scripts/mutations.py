#!/usr/bin/env python3
"""
Script para realizar operações de INSERT, UPDATE e DELETE no banco de origem.
Demonstra CDC capturando todas as operações.
"""

import psycopg2
import time
from datetime import datetime

# Configurações de conexão
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'sourcedb',
    'user': 'sourceuser',
    'password': 'sourcepass'
}

def get_connection():
    """Cria conexão com o banco de dados."""
    return psycopg2.connect(**DB_CONFIG)

def execute_query(conn, query, params=None):
    """Executa uma query e faz commit."""
    with conn.cursor() as cur:
        cur.execute(query, params)
        conn.commit()
        print(f"✓ Executado: {query[:80]}...")

def perform_inserts(conn):
    """Realiza operações de INSERT."""
    print("\n=== INSERINDO NOVOS REGISTROS ===")
    
    # Novo cliente
    execute_query(conn, """
        INSERT INTO customers (name, email, phone, city, country)
        VALUES (%s, %s, %s, %s, %s)
    """, ('Lucas Almeida', 'lucas.almeida@email.com', '+55 11 91234-5678', 'São Paulo', 'Brasil'))
    
    # Novo produto
    execute_query(conn, """
        INSERT INTO products (name, description, price, category, stock_quantity)
        VALUES (%s, %s, %s, %s, %s)
    """, ('SSD 1TB', 'SSD NVMe 1TB Samsung 980 PRO', 650.00, 'Hardware', 120))
    
    # Novo pedido
    execute_query(conn, """
        INSERT INTO orders (customer_id, product_id, quantity, total_amount, status)
        VALUES (%s, %s, %s, %s, %s)
    """, (1, 3, 2, 700.00, 'pending'))
    
    time.sleep(1)

def perform_updates(conn):
    """Realiza operações de UPDATE."""
    print("\n=== ATUALIZANDO REGISTROS ===")
    
    # Atualizar email de cliente
    execute_query(conn, """
        UPDATE customers
        SET email = %s, phone = %s
        WHERE customer_id = %s
    """, ('joao.silva.novo@email.com', '+55 11 99999-8888', 1))
    
    # Atualizar preço de produto
    execute_query(conn, """
        UPDATE products
        SET price = %s, stock_quantity = stock_quantity - 10
        WHERE product_id = %s
    """, (3200.00, 1))
    
    # Atualizar status de pedidos
    execute_query(conn, """
        UPDATE orders
        SET status = %s
        WHERE status = %s
    """, ('completed', 'processing'))
    
    time.sleep(1)

def perform_deletes(conn):
    """Realiza operações de DELETE."""
    print("\n=== DELETANDO REGISTROS ===")
    
    # Deletar um pedido específico
    execute_query(conn, """
        DELETE FROM orders
        WHERE order_id = %s
    """, (3,))
    
    # Deletar produto sem pedidos
    with conn.cursor() as cur:
        cur.execute("SELECT product_id FROM products WHERE product_id NOT IN (SELECT DISTINCT product_id FROM orders) LIMIT 1")
        result = cur.fetchone()
        if result:
            execute_query(conn, "DELETE FROM products WHERE product_id = %s", (result[0],))
    
    time.sleep(1)

def perform_bulk_operations(conn):
    """Realiza operações em massa para testar throughput do CDC."""
    print("\n=== OPERAÇÕES EM MASSA ===")
    
    # Inserir múltiplos clientes
    for i in range(1, 11):
        execute_query(conn, """
            INSERT INTO customers (name, email, phone, city, country)
            VALUES (%s, %s, %s, %s, %s)
        """, (f'Cliente Teste {i}', f'teste{i}@email.com', f'+55 11 9{i:04d}-{i:04d}', 'São Paulo', 'Brasil'))
    
    # Atualizar múltiplos produtos
    execute_query(conn, """
        UPDATE products
        SET stock_quantity = stock_quantity + 50
        WHERE category = %s
    """, ('Periféricos',))
    
    time.sleep(1)

def show_statistics(conn):
    """Mostra estatísticas das tabelas."""
    print("\n=== ESTATÍSTICAS ATUAIS ===")
    
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM customers")
        customers_count = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM products")
        products_count = cur.fetchone()[0]
        
        cur.execute("SELECT COUNT(*) FROM orders")
        orders_count = cur.fetchone()[0]
        
        cur.execute("SELECT status, COUNT(*) FROM orders GROUP BY status")
        orders_by_status = cur.fetchall()
        
    print(f"Total de Clientes: {customers_count}")
    print(f"Total de Produtos: {products_count}")
    print(f"Total de Pedidos: {orders_count}")
    print("Pedidos por Status:")
    for status, count in orders_by_status:
        print(f"  - {status}: {count}")

def main():
    """Função principal."""
    print(f"=== INICIANDO MUTAÇÕES NO BANCO DE ORIGEM ===")
    print(f"Timestamp: {datetime.now()}")
    
    try:
        conn = get_connection()
        print("✓ Conectado ao banco de dados")
        
        # Estatísticas iniciais
        show_statistics(conn)
        
        # Executar operações
        perform_inserts(conn)
        perform_updates(conn)
        perform_deletes(conn)
        perform_bulk_operations(conn)
        
        # Estatísticas finais
        show_statistics(conn)
        
        conn.close()
        print("\n✓ Todas as operações concluídas com sucesso!")
        print("✓ Os eventos CDC devem estar sendo capturados pelo Debezium")
        
    except Exception as e:
        print(f"✗ Erro: {e}")
        raise

if __name__ == "__main__":
    main()
