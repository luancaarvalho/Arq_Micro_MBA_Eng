FROM python:3.11-slim

# ---------------------------------------------------------
# Dependências básicas
# ---------------------------------------------------------
RUN apt-get update && apt-get install -y curl && apt-get clean

# Instala o UV
RUN curl -LsSf https://astral.sh/uv/install.sh | sh

# Deixa o UV no PATH
ENV PATH="/root/.local/bin:${PATH}"

WORKDIR /app

# ---------------------------------------------------------
# Copia somente o necessário para o loader
# ---------------------------------------------------------

# Pasta "loader-job" (onde está o pyproject, loader.py, api_handler, etc.)
COPY loader-job/ .

# Copia a pasta producer (onde está o loader.py e handlers)
COPY producer/ ./producer/

# Instalamos boto3 no ambiente pelo UV
RUN uv add boto3

# Instala as dependências da aplicação via pyproject.toml
RUN uv sync

# Torna scripts executáveis
RUN chmod +x run-loader.sh bootstrap.sh

CMD ["./run-loader.sh"]
