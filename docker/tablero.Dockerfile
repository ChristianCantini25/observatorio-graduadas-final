# Imagen del tablero (Streamlit). No contiene el modelo: lo consume por la API.
FROM python:3.12-slim

WORKDIR /app

COPY requirements/tablero.txt ./requirements/
RUN pip install --no-cache-dir -r requirements/tablero.txt

COPY dashboard/ ./dashboard/
COPY data/geo/ ./data/geo/
COPY data/processed/programas_anio.csv ./data/processed/
COPY artefactos/observado_vs_esperado.csv artefactos/importancia_variables.csv ./artefactos/

EXPOSE 8501

CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]
