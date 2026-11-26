"""Entrenamiento, selección y evaluación del modelo del Observatorio.

Objetivo: estimar la proporción de mujeres esperada de un programa-año a
partir de sus características (área, nivel, sector, carácter, departamento
y año). Cada registro pesa según su número de graduados.

Partición temporal en tres bloques (cada uno con un papel distinto):
    - Entrenamiento: 2020-2022  -> el modelo aprende
    - Validación:    2023       -> se elige modelo e hiperparámetros
    - Prueba:        2024-2025  -> se mide el desempeño final, una sola vez

El modelo ganador se reentrena con 2020-2023 y se evalúa en prueba. Todas
las corridas quedan registradas en MLflow.

Uso:
    python src/modelo/entrenar.py --tracking-uri http://localhost:5000
"""

import argparse
import itertools
import json
from pathlib import Path

import joblib
import mlflow
import mlflow.sklearn
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder


CATEGORICAS = [
    "area_conocimiento",
    "nivel_formacion_normalizado",
    "sector_normalizado",
    "caracter_institucion",
    "departamento_normalizado",
]
NUMERICAS = ["anio"]
VARIABLES = CATEGORICAS + NUMERICAS
OBJETIVO = "prop_mujeres"
PESO = "total"
SEMILLA = 42

# Mallas pequeñas: se priorizan configuraciones razonables y rápidas
CANDIDATOS = {
    "ridge": [{"alpha": a} for a in [0.1, 1.0, 10.0]],
    "random_forest": [
        {"n_estimators": 200, "max_depth": d, "min_samples_leaf": h,
         "n_jobs": -1, "random_state": SEMILLA}
        for d, h in itertools.product([10, 20, None], [5, 20])
    ],
    "hist_gradient_boosting": [
        {"max_iter": it, "learning_rate": lr, "max_leaf_nodes": hojas,
         "random_state": SEMILLA}
        for it, lr, hojas in itertools.product([200, 400], [0.05, 0.1], [15, 31])
    ],
}


# Tipos internos de cada modelo que MLflow debe aceptar al guardarlo
TIPOS_CONFIABLES = {
    "ridge": [],
    "random_forest": ["sklearn.tree._tree.Tree"],
    "hist_gradient_boosting": [
        "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
        "functools.partial",
        "sklearn.utils.validation.check_array",
    ],
}


def construir_pipeline(nombre, params):
    """One-hot para el modelo lineal; ordinal para los modelos de árboles."""
    if nombre == "ridge":
        codificador = OneHotEncoder(handle_unknown="ignore")
        modelo = Ridge(**params)
    elif nombre == "random_forest":
        codificador = OneHotEncoder(handle_unknown="ignore")
        modelo = RandomForestRegressor(**params)
    else:
        codificador = OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1)
        modelo = HistGradientBoostingRegressor(
            categorical_features=list(range(len(CATEGORICAS))), **params
        )

    preprocesamiento = ColumnTransformer(
        [("cat", codificador, CATEGORICAS), ("num", "passthrough", NUMERICAS)]
    )
    return Pipeline([("pre", preprocesamiento), ("modelo", modelo)])


def entrenar(pipe, datos):
    pipe.fit(datos[VARIABLES], datos[OBJETIVO], modelo__sample_weight=datos[PESO])
    return pipe


