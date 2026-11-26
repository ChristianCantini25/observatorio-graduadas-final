# Manual de usuario - Observatorio de Participación Femenina

## ¿Para qué sirve?

El tablero ayuda al Viceministerio de Educación Superior y a las secretarías de educación a
decidir **dónde enfocar las acciones de equidad de género** en la educación superior. Compara la
proporción de mujeres que se gradúa en cada programa con la que se esperaría según sus
características (área, nivel, sector, carácter de la institución y departamento). Donde la
proporción observada queda muy por debajo de la esperada, hay una señal para revisar.

## Cómo entrar

Abrir en el navegador `http://<IP-PUBLICA>:8501`. No requiere usuario ni contraseña.

## Partes del tablero

### 1. Filtros (barra lateral izquierda)

Se abre con la flecha `>>` arriba a la izquierda. Permite elegir:

- **Año de referencia:** un año entre 2020 y 2025, o todos.
- **Área de conocimiento, nivel de formación, sector, carácter y departamento:** una o varias
  opciones. Si se deja vacío, se incluyen todas.

Todos los gráficos de la página se actualizan con los filtros.

### 2. Panorama general

Tres indicadores: total de graduados, mujeres graduadas y participación femenina (%) en la
selección. Solo incluye programas con 15 o más graduados en el año.

### 3. Evolución de la participación femenina

Línea con el porcentaje de mujeres por año, de 2020 a 2025.

### 4. Participación por área de conocimiento

Barras ordenadas de mayor a menor. Permite ver rápidamente qué áreas están más masculinizadas
(por ejemplo, ingeniería) o feminizadas (por ejemplo, ciencias de la salud).

### 5. Participación por departamento

Mapa de Colombia coloreado por porcentaje de mujeres (más oscuro = más mujeres) y barras por
departamento. Se puede acercar el mapa con la rueda del mouse y pasar el cursor para ver el valor.

### 6. Participación observada frente a esperada

La parte central para decidir. Usa las predicciones del modelo para 2024 y 2025 (años que el
modelo no vio al entrenar).

- **Barras de brecha** por área, nivel, sector o departamento. Rojo = menos mujeres de las
  esperadas; azul = más de las esperadas.
- **Tabla** con graduados, % observado, % esperado y brecha en puntos porcentuales.
- **Programas con mayor brecha:** lista de programas concretos para revisar.

Cómo leerla: una brecha de -10 puntos significa que el programa tiene 10 puntos porcentuales
menos de mujeres de lo que se esperaría para un programa con sus mismas características.

### 7. ¿Qué variables influyen en las predicciones?

Importancia de cada variable en el modelo. El área de conocimiento es, por mucho, la que más
pesa. Indica capacidad predictiva, no causas.

### 8. Simulador de participación femenina esperada

Para consultar un caso concreto:

1. Elegir área, nivel de formación, sector, carácter de la institución, departamento y año.
2. Clic en **"Calcular participación esperada"**.
3. El tablero envía la consulta a la API del modelo y muestra el porcentaje esperado de mujeres.

Si aparece "No fue posible generar la predicción", la API no está disponible; avisar al
administrador.

## Precauciones al interpretar

- El modelo se equivoca en promedio unos 12 puntos porcentuales por programa (MAE ponderado en
  prueba). Diferencias pequeñas no deben leerse como importantes.
- Una brecha grande es una **señal para revisar**, no una conclusión: puede deberse a errores de
  clasificación en los datos originales o a programas de naturaleza particular.
- Los resultados describen asociaciones, no causas.
