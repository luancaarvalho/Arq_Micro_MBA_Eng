# Explicação do Projeto CDC - Guia para Apresentação

## O Que É Este Projeto?

Este é um **pipeline de replicação de dados em tempo real** usando **Change Data Capture (CDC)**.

Em termos simples: qualquer mudança que acontece em um banco de dados PostgreSQL é automaticamente capturada e replicada para outros 2 destinos diferentes.

## Problema Que Resolve

### Cenário comum:
Você tem um banco de dados PostgreSQL em produção. Você precisa:
- Replicar os dados para outro banco (backup, analytics, etc.)
- Salvar histórico de mudanças em arquivos (auditoria, compliance)
- Fazer isso em **tempo real**, sem escrever código customizado

### Solução tradicional (ruim):
- Polling: ficar consultando o banco de 5 em 5 minutos para ver o que mudou
- Triggers: criar triggers no banco para cada INSERT/UPDATE/DELETE
- Scripts ETL: rodar jobs agendados que copiam dados

### Nossa solução (moderna):
**CDC - Change Data Capture**: captura mudanças direto do log de transações do PostgreSQL (Write-Ahead Log), sem impactar performance.

## Arquitetura - Como Funciona?

```
┌─────────────────────┐
│  PostgreSQL FONTE   │  <- Aplicação grava dados aqui
│  (Banco Original)   │
└──────────┬──────────┘
           │
           │ WAL (Write-Ahead Log)
           ▼
┌─────────────────────┐
│     DEBEZIUM        │  <- Monitora o WAL e captura mudanças
│  (CDC Connector)    │
└──────────┬──────────┘
           │
           │ Eventos CDC (JSON)
           ▼
┌─────────────────────┐
│       KAFKA         │  <- Fila de mensagens (buffer)
│  + Schema Registry  │
└──────────┬──────────┘
           │
           ├────────────────────┬─────────────────────┐
           ▼                    ▼                     ▼
┌──────────────────┐   ┌─────────────────┐   ┌─────────────┐
│  PostgreSQL      │   │     MinIO       │   │  Kafka UI   │
│   DESTINO        │   │  (Arquivos S3)  │   │ (Monitor)   │
│  (Réplica)       │   │   JSON files    │   │             │
└──────────────────┘   └─────────────────┘   └─────────────┘
      JDBC Sink           Python Consumer       Visualização
```

## Componentes (O Que Cada Coisa Faz?)

### 1. PostgreSQL Fonte
- Banco de dados original onde a aplicação escreve
- Configurado com replicação lógica (`wal_level=logical`)
- Gera logs de todas as transações (INSERT, UPDATE, DELETE)

### 2. Debezium (Source Connector)
- Ferramenta de CDC opensource da Red Hat
- Lê o Write-Ahead Log (WAL) do PostgreSQL
- Transforma mudanças em eventos JSON
- Publica eventos no Kafka

### 3. Kafka
- Sistema de mensageria distribuído
- Funciona como um "buffer" entre fonte e destinos
- Garante que nenhum evento seja perdido
- Permite múltiplos consumidores (destinos)

### 4. Schema Registry
- Gerencia schemas dos eventos (validação)
- Garante compatibilidade de dados
- Versiona mudanças de schema

### 5. PostgreSQL Destino (Destino #1)
- Réplica do banco fonte
- Recebe dados via JDBC Sink Connector
- Atualizado automaticamente quando fonte muda
- **Limitação**: DELETE vira soft-delete (flag `__deleted`)

### 6. MinIO (Destino #2)
- Storage compatível com S3 (Amazon)
- Recebe eventos via consumer Python customizado
- Salva arquivos JSON organizados por tipo de operação:
  - `clientes/c/` - CREATEs (inserções)
  - `clientes/r/` - READs (snapshot inicial)
  - `clientes/u/` - UPDATEs (alterações)
  - `clientes/d/` - DELETEs (remoções)

### 7. Kafka UI
- Interface web para visualizar:
  - Mensagens nos tópicos
  - Conectores ativos
  - Schemas registrados

## Tipos de Eventos Capturados

### INSERT (Create - operação 'c')
```json
{
  "op": "c",
  "after": {
    "id": 10,
    "nome": "João Silva",
    "email": "joao@email.com"
  }
}
```

### UPDATE (Update - operação 'u')
```json
{
  "op": "u",
  "before": {"cidade": "São Paulo"},
  "after": {"cidade": "Rio de Janeiro"}
}
```

### DELETE (Delete - operação 'd')
```json
{
  "op": "d",
  "before": {
    "id": 10,
    "nome": "João Silva"
  }
}
```

## Fluxo de Dados - Passo a Passo

1. **Aplicação faz INSERT** no PostgreSQL fonte
2. **PostgreSQL grava no WAL** (Write-Ahead Log)
3. **Debezium lê o WAL** e detecta a mudança
4. **Debezium cria evento JSON** com os dados
5. **Evento é publicado no Kafka** (tópico `cdc.public.clientes`)
6. **Schema Registry valida** o schema do evento
7. **JDBC Sink Connector consome** e grava no PostgreSQL destino
8. **Python Consumer consome** e grava arquivo JSON no MinIO

**Tempo total**: 2-5 segundos

