-- ===================================================================
-- Script de Inicialização - Banco de Dados Réplica (Sales DB Replica)
-- Estrutura para receber dados replicados via CDC
-- ===================================================================

-- Criar extensão para UUID (caso necessário no futuro)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Tabela réplica: Vendas (Sales)
CREATE TABLE IF NOT EXISTS vendas (
    id INTEGER PRIMARY KEY,
    codigo_venda VARCHAR(50) UNIQUE NOT NULL,
    produto VARCHAR(150) NOT NULL,
    quantidade INTEGER NOT NULL,
    preco_unitario DECIMAL(10, 2) NOT NULL,
    valor_total DECIMAL(10, 2),
    vendedor VARCHAR(100) NOT NULL,
    cliente VARCHAR(150) NOT NULL,
    regiao VARCHAR(50),
    status VARCHAR(30),
    data_venda TIMESTAMP,
    ultima_atualizacao TIMESTAMP,
    -- Metadados CDC
    __deleted BOOLEAN DEFAULT FALSE
);

-- Comentários
COMMENT ON TABLE vendas IS 'Tabela réplica de vendas (sincronizada via CDC)';
COMMENT ON COLUMN vendas.__deleted IS 'Flag de soft-delete (marcador CDC)';

-- Índices (espelhados da origem)
CREATE INDEX idx_vendas_codigo ON vendas(codigo_venda);
CREATE INDEX idx_vendas_vendedor ON vendas(vendedor);
CREATE INDEX idx_vendas_regiao ON vendas(regiao);
CREATE INDEX idx_vendas_status ON vendas(status);
CREATE INDEX idx_vendas_data ON vendas(data_venda DESC);
CREATE INDEX idx_vendas_deleted ON vendas(__deleted);

-- ===================================================================
-- Views e Funções Auxiliares
-- ===================================================================

-- View: Vendas Ativas (sem soft-deletes)
CREATE OR REPLACE VIEW vendas_ativas AS
SELECT
    id,
    codigo_venda,
    produto,
    quantidade,
    preco_unitario,
    valor_total,
    vendedor,
    cliente,
    regiao,
    status,
    data_venda,
    ultima_atualizacao
FROM vendas
WHERE __deleted = FALSE;

COMMENT ON VIEW vendas_ativas IS 'Vendas ativas (excluindo registros soft-deleted)';

-- View: Estatísticas de Replicação
CREATE OR REPLACE VIEW estatisticas_replicacao AS
SELECT
    COUNT(*) AS total_registros,
    COUNT(*) FILTER (WHERE __deleted = FALSE) AS registros_ativos,
    COUNT(*) FILTER (WHERE __deleted = TRUE) AS registros_deletados,
    SUM(valor_total) FILTER (WHERE __deleted = FALSE) AS valor_total_ativo,
    MIN(data_venda) AS data_primeira_venda,
    MAX(ultima_atualizacao) AS ultima_sincronizacao
FROM vendas;

COMMENT ON VIEW estatisticas_replicacao IS 'Estatísticas gerais da réplica';

-- Função para limpar soft-deletes antigos
CREATE OR REPLACE FUNCTION limpar_registros_deletados(dias_retencao INTEGER DEFAULT 30)
RETURNS TABLE(registros_removidos BIGINT) AS $$
DECLARE
    count_deleted BIGINT;
BEGIN
    DELETE FROM vendas
    WHERE __deleted = TRUE
      AND ultima_atualizacao < CURRENT_TIMESTAMP - (dias_retencao || ' days')::INTERVAL;

    GET DIAGNOSTICS count_deleted = ROW_COUNT;

    RETURN QUERY SELECT count_deleted;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION limpar_registros_deletados IS 'Remove registros soft-deleted após N dias';

-- ===================================================================
-- Verificação e Mensagens
-- ===================================================================

DO $$
BEGIN
    RAISE NOTICE '';
    RAISE NOTICE '====================================================';
    RAISE NOTICE '  BANCO DE DADOS RÉPLICA INICIALIZADO';
    RAISE NOTICE '====================================================';
    RAISE NOTICE '';
    RAISE NOTICE 'Database: salesdb_replica';
    RAISE NOTICE 'Tabela: vendas (estrutura pronta)';
    RAISE NOTICE '';
    RAISE NOTICE 'Estruturas criadas:';
    RAISE NOTICE '  - Tabela vendas (com __deleted flag)';
    RAISE NOTICE '  - View vendas_ativas';
    RAISE NOTICE '  - View estatisticas_replicacao';
    RAISE NOTICE '  - Função limpar_registros_deletados()';
    RAISE NOTICE '';
    RAISE NOTICE 'Aguardando sincronização via CDC...';
    RAISE NOTICE '====================================================';
    RAISE NOTICE '';
END $$;
