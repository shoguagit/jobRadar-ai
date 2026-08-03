# imagen base — Python 3.12 slim (sin extras innecesarios)
FROM python:3.12-slim

# evita que Python escriba .pyc y bufferize stdout
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# directorio de trabajo dentro del container
WORKDIR /app

# instalar uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# copiar archivos de dependencias primero (cache layer)
COPY pyproject.toml uv.lock ./

# instalar dependencias sin dev dependencies
RUN uv sync --frozen --no-dev

# copiar el código fuente
COPY app/ ./app/
COPY scripts/ ./scripts/

# crear carpetas de datos
RUN mkdir -p data/chroma data/logs

# exponer el puerto
EXPOSE 8000

# comando de arranque
CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]