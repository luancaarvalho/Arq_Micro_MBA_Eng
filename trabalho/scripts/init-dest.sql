-- Criação das tabelas de destino
-- Este script é executado automaticamente na inicialização do postgres-dest

-- Tabela de Clientes (replica)
CREATE TABLE IF NOT EXISTS customers (
    customer_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    city VARCHAR(50),
    country VARCHAR(50),
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    cdc_operation VARCHAR(10),
    cdc_timestamp BIGINT
);

-- Tabela de Produtos (replica)
CREATE TABLE IF NOT EXISTS products (
    product_id INT PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    category VARCHAR(50),
    stock_quantity INT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    cdc_operation VARCHAR(10),
    cdc_timestamp BIGINT
);

-- Tabela de Pedidos (replica)
CREATE TABLE IF NOT EXISTS orders (
    order_id INT PRIMARY KEY,
    customer_id INT NOT NULL,
    product_id INT NOT NULL,
    quantity INT NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(20),
    order_date TIMESTAMP,
    updated_at TIMESTAMP,
    cdc_operation VARCHAR(10),
    cdc_timestamp BIGINT
);

-- Índices
CREATE INDEX idx_dest_orders_customer ON orders(customer_id);
CREATE INDEX idx_dest_orders_product ON orders(product_id);
CREATE INDEX idx_dest_orders_status ON orders(status);
CREATE INDEX idx_dest_customers_cdc_ts ON customers(cdc_timestamp);
CREATE INDEX idx_dest_products_cdc_ts ON products(cdc_timestamp);
CREATE INDEX idx_dest_orders_cdc_ts ON orders(cdc_timestamp);

-- Mensagem de confirmação
DO $$
BEGIN
    RAISE NOTICE 'Destination database initialized successfully';
END $$;
