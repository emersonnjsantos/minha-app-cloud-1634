FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/app/data

WORKDIR /app

# Cria usuario nao-root e diretorio de dados
RUN adduser --disabled-password --gecos "" appuser && \
    mkdir -p /app/data && \
    chown -R appuser:appuser /app/data

# Instala dependencias em camada separada (aproveitamento de cache)
RUN pip install --no-cache-dir flask

# Copia apenas o codigo necessario com permissao do usuario nao-root
COPY --chown=appuser:appuser app.py simulador_iot.py consumidor.py ./

USER appuser

EXPOSE 8080

CMD ["python", "app.py"]
