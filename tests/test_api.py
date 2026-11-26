
"""Pruebas automáticas de la API del Observatorio."""

import sys
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
from main import app  # noqa: E402


client = TestClient(app)

PROGRAMA_VALIDO = {
    "area_conocimiento": "Economía, administración, contaduría y afines",
    "nivel_formacion_normalizado": "ESPECIALIZACIÓN UNIVERSITARIA",
    "sector_normalizado": "OFICIAL",
    "caracter_institucion": (
        "Institución Universitaria/Escuela Tecnológica"
    ),
    "departamento_normalizado": "BOGOTA D C",
    "anio": 2024,
}


def test_health():
    """Verifica que el modelo está disponible."""
    respuesta = client.get("/health")

    assert respuesta.status_code == 200
    assert respuesta.json()["status"] == "ok"


def test_prediccion_valida():
    """Devuelve una proporción entre 0 y 1 y su porcentaje."""
    respuesta = client.post("/predict", json=PROGRAMA_VALIDO)

    assert respuesta.status_code == 200

    datos = respuesta.json()

    assert datos["anio"] == 2024
    assert 0 <= datos["proporcion_esperada"] <= 1
    assert datos["porcentaje_esperado"] == round(
        datos["proporcion_esperada"] * 100, 2
    )


def test_variable_faltante():
    """Rechaza una entrada sin área de conocimiento."""
    entrada = PROGRAMA_VALIDO.copy()
    del entrada["area_conocimiento"]

    respuesta = client.post("/predict", json=entrada)

    assert respuesta.status_code == 422


def test_anio_fuera_de_rango():
    """Rechaza años fuera del período del proyecto."""
    entrada = PROGRAMA_VALIDO.copy()
    entrada["anio"] = 2030

    respuesta = client.post("/predict", json=entrada)

    assert respuesta.status_code == 422


def test_variable_adicional():
    """Rechaza variables ajenas al contrato de la API."""
    entrada = PROGRAMA_VALIDO.copy()
    entrada["variable_inventada"] = "ejemplo"

    respuesta = client.post("/predict", json=entrada)

    assert respuesta.status_code == 422
