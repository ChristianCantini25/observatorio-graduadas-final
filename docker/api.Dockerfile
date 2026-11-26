# Imagen de la API de predicción (FastAPI + modelo empaquetado)
FROM python:3.12-slim

WORKDIR /app

COPY requirements/base.txt requirements/api.txt ./requirements/
RUN pip install --no-cache-dir -r requirements/api.txt

# Código de la API y artefactos del modelo seleccionado
COPY api/ ./api/
COPY artefactos/modelo.joblib artefactos/modelo_info.json ./artefactos/

ENV ARTEFACTOS_DIR=/app/artefactos
WORKDIR /app/api
EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
