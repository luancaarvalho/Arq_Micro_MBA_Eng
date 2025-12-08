# Resumo Executivo - Pipeline CDC

## Elevator Pitch (30 segundos)

"Criei um pipeline que captura automaticamente qualquer mudança em um banco PostgreSQL e replica para 2 destinos diferentes em tempo real, usando Debezium e Kafka. Qualquer INSERT, UPDATE ou DELETE é replicado em menos de 5 segundos, sem impactar a performance do banco."

## O Que É? (1 minuto)

Sistema de **Change Data Capture (CDC)** que:
- Monitora um banco PostgreSQL
- Captura INSERT, UPDATE, DELETE em tempo real
- Replica para PostgreSQL + MinIO (S3)
- Latência: 2-5 segundos
- Zero impacto no banco fonte

## Tecnologias (30 segundos)

Stack moderna de streaming de dados:
- **Debezium**: CDC connector (captura mudanças)
- **Kafka**: Message broker (fila distribuída)
- **PostgreSQL**: Banco origem + destino
- **MinIO**: Storage S3 (arquivos JSON)
- **Docker**: Tudo containerizado

## Como Funciona? (1 minuto)

```
PostgreSQL → Debezium → Kafka → 2 Destinos
   (fonte)   (CDC)    (buffer)  (PostgreSQL + MinIO)
```

1. Aplicação altera dado no PostgreSQL
2. Debezium lê o log de transações (WAL)
3. Publica evento no Kafka
4. JDBC Sink replica para PostgreSQL destino
5. Consumer Python salva JSON no MinIO

## Demonstração Rápida (2 minutos)

```powershell
# 1. Subir ambiente
docker-compose up -d

# 2. Configurar CDC
.\scripts\setup-connectors.ps1

# 3. Executar mutações
.\scripts\executar-mutacoes.ps1

# 4. Validar replicação
.\scripts\validar-replicacao.ps1
```

**Mostrar:**
- Kafka UI: http://localhost:8080 (mensagens)
- MinIO: http://localhost:9001 (arquivos)

## Por Que Isso É Importante?

### Casos de uso reais:
1. **Data Lake**: Alimentar analytics em tempo real
2. **Backup**: Réplica sempre atualizada
3. **Auditoria**: Histórico completo de mudanças
4. **Migração**: Sincronizar sistemas sem downtime

### Vantagens vs ETL tradicional:
- **Tempo real** vs batch (horas de delay)
- **Zero impacto** vs queries pesadas
- **Histórico completo** vs snapshots
- **Escalável** vs monolítico

## Números do Projeto

- 8 containers orquestrados
- 2 destinos simultâneos
- 3 tipos de operações (INSERT/UPDATE/DELETE)
- 100% automático
- < 5 seg de latência end-to-end

## Diferenciais Técnicos

1. **Reproduzível**: `docker-compose up` funciona em qualquer máquina
2. **Resiliente**: Se algo cair, retoma de onde parou
3. **Escalável**: Fácil adicionar mais destinos
4. **Padrão da indústria**: Netflix, Uber, LinkedIn usam isso

## Aprendizados Principais

1. CDC é superior ao ETL tradicional
2. Kafka é essencial para arquitetura de dados moderna
3. Docker facilita muito desenvolvimento
4. Debezium abstrai complexidade do CDC

## Para Mais Detalhes

Veja [EXPLICACAO_PROJETO.md](EXPLICACAO_PROJETO.md)
