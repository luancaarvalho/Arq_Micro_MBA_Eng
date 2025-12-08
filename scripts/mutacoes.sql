-- Script de mutações para testar o CDC
-- Executa INSERT, UPDATE e DELETE na tabela de clientes

-- ========================================
-- PARTE 1: INSERIR NOVOS CLIENTES
-- ========================================
\echo '========================================';
\echo 'INSERINDO NOVOS CLIENTES...';
\echo '========================================';

INSERT INTO clientes (nome, email, telefone, cidade) VALUES
    ('Fernanda Lima', 'fernanda.lima@email.com', '85-94321-0987', 'Fortaleza'),
    ('Roberto Alves', 'roberto.alves@email.com', '71-93210-9876', 'Salvador'),
    ('Juliana Rocha', 'juliana.rocha@email.com', '61-92109-8765', 'Brasília');

\echo 'Novos clientes inseridos!';
SELECT id, nome, email, cidade FROM clientes WHERE id > 5;

\echo '';
\echo 'Aguardando 3 segundos...';
SELECT pg_sleep(3);

-- ========================================
-- PARTE 2: ATUALIZAR CLIENTES EXISTENTES
-- ========================================
\echo '========================================';
\echo 'ATUALIZANDO CLIENTES EXISTENTES...';
\echo '========================================';

-- Atualizar telefone do João Silva
UPDATE clientes
SET telefone = '11-91234-5678',
    atualizado_em = CURRENT_TIMESTAMP
WHERE email = 'joao.silva@email.com';

-- Atualizar cidade da Maria Santos
UPDATE clientes
SET cidade = 'Niterói',
    atualizado_em = CURRENT_TIMESTAMP
WHERE email = 'maria.santos@email.com';

-- Atualizar múltiplos campos da Ana Costa
UPDATE clientes
SET telefone = '41-99999-8888',
    cidade = 'São José dos Pinhais',
    atualizado_em = CURRENT_TIMESTAMP
WHERE email = 'ana.costa@email.com';

\echo 'Clientes atualizados!';
SELECT id, nome, email, telefone, cidade FROM clientes WHERE id IN (1, 2, 4);

\echo '';
\echo 'Aguardando 3 segundos...';
SELECT pg_sleep(3);

-- ========================================
-- PARTE 3: DELETAR CLIENTES
-- ========================================
\echo '========================================';
\echo 'DELETANDO CLIENTES...';
\echo '========================================';

-- Deletar um cliente específico
DELETE FROM clientes WHERE email = 'pedro.oliveira@email.com';

\echo 'Cliente deletado!';
\echo 'Total de clientes restantes:';
SELECT COUNT(*) as total_clientes FROM clientes;

\echo '';
\echo '========================================';
\echo 'MUTAÇÕES CONCLUÍDAS!';
\echo '========================================';
\echo 'Resumo das operações:';
\echo '- 3 INSERTs realizados';
\echo '- 3 UPDATEs realizados';
\echo '- 1 DELETE realizado';
\echo '';
\echo 'Clientes finais na tabela:';
SELECT id, nome, email, cidade FROM clientes ORDER BY id;
