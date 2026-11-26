# Observatorio de Participación Femenina entre Graduados en Colombia

Producto de datos del curso Despliegue de Soluciones Analíticas (MIAD, Universidad de los Andes).
Autores: Natalia Cantini y Christian Cantini.

**Pregunta de negocio:** ¿qué programas, áreas y territorios debería priorizar el Ministerio de
Educación Nacional para sus acciones de equidad de género en educación superior, según la
diferencia entre la proporción de mujeres observada y la esperada de acuerdo con sus
características académicas, institucionales y geográficas?

## Arquitectura

```
SNIES (Excel 2020-2025) --DVC/S3--> procesar.py --> programas_anio.csv
                                                        |
                                                   entrenar.py  --registra-->  MLflow (5000)
                                                        |
                                                   artefactos/modelo.joblib
                                                        |
                    Tablero Streamlit (8501)  --POST /predict-->  API FastAPI (8000)
```

Todo corre en contenedores Docker orquestados con `docker-compose.yml` en una instancia EC2 de AWS.

## Estructura

| Carpeta | Contenido |
|---|---|
| `src/datos/procesar.py` | Pipeline de datos: une, normaliza y agrega los Excel del SNIES por programa-año |
| `src/modelo/entrenar.py` | Pipeline de entrenamiento: búsqueda en validación, evaluación en prueba, registro en MLflow |
| `api/` | API FastAPI que sirve el modelo (`/health`, `/predict`, `/docs`) |
| `dashboard/` | Tablero Streamlit: descriptivo, observado vs esperado, importancia y simulador |
| `artefactos/` | Modelo seleccionado, métricas, importancias y brechas |
| `docker/` | Dockerfiles de MLflow, entrenamiento, API y tablero |
| `data/` | Datos versionados con DVC (`raw` y `processed`) y GeoJSON de departamentos |
| `tests/` | Pruebas automáticas de la API |
| `notebooks/` | Exploración de la variable objetivo |

## Datos

Graduados de educación superior reportados al SNIES (Ministerio de Educación Nacional), 2020-2025.
Unidad de análisis: programa-año con 15 o más graduados. Variable objetivo: proporción de mujeres.
Los datos crudos y procesados se versionan con DVC en un bucket de Amazon S3.

## Modelo

Partición temporal: entrenamiento 2020-2022, validación 2023 (selección de modelo e
hiperparámetros) y prueba 2024-2025 (evaluación final, sin usarse para elegir). Se comparan
regresión Ridge, Random Forest y Histogram Gradient Boosting, ponderados por número de graduados.

## Instalación y despliegue (resumen)

Requisitos: Docker y Docker Compose, DVC con acceso al bucket S3.

```bash
git clone https://github.com/ChristianCantini25/observatorio-graduadas-final.git
cd observatorio-graduadas-final
dvc pull                                   # descarga data/raw y data/processed
docker compose up -d --build mlflow        # servidor MLflow
docker compose run --rm entrenamiento      # entrena y registra en MLflow
docker compose up -d --build api tablero   # API y tablero
```

- Tablero: `http://<IP>:8501`
- API: `http://<IP>:8000/docs`
- MLflow: `http://<IP>:5000`

El detalle está en `docs/manual_instalacion.md` y el uso del tablero en `docs/manual_usuario.md`.

## Pruebas

```bash
pip install -r requirements/pruebas.txt
pytest tests
```
