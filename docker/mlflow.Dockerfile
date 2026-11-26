# Servidor de seguimiento de experimentos MLflow
FROM python:3.12-slim

RUN pip install --no-cache-dir mlflow==3.18.0

EXPOSE 5000

CMD ["mlflow", "server", "--host", "0.0.0.0", "--port", "5000", \
     "--backend-store-uri", "sqlite:////mlflow/mlflow.db", \
     "--artifacts-destination", "/mlflow/artefactos", \
     "--allowed-hosts", "*", "--cors-allowed-origins", "*"]
