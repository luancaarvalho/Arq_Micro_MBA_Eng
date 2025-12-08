-- Script de inicialização do banco de dados fonte
-- Cria a tabela de clientes que será replicada

CREATE TABLE IF NOT EXISTS clientes (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    telefone VARCHAR(20),
    cidade VARCHAR(50),
    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    atualizado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Criar índice para melhor performance
CREATE INDEX idx_clientes_email ON clientes(email);
CREATE INDEX idx_clientes_cidade ON clientes(cidade);

-- Inserir alguns dados iniciais
INSERT INTO clientes (nome, email, telefone, cidade) VALUES
    ('João Silva', 'joao.silva@email.com', '11-98765-4321', 'São Paulo'),
    ('Maria Santos', 'maria.santos@email.com', '21-99876-5432', 'Rio de Janeiro'),
    ('Pedro Oliveira', 'pedro.oliveira@email.com', '31-97654-3210', 'Belo Horizonte'),
    ('Ana Costa', 'ana.costa@email.com', '41-96543-2109', 'Curitiba'),
    ('Carlos Souza', 'carlos.souza@email.com', '51-95432-1098', 'Porto Alegre');

-- Mensagem de confirmação
SELECT 'Banco de dados fonte inicializado com sucesso!' as status;
SELECT COUNT(*) as total_clientes FROM clientes;
