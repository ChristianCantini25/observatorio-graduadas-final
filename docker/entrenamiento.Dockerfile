# Contenedor para ejecutar el pipeline de entrenamiento
FROM python:3.12-slim

WORKDIR /app

COPY requirements/base.txt requirements/entrenamiento.txt ./requirements/
RUN pip install --no-cache-dir -r requirements/entrenamiento.txt

COPY src/ ./src/

CMD ["python", "src/modelo/entrenar.py", "--tracking-uri", "http://mlflow:5000"]