def evaluar(pipe, datos, prefijo):
    """Métricas ponderadas por graduados y sin ponderar."""
    y, w = datos[OBJETIVO], datos[PESO]
    p = pipe.predict(datos[VARIABLES]).clip(0, 1)
    return {
        f"{prefijo}_mae_pond": mean_absolute_error(y, p, sample_weight=w),
        f"{prefijo}_rmse_pond": mean_squared_error(y, p, sample_weight=w) ** 0.5,
        f"{prefijo}_r2_pond": r2_score(y, p, sample_weight=w),
        f"{prefijo}_mae": mean_absolute_error(y, p),
        f"{prefijo}_r2": r2_score(y, p),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--datos", default="data/processed/programas_anio.csv")
    parser.add_argument("--salida", default="artefactos")
    parser.add_argument("--tracking-uri", default="http://localhost:5000")
    parser.add_argument("--experimento", default="observatorio_participacion_femenina")
    args = parser.parse_args()

    salida = Path(args.salida)
    salida.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(args.datos, encoding="utf-8-sig")
    entrenamiento = df[df["anio"] <= 2022]
    validacion = df[df["anio"] == 2023]
    entrenamiento_final = df[df["anio"] <= 2023]
    prueba = df[df["anio"] >= 2024]
    print(f"Entrenamiento {len(entrenamiento):,} | Validación {len(validacion):,} | "
          f"Prueba {len(prueba):,}")

    mlflow.set_tracking_uri(args.tracking_uri)
    mlflow.set_experiment(args.experimento)

    # 1) Búsqueda: cada candidato se entrena en 2020-2022 y se mide en 2023
    resultados = []
    for nombre, mallas in CANDIDATOS.items():
        for params in mallas:
            with mlflow.start_run(run_name=f"{nombre}"):
                mlflow.set_tags({"fase": "busqueda", "modelo": nombre})
                mlflow.log_params(params)
                mlflow.log_params({"entrenamiento": "2020-2022", "validacion": "2023"})
                pipe = entrenar(construir_pipeline(nombre, params), entrenamiento)
                m = evaluar(pipe, validacion, "val")
                mlflow.log_metrics(m)
                resultados.append({"modelo": nombre, "params": params, **m})
                print(f"{nombre:24s} val_mae_pond={m['val_mae_pond']:.4f} {params}")

    tabla = pd.DataFrame(resultados).sort_values("val_mae_pond")

    # Mejor configuración de cada familia (según validación)
    mejores = tabla.groupby("modelo", sort=False).head(1)
    ganador = mejores.iloc[0]
    print(f"\nModelo seleccionado por validación: {ganador['modelo']}")

    # 2) Las tres familias se reentrenan con 2020-2023 y se miden en prueba.
    #    La prueba solo reporta; la elección ya se hizo con validación.
    filas = []
    for _, fila in mejores.iterrows():
        with mlflow.start_run(run_name=f"final_{fila['modelo']}"):
            seleccionado = fila["modelo"] == ganador["modelo"]
            mlflow.set_tags({"fase": "final", "modelo": fila["modelo"],
                             "seleccionado": str(seleccionado)})
            mlflow.log_params(fila["params"])
            mlflow.log_params({"entrenamiento": "2020-2023", "prueba": "2024-2025"})
            pipe = entrenar(construir_pipeline(fila["modelo"], fila["params"]),
                            entrenamiento_final)
            m = evaluar(pipe, prueba, "test")
            m["val_mae_pond"] = fila["val_mae_pond"]
            mlflow.log_metrics(m)
            filas.append({"modelo": fila["modelo"], "seleccionado": seleccionado,
                          **m, "params": json.dumps(fila["params"])})

            if seleccionado:
                modelo_final = pipe
                mlflow.sklearn.log_model(
                    pipe, name="modelo",
                    registered_model_name="observatorio_participacion_femenina",
                    input_example=prueba[VARIABLES].head(3),
                    # El modelo lo entrenamos nosotros: confiamos en sus árboles
                    skops_trusted_types=TIPOS_CONFIABLES[fila["modelo"]],
                )

    pd.DataFrame(filas).to_csv(salida / "metricas.csv", index=False)
    tabla.assign(params=tabla["params"].map(json.dumps)).to_csv(
        salida / "busqueda_validacion.csv", index=False
    )
    joblib.dump(modelo_final, salida / "modelo.joblib", compress=3)

    # 3) Importancia por permutación sobre prueba (cuánto empeora el MAE)
    imp = permutation_importance(
        modelo_final, prueba[VARIABLES], prueba[OBJETIVO],
        sample_weight=prueba[PESO], scoring="neg_mean_absolute_error",
        n_repeats=5, random_state=SEMILLA, n_jobs=-1,
    )
    pd.DataFrame({
        "variable": VARIABLES,
        "importancia": imp.importances_mean,
        "desv": imp.importances_std,
    }).sort_values("importancia", ascending=False).to_csv(
        salida / "importancia_variables.csv", index=False
    )

    # 4) Observado frente a esperado en prueba (insumo del tablero)
    brechas = prueba[[
        "anio", "institucion", "programa", "nivel_formacion_normalizado",
        "area_conocimiento", "departamento_normalizado", "sector_normalizado",
        "caracter_institucion", "total", "prop_mujeres",
    ]].copy()
    brechas["esperado"] = modelo_final.predict(prueba[VARIABLES]).clip(0, 1)
    brechas["brecha"] = brechas["prop_mujeres"] - brechas["esperado"]
    brechas.to_csv(salida / "observado_vs_esperado.csv", index=False, encoding="utf-8-sig")

    (salida / "modelo_info.json").write_text(json.dumps({
        "modelo": ganador["modelo"],
        "params": ganador["params"],
        "variables": VARIABLES,
        "seleccion": "menor MAE ponderado en validación 2023",
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(pd.DataFrame(filas).drop(columns="params").round(4).to_string(index=False))


if __name__ == "__main__":
    main()
