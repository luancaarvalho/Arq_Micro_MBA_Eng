-- Criação das tabelas de origem com CDC habilitado
-- Este script é executado automaticamente na inicialização do postgres-source

-- Tabela de Clientes
CREATE TABLE IF NOT EXISTS customers (
    customer_id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    phone VARCHAR(20),
    city VARCHAR(50),
    country VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de Produtos
CREATE TABLE IF NOT EXISTS products (
    product_id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    category VARCHAR(50),
    stock_quantity INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Tabela de Pedidos
CREATE TABLE IF NOT EXISTS orders (
    order_id SERIAL PRIMARY KEY,
    customer_id INT NOT NULL REFERENCES customers(customer_id),
    product_id INT NOT NULL REFERENCES products(product_id),
    quantity INT NOT NULL,
    total_amount DECIMAL(10, 2) NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Índices para melhor performance
CREATE INDEX idx_orders_customer ON orders(customer_id);
CREATE INDEX idx_orders_product ON orders(product_id);
CREATE INDEX idx_orders_status ON orders(status);

-- Configurar replica identity para capturar valores antigos em UPDATEs
ALTER TABLE customers REPLICA IDENTITY FULL;
ALTER TABLE products REPLICA IDENTITY FULL;
ALTER TABLE orders REPLICA IDENTITY FULL;

-- Inserir dados iniciais
INSERT INTO customers (name, email, phone, city, country) VALUES
    ('João Silva', 'joao.silva@email.com', '+55 11 98765-4321', 'São Paulo', 'Brasil'),
    ('Maria Santos', 'maria.santos@email.com', '+55 21 98765-4321', 'Rio de Janeiro', 'Brasil'),
    ('Pedro Costa', 'pedro.costa@email.com', '+55 31 98765-4321', 'Belo Horizonte', 'Brasil'),
    ('Ana Oliveira', 'ana.oliveira@email.com', '+55 41 98765-4321', 'Curitiba', 'Brasil'),
    ('Carlos Souza', 'carlos.souza@email.com', '+55 51 98765-4321', 'Porto Alegre', 'Brasil');

INSERT INTO products (name, description, price, category, stock_quantity) VALUES
    ('Notebook Dell', 'Notebook Dell Inspiron 15 Core i7 16GB RAM', 3500.00, 'Eletrônicos', 50),
    ('Mouse Logitech', 'Mouse sem fio Logitech MX Master 3', 450.00, 'Periféricos', 200),
    ('Teclado Mecânico', 'Teclado mecânico RGB switch blue', 350.00, 'Periféricos', 150),
    ('Monitor LG', 'Monitor LG 27 polegadas 4K', 1800.00, 'Eletrônicos', 75),
    ('Webcam HD', 'Webcam Full HD 1080p com microfone', 280.00, 'Periféricos', 100);

INSERT INTO orders (customer_id, product_id, quantity, total_amount, status) VALUES
    (1, 1, 1, 3500.00, 'completed'),
    (2, 2, 2, 900.00, 'completed'),
    (3, 3, 1, 350.00, 'pending'),
    (4, 4, 1, 1800.00, 'processing'),
    (5, 5, 3, 840.00, 'completed'),
    (1, 2, 1, 450.00, 'pending'),
    (2, 4, 1, 1800.00, 'processing');

-- Criar função para atualizar updated_at automaticamente
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Triggers para atualizar updated_at
CREATE TRIGGER update_customers_updated_at BEFORE UPDATE ON customers
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_products_updated_at BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_orders_updated_at BEFORE UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Mensagem de confirmação
DO $$
BEGIN
    RAISE NOTICE 'Database initialized successfully with % customers, % products, and % orders',
        (SELECT COUNT(*) FROM customers),
        (SELECT COUNT(*) FROM products),
        (SELECT COUNT(*) FROM orders);
END $$;