## Tecnologias Utilizadas

| Tecnologia | Função | Por Que Escolhemos |
|------------|--------|-------------------|
| **Debezium** | CDC (captura mudanças) | Líder de mercado, suporta vários DBs |
| **Kafka** | Message broker | Escalável, durável, múltiplos consumidores |
| **PostgreSQL** | Banco de dados | Replicação lógica nativa |
| **MinIO** | Object storage S3 | Alternativa opensource ao AWS S3 |
| **Docker** | Containerização | Facilita execução em qualquer ambiente |

## Casos de Uso Reais

### 1. Data Lake
- Fonte: PostgreSQL de produção
- Destino: MinIO/S3 em formato Parquet
- Uso: Analytics com Spark, dashboards BI

### 2. Disaster Recovery
- Fonte: PostgreSQL região A
- Destino: PostgreSQL região B
- Uso: Backup em tempo real, failover

### 3. Auditoria & Compliance
- Fonte: Banco transacional
- Destino: Arquivos imutáveis no S3
- Uso: Histórico de todas mudanças, LGPD

### 4. Migração de Sistema
- Fonte: Sistema legado
- Destino: Novo sistema
- Uso: Migração gradual sem downtime

### 5. Sincronização Multi-Cloud
- Fonte: AWS RDS
- Destino: GCP CloudSQL + Azure Blob
- Uso: Dados disponíveis em múltiplas clouds

## Vantagens do CDC vs Outras Abordagens

| Aspecto | CDC (Este Projeto) | ETL Tradicional | Triggers |
|---------|-------------------|-----------------|----------|
| Performance | Alta (lê logs) | Baixa (consultas) | Média (overhead) |
| Latência | ~2 seg | Minutos/horas | ~1 seg |
| Impacto no DB | Zero | Alto | Médio |
| Histórico | Completo | Apenas snapshot | Precisa implementar |
| Manutenção | Baixa | Alta | Média |

## Métricas do Projeto

- **8 containers** rodando em paralelo
- **2 destinos** diferentes (PostgreSQL + MinIO)
- **3 tipos de operações** capturadas (INSERT, UPDATE, DELETE)
- **100% automático** após configuração inicial
- **Latência < 5 segundos** end-to-end

## Limitações Conhecidas

1. **DELETE no PostgreSQL Destino**: Soft-delete (marca `__deleted = true`)
   - Por quê: Limitação do JDBC Sink Connector
   - Solução: Aceitar soft-delete ou usar consumer customizado

2. **Schema Evolution**: Mudanças de schema precisam ser planejadas
   - Adicionar coluna: OK
   - Remover coluna: Precisa cuidado

3. **Ordem de Execução**: Consumer MinIO precisa estar rodando
   - Se parar, mensagens ficam no Kafka esperando

## Scripts Automáticos

Criamos 3 scripts PowerShell para facilitar:

1. **setup-connectors.ps1**: Configura CDC automaticamente
2. **executar-mutacoes.ps1**: Testa INSERT/UPDATE/DELETE
3. **validar-replicacao.ps1**: Compara fonte vs destinos

## Pontos Técnicos Importantes

### Replicação Lógica PostgreSQL
- `wal_level=logical`: Habilita captura de mudanças
- `max_wal_senders=1`: Permite 1 consumidor do WAL
- `slot`: Marca posição de leitura (não perde eventos)

### Kafka Topic
- Nome: `cdc.public.clientes`
- Formato: `<servidor>.<schema>.<tabela>`
- Partições: 1 (pode escalar)

### Schema Avro
- Descreve estrutura dos dados
- Permite evolução compatível
- Validação automática

## Como Demonstrar o Projeto

1. **Mostrar arquitetura** (diagrama)
2. **Executar mutações** (`executar-mutacoes.ps1`)
3. **Mostrar Kafka UI** - Ver mensagens em tempo real
4. **Validar PostgreSQL** - Dados replicados
5. **Mostrar MinIO** - Arquivos JSON organizados
6. **Explicar casos de uso** reais

## Perguntas Frequentes

**P: E se o Kafka cair?**
R: PostgreSQL continua funcionando normal. Quando Kafka voltar, Debezium retoma de onde parou (usa replication slot).

**P: Perco dados se MinIO consumer parar?**
R: Não. Mensagens ficam no Kafka. Ao religar, processa tudo que ficou pendente.

**P: Posso adicionar mais destinos?**
R: Sim! Kafka permite múltiplos consumers. Pode adicionar Elasticsearch, MongoDB, etc.

**P: Funciona com outros bancos?**
R: Sim! Debezium suporta MySQL, MongoDB, Oracle, SQL Server, Cassandra.

**P: Quanto custa em produção?**
R: Opensource (Debezium, Kafka) = grátis. Cloud (Confluent, AWS MSK) = $$$.

## Conclusão

Este projeto demonstra uma arquitetura **moderna, escalável e resiliente** para replicação de dados em tempo real. É o mesmo padrão usado por empresas como Netflix, Uber e LinkedIn.

**Principais aprendizados:**
- CDC é superior ao ETL tradicional
- Kafka é o padrão da indústria para streaming
- Debezium facilita muito a implementação
- Docker torna tudo reproduzível
