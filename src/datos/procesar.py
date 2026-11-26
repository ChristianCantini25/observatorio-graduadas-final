"""Pipeline de datos del Observatorio de Participación Femenina.

Lee los archivos anuales de graduados del SNIES (2020-2025), los unifica,
normaliza categorías y construye la base programa-año que usan el modelo
y el tablero.

Pasos:
    1. Lee cada Excel y detecta la fila de encabezados (cambia entre años).
    2. Renombra columnas a nombres estándar.
    3. Normaliza departamento, nivel de formación, sector y sexo.
    4. Suma los dos semestres y separa graduados por sexo.
    5. Calcula la proporción de mujeres por programa-año.
    6. Aplica el umbral mínimo de 15 graduados.

Uso:
    python src/datos/procesar.py --entrada data/raw --salida data/processed
"""

import argparse
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd


UMBRAL_GRADUADOS = 15
ANIOS = range(2020, 2026)

# Nombre estándar -> posibles nombres de la columna en los archivos SNIES
ALIAS_COLUMNAS = {
    "institucion": ["INSTITUCION DE EDUCACION SUPERIOR (IES)"],
    "sector": ["SECTOR IES", "SECTOR"],
    "caracter_institucion": ["CARACTER IES", "CARACTER"],
    "departamento": ["DEPARTAMENTO DE OFERTA DEL PROGRAMA"],
    "programa": ["PROGRAMA ACADEMICO"],
    "nivel_formacion": ["NIVEL DE FORMACION"],
    "area_conocimiento": ["AREA DE CONOCIMIENTO"],
    "sexo": ["SEXO", "ID SEXO"],
    "anio": ["ANO", "AÑO"],
    "semestre": ["SEMESTRE"],
    "graduados": ["GRADUADOS"],
}

LLAVES = [
    "anio",
    "institucion",
    "sector_normalizado",
    "caracter_institucion",
    "departamento_normalizado",
    "programa",
    "nivel_formacion_normalizado",
    "area_conocimiento",
]


def sin_tildes(texto):
    """Mayúsculas, sin tildes y con espacios simples."""
    texto = unicodedata.normalize("NFKD", str(texto))
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return " ".join(texto.upper().split())


def normalizar_departamento(texto):
    """'Bogotá, D.C.' y 'Bogotá D.C.' quedan como 'BOGOTA D C'."""
    texto = re.sub(r"[^A-Z0-9]+", " ", sin_tildes(texto))
    return " ".join(texto.split())


def normalizar_nivel(texto):
    """Unifica variantes de escritura del nivel de formación."""
    texto = " ".join(str(texto).upper().split())
    return EQUIVALENCIAS_NIVEL.get(sin_tildes(texto), texto)


# Variantes detectadas en los archivos -> categoría única
EQUIVALENCIAS_NIVEL = {
    "UNIVERSITARIA": "UNIVERSITARIO",
    "UNIVERSITARIO": "UNIVERSITARIO",
    "ESPECIALIZACION UNIVERSITARIA": "ESPECIALIZACIÓN UNIVERSITARIA",
    "ESPECIALIZACION TECNICO PROFESIONAL": "ESPECIALIZACIÓN TÉCNICO PROFESIONAL",
    "ESPECIALIZACION TECNOLOGICA": "ESPECIALIZACIÓN TECNOLÓGICA",
    "ESPECIALIZACION MEDICO QUIRURGICA": "ESPECIALIZACIÓN MÉDICO QUIRÚRGICA",
    "ESPECIALIZACION MEDICO QUIRURGICO": "ESPECIALIZACIÓN MÉDICO QUIRÚRGICA",
    "MAESTRIA": "MAESTRÍA",
    "DOCTORADO": "DOCTORADO",
    "TECNOLOGICA": "TECNOLÓGICO",
    "TECNOLOGICO": "TECNOLÓGICO",
    "FORMACION TECNICA PROFESIONAL": "FORMACIÓN TÉCNICA PROFESIONAL",
    "TECNICA PROFESIONAL": "FORMACIÓN TÉCNICA PROFESIONAL",
}


def normalizar_sector(texto):
    """Deja solo dos categorías: OFICIAL y PRIVADO."""
    texto = sin_tildes(texto)
    return "OFICIAL" if texto.startswith(("OFICIAL", "PUBLIC")) else "PRIVADO"


