FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Cria usuario nao-root para seguranca do conteiner
RUN adduser --disabled-password --gecos "" appuser

# Instala dependencias em camada separada (aproveitamento de cache)
RUN pip install --no-cache-dir flask

# Copia apenas o codigo necessario com permissao do usuario nao-root
COPY --chown=appuser:appuser app.py .

USER appuser

EXPOSE 8080

CMD ["python", "app.py"]
