-- Script de inicialização do banco de dados destino
-- Cria a mesma estrutura da tabela de clientes

CREATE TABLE IF NOT EXISTS clientes (
    id INTEGER PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    telefone VARCHAR(20),
    cidade VARCHAR(50),
    criado_em TIMESTAMP,
    atualizado_em TIMESTAMP
);

-- Criar índice para melhor performance
CREATE INDEX idx_clientes_email ON clientes(email);
CREATE INDEX idx_clientes_cidade ON clientes(cidade);

-- Mensagem de confirmação
SELECT 'Banco de dados destino inicializado com sucesso!' as status;
