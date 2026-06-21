# Imagem Python com o codigo do projeto
FROM python:3.11-slim

WORKDIR /app

# copia primeiro o que muda pouco (cache de layers)
COPY config.py interface.py ./
COPY base/ ./base/
COPY distribuido/ ./distribuido/

# copia entrypoint e da permissao
COPY distribuido/docker/entrypoint.py /app/entrypoint.py
RUN chmod +x /app/entrypoint.py

# decide papel (master/worker) baseado em env var ROLE
ENTRYPOINT ["python3", "/app/entrypoint.py"]