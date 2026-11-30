# Tork (ToolExpert AI) — imagem da API + chat web.
# O Ollama roda em outro contêiner (docker-compose.yml) ou na máquina (OLLAMA_HOST).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONIOENCODING=utf-8

WORKDIR /app

# Dependências primeiro (camada reaproveitada enquanto o requirements.txt não mudar)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Código, base de conhecimento, migrações e página de chat
COPY app/ app/
COPY database/ database/
COPY knowledge/ knowledge/
COPY static/ static/
COPY agente.py .

# Usuário sem privilégios; o banco SQLite fica num volume em /app/data
RUN useradd --create-home --uid 10001 tork && mkdir -p /app/data && chown tork:tork /app/data
USER tork
VOLUME ["/app/data"]

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
