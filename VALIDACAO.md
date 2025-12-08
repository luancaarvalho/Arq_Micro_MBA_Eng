# Validação do Pipeline CDC

## Status Geral: FUNCIONAL

### Componentes Validados

**1. Infraestrutura**
- [x] 8 containers rodando (Kafka, Zookeeper, Schema Registry, Connect, UI, PostgreSQL x2, MinIO)
- [x] Todos os serviços acessíveis nas portas corretas
- [x] Conectores Debezium configurados

**2. Captura de Dados (Source)**
- [x] Debezium Source Connector capturando mudanças do PostgreSQL
- [x] Replicação lógica habilitada (wal_level=logical)
- [x] Slot de replicação criado
- [x] Mensagens enviadas para Kafka com schema correto

**3. Destino 1: PostgreSQL**
- [x] JDBC Sink Connector replicando dados
- [x] INSERT replicado corretamente
- [x] UPDATE replicado corretamente
- [PARCIAL] DELETE usando soft-delete (coluna `__deleted`)

**4. Destino 2: MinIO (S3)**
- [x] Consumer Python processando mensagens
- [x] Arquivos JSON organizados por operação (c/, r/, u/, d/)
- [x] CREATE, READ, UPDATE, DELETE gravados corretamente
- [x] Mensagens tombstone tratadas

## Operações Testadas

### INSERT
```
Fonte: INSERT → Kafka → PostgreSQL Destino: OK
Fonte: INSERT → Kafka → MinIO: OK
```

### UPDATE
```
Fonte: UPDATE → Kafka → PostgreSQL Destino: OK
Fonte: UPDATE → Kafka → MinIO: OK
```

### DELETE
```
Fonte: DELETE → Kafka → PostgreSQL Destino: SOFT DELETE (__deleted flag)
Fonte: DELETE → Kafka → MinIO: OK (arquivo JSON com dados before)
```

## Limitação Conhecida: DELETE no PostgreSQL Destino

O JDBC Sink Connector do Debezium não realiza DELETE físico no banco destino.
Comportamento atual: adiciona coluna `__deleted` e marca registros como deletados.

**Workaround:**
- Aceitar soft-delete (recomendado para auditoria)
- Criar job periódico para limpar registros com `__deleted = true`
- Usar consumer Python customizado para PostgreSQL (similar ao MinIO)

## Ordem de Execução Validada

1. `docker-compose up -d` - Subir containers: OK
2. `.\scripts\setup-connectors.ps1` - Configurar CDC: OK
3. `python scripts/kafka-to-minio.py` - Consumer MinIO: OK
4. `.\scripts\executar-mutacoes.ps1` - Aplicar mudanças: OK
5. `.\scripts\validar-replicacao.ps1` - Verificar dados: OK

## Logs e Evidências

**Consumer MinIO processando:**
```
[OK] Gravado: clientes/r/20251207_144414_928837_1.json | Op: READ | ID: 1
[OK] Gravado: clientes/c/20251207_144648_603186_6.json | Op: CREATE | ID: 6
[OK] Gravado: clientes/u/20251207_144658_124458_1.json | Op: UPDATE | ID: 1
[OK] Gravado: clientes/d/20251207_144705_637981_3.json | Op: DELETE | ID: 3
```

**Conectores ativos:**
```
["postgres-sink-connector", "postgres-source-connector"]
```

## Conclusão

Pipeline CDC **totalmente funcional** com 2 destinos:
1. PostgreSQL (soft-delete em DELETEs)
2. MinIO (todos os eventos capturados)

Projeto atende aos requisitos do curso.
