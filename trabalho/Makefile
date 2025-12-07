.PHONY: help setup mutate validate logs clean

setup:
	@echo "Subindo containers..."
	docker-compose up -d
	@echo "Aguardando inicialização..."
	@for i in 1 2 3 4 5 6; do \
		sleep 10; \
		if curl -sf http://localhost:8083/ > /dev/null 2>&1; then \
			echo "✓ Debezium pronto"; \
			break; \
		fi; \
		echo "  Aguardando Debezium... ($$((i*10))s)"; \
	done
	@sleep 5
	@echo "Configurando conector..."
	@curl -sf -X POST http://localhost:8083/connectors \
		-H "Content-Type: application/json" \
		-d @connectors/debezium-postgres-source.json > /dev/null && \
		echo "✓ Pipeline configurado com sucesso" || \
		echo "✗ Erro ao configurar. Execute: make setup novamente"

mutate: ## Executar mutações (INSERT/UPDATE/DELETE)
	./venv/bin/python scripts/mutations.py

validate: ## Validar dados nos destinos
	./venv/bin/python scripts/validate.py

logs:
	docker-compose logs -f consumer-postgres consumer-minio

clean:
	docker-compose down -v

psql-source:
	docker exec -it postgres-source psql -U sourceuser -d sourcedb

psql-dest:
	docker exec -it postgres-dest psql -U destuser -d destdb