def normalizar_sexo(texto):
    texto = sin_tildes(texto)
    if texto.startswith(("MUJER", "FEMEN")):
        return "mujeres"
    if texto.startswith(("HOMBRE", "MASCU")):
        return "hombres"
    return "no_binario"


def leer_anio(ruta):
    """Lee un Excel anual buscando la fila donde está 'GRADUADOS'."""
    crudo = pd.read_excel(ruta, sheet_name=None, header=None, dtype=str)

    for hoja in crudo.values():
        for fila in range(min(30, len(hoja))):
            valores = [sin_tildes(v) for v in hoja.iloc[fila].fillna("")]
            if "GRADUADOS" in valores:
                datos = hoja.iloc[fila + 1:].copy()
                datos.columns = valores
                return renombrar(datos, ruta)

    raise ValueError(f"No se encontró la fila de encabezados en {ruta}")


def renombrar(datos, ruta):
    columnas = {}
    for estandar, alias in ALIAS_COLUMNAS.items():
        encontrada = next(
            (sin_tildes(a) for a in alias if sin_tildes(a) in datos.columns),
            None,
        )
        if encontrada is None:
            raise ValueError(f"Falta la columna '{estandar}' en {ruta}")
        columnas[encontrada] = estandar

    datos = datos[list(columnas)].rename(columns=columnas)
    return datos.dropna(subset=["graduados", "programa"])


def construir_base(carpeta_raw):
    """Une los seis años en una tabla con una fila por registro SNIES."""
    partes = []
    for anio in ANIOS:
        ruta = next(Path(carpeta_raw).glob(f"*{anio}*.xls*"), None)
        if ruta is None:
            raise FileNotFoundError(f"No hay archivo para {anio} en {carpeta_raw}")
        tabla = leer_anio(ruta)
        tabla["anio"] = anio
        partes.append(tabla)
        print(f"{anio}: {len(tabla):,} registros ({ruta.name})")

    df = pd.concat(partes, ignore_index=True)

    df["graduados"] = pd.to_numeric(df["graduados"], errors="coerce")
    df = df[df["graduados"] > 0].copy()
    df["graduados"] = df["graduados"].astype(int)

    for col in ["institucion", "programa", "caracter_institucion", "area_conocimiento"]:
        df[col] = df[col].astype(str).str.split().str.join(" ")

    df["departamento_normalizado"] = df["departamento"].map(normalizar_departamento)
    df["nivel_formacion_normalizado"] = df["nivel_formacion"].map(normalizar_nivel)
    df["sector_normalizado"] = df["sector"].map(normalizar_sector)
    df["grupo_sexo"] = df["sexo"].map(normalizar_sexo)
    return df


def agregar_programa_anio(df):
    """Suma semestres y pivota por sexo: una fila por programa-año."""
    tabla = (
        df.pivot_table(
            index=LLAVES,
            columns="grupo_sexo",
            values="graduados",
            aggfunc="sum",
            fill_value=0,
        )
        .reset_index()
    )
    for col in ["mujeres", "hombres", "no_binario"]:
        if col not in tabla:
            tabla[col] = 0

    tabla["total"] = tabla[["mujeres", "hombres", "no_binario"]].sum(axis=1)
    tabla["prop_mujeres"] = tabla["mujeres"] / tabla["total"]
    return tabla[tabla["total"] > 0].copy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--entrada", default="data/raw")
    parser.add_argument("--salida", default="data/processed")
    args = parser.parse_args()

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)

    registros = construir_base(args.entrada)
    todos = agregar_programa_anio(registros)
    base = todos[todos["total"] >= UMBRAL_GRADUADOS].copy()

    base.to_csv(salida / "programas_anio.csv", index=False, encoding="utf-8-sig")

    resumen = {
        "registros_snies": int(len(registros)),
        "graduados_snies": int(registros["graduados"].sum()),
        "programa_anio_todos": int(len(todos)),
        "programa_anio_umbral": int(len(base)),
        "umbral_graduados": UMBRAL_GRADUADOS,
        "pct_registros_excluidos": round(1 - len(base) / len(todos), 4),
        "pct_graduados_conservados": round(base["total"].sum() / todos["total"].sum(), 4),
        "prop_mujeres_global": round(base["mujeres"].sum() / base["total"].sum(), 4),
    }
    (salida / "resumen_procesamiento.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
