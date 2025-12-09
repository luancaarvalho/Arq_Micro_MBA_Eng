-- ===================================================================
-- Script de Inicialização - Banco de Dados de Origem (Sales DB)
-- Cria tabela de vendas para replicação via CDC
-- ===================================================================

-- Criar extensão para UUID (caso necessário no futuro)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Tabela principal: Vendas (Sales)
CREATE TABLE IF NOT EXISTS vendas (
    id SERIAL PRIMARY KEY,
    codigo_venda VARCHAR(50) UNIQUE NOT NULL,
    produto VARCHAR(150) NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    preco_unitario DECIMAL(10, 2) NOT NULL CHECK (preco_unitario > 0),
    valor_total DECIMAL(10, 2) GENERATED ALWAYS AS (quantidade * preco_unitario) STORED,
    vendedor VARCHAR(100) NOT NULL,
    cliente VARCHAR(150) NOT NULL,
    regiao VARCHAR(50),
    status VARCHAR(30) DEFAULT 'PENDENTE',
    data_venda TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    ultima_atualizacao TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Comentários na tabela e colunas
COMMENT ON TABLE vendas IS 'Tabela de vendas para pipeline CDC';
COMMENT ON COLUMN vendas.codigo_venda IS 'Código único da venda (ex: VND-2024-001)';
COMMENT ON COLUMN vendas.valor_total IS 'Valor calculado automaticamente';
COMMENT ON COLUMN vendas.status IS 'Status: PENDENTE, PROCESSANDO, CONCLUIDA, CANCELADA';

-- Índices para melhor performance
CREATE INDEX idx_vendas_codigo ON vendas(codigo_venda);
CREATE INDEX idx_vendas_vendedor ON vendas(vendedor);
CREATE INDEX idx_vendas_regiao ON vendas(regiao);
CREATE INDEX idx_vendas_status ON vendas(status);
CREATE INDEX idx_vendas_data ON vendas(data_venda DESC);

-- Função para atualizar timestamp automaticamente
CREATE OR REPLACE FUNCTION atualizar_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.ultima_atualizacao = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger para atualizar timestamp em UPDATEs
CREATE TRIGGER trigger_atualizar_timestamp
    BEFORE UPDATE ON vendas
    FOR EACH ROW
    EXECUTE FUNCTION atualizar_timestamp();

-- ===================================================================
-- Dados Iniciais (Sample Data)
-- ===================================================================

INSERT INTO vendas (codigo_venda, produto, quantidade, preco_unitario, vendedor, cliente, regiao, status) VALUES
    ('VND-2024-001', 'Notebook Dell Inspiron 15', 2, 3299.90, 'Carlos Mendes', 'TechCorp Ltda', 'Sudeste', 'CONCLUIDA'),
    ('VND-2024-002', 'Mouse Logitech MX Master', 5, 349.90, 'Ana Paula Silva', 'Escritório Central', 'Sul', 'CONCLUIDA'),
    ('VND-2024-003', 'Teclado Mecânico RGB', 3, 599.00, 'Roberto Santos', 'GameStore', 'Nordeste', 'PROCESSANDO'),
    ('VND-2024-004', 'Monitor LG 27 UltraWide', 1, 1899.00, 'Fernanda Costa', 'Design Studio Pro', 'Sudeste', 'CONCLUIDA'),
    ('VND-2024-005', 'Webcam Logitech C920', 10, 449.90, 'Carlos Mendes', 'RemoteWork Solutions', 'Centro-Oeste', 'PENDENTE'),
    ('VND-2024-006', 'Headset Gamer HyperX', 4, 379.90, 'Juliana Almeida', 'E-Sports Arena', 'Sul', 'CONCLUIDA'),
    ('VND-2024-007', 'SSD Samsung 1TB NVMe', 8, 499.90, 'Roberto Santos', 'TechHub Distribuidora', 'Nordeste', 'PROCESSANDO'),
    ('VND-2024-008', 'Cadeira Gamer DXRacer', 2, 1599.00, 'Ana Paula Silva', 'Loja Conforto+', 'Sudeste', 'PENDENTE'),
    ('VND-2024-009', 'Impressora HP LaserJet', 1, 1299.00, 'Fernanda Costa', 'Papelaria Moderna', 'Norte', 'CONCLUIDA'),
    ('VND-2024-010', 'Roteador TP-Link WiFi 6', 6, 299.90, 'Carlos Mendes', 'NetSpeed Telecom', 'Centro-Oeste', 'CONCLUIDA');

-- ===================================================================
-- Verificação e Mensagens
-- ===================================================================

-- Mensagem de confirmação
DO $$
DECLARE
    total_vendas INTEGER;
    valor_total_vendas DECIMAL(10, 2);
BEGIN
    SELECT COUNT(*), SUM(valor_total) INTO total_vendas, valor_total_vendas FROM vendas;

    RAISE NOTICE '';
    RAISE NOTICE '====================================================';
    RAISE NOTICE '  BANCO DE DADOS DE ORIGEM INICIALIZADO';
    RAISE NOTICE '====================================================';
    RAISE NOTICE '';
    RAISE NOTICE 'Database: salesdb';
    RAISE NOTICE 'Tabela: vendas';
    RAISE NOTICE 'Total de registros: %', total_vendas;
    RAISE NOTICE 'Valor total de vendas: R$ %', ROUND(valor_total_vendas, 2);
    RAISE NOTICE '';
    RAISE NOTICE 'WAL Level: logical (replicação habilitada)';
    RAISE NOTICE 'Pronto para Debezium CDC!';
    RAISE NOTICE '====================================================';
    RAISE NOTICE '';
END $$;

-- Exibir primeiras vendas
SELECT
    id,
    codigo_venda,
    produto,
    quantidade,
    valor_total,
    vendedor,
    status
FROM vendas
ORDER BY id
LIMIT 5;
