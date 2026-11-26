# Manual de instalación - Observatorio de Participación Femenina

Este manual explica cómo desplegar la solución completa (MLflow, API y tablero) en una máquina
Linux en la nube, tal como se hizo en AWS EC2. Todo corre en contenedores Docker.

## 1. Requisitos

| Elemento | Detalle |
|---|---|
| Máquina | AWS EC2 Ubuntu 24.04, tipo t3.large (2 vCPU, 8 GB RAM), disco de 30 GB |
| Perfil IAM | `LabInstanceProfile` (permite leer y escribir el bucket S3 de DVC sin claves) |
| Puertos abiertos | 22 (SSH), 5000 (MLflow), 8000 (API), 8501 (tablero) |
| Software | Docker, Docker Compose v2, Git, DVC con soporte S3 |

## 2. Crear la máquina

1. En la consola de AWS, ir a EC2 > Lanzar instancia.
2. Elegir Ubuntu Server 24.04 LTS, tipo t3.large, par de claves `vockey`.
3. En "Configuraciones de red", crear un grupo de seguridad con reglas de entrada TCP para los
   puertos 22, 5000, 8000 y 8501 (origen 0.0.0.0/0).
4. Almacenamiento: 30 GiB gp3.
5. En "Detalles avanzados", perfil de instancia IAM: `LabInstanceProfile`. En "Datos de usuario"
   pegar este script, que instala todas las dependencias al arrancar:

```bash
#!/bin/bash
apt-get update -y
apt-get install -y docker.io docker-compose-v2 git unzip python3-venv
systemctl enable --now docker
usermod -aG docker ubuntu
snap install aws-cli --classic
python3 -m venv /opt/dvc
/opt/dvc/bin/pip install "dvc[s3]"
ln -sf /opt/dvc/bin/dvc /usr/local/bin/dvc
```

6. Lanzar la instancia y conectarse con EC2 Instance Connect (usuario `ubuntu`).
7. Verificar la instalación:

```bash
cloud-init status --wait
docker --version
dvc --version
```

## 3. Obtener el código y los datos

```bash
git clone https://github.com/ChristianCantini25/observatorio-graduadas-final.git
cd observatorio-graduadas-final
dvc pull
```

`dvc pull` descarga desde S3 los Excel originales del SNIES (`data/raw`) y la base procesada
(`data/processed/programas_anio.csv`).

## 4. Levantar MLflow

```bash
sudo docker compose up -d --build mlflow
```

La interfaz queda en `http://<IP-PUBLICA>:5000`.

## 5. (Opcional) Reprocesar datos y reentrenar

Los artefactos del modelo ya están en el repositorio (`artefactos/`). Para regenerarlos:

```bash
# Pipeline de datos: Excel SNIES -> base programa-año
sudo docker compose run --rm entrenamiento python src/datos/procesar.py

# Pipeline de entrenamiento: registra las corridas en MLflow y guarda artefactos/
sudo docker compose run --rm entrenamiento
```

## 6. Levantar la API y el tablero

```bash
sudo docker compose up -d --build api tablero
sudo docker compose ps
```

| Servicio | Dirección |
|---|---|
| Tablero | `http://<IP-PUBLICA>:8501` |
| API (documentación interactiva) | `http://<IP-PUBLICA>:8000/docs` |
| Estado de la API | `http://<IP-PUBLICA>:8000/health` |
| MLflow | `http://<IP-PUBLICA>:5000` |

Prueba rápida de la API desde la terminal:

```bash
curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d '{
  "area_conocimiento": "Ingeniería, arquitectura, urbanismo y afines",
  "nivel_formacion_normalizado": "UNIVERSITARIO",
  "sector_normalizado": "PRIVADO",
  "caracter_institucion": "Universidad",
  "departamento_normalizado": "BOGOTA D C",
  "anio": 2025}'
```

## 7. Operación

| Acción | Comando |
|---|---|
| Ver registros | `sudo docker compose logs -f api tablero` |
| Reiniciar | `sudo docker compose restart` |
| Detener servicios | `sudo docker compose stop` |
| Volver a iniciar | `sudo docker compose start` |

Al terminar, detener la instancia desde la consola de EC2 (Estado de la instancia > Detener). No
terminarla, para poder lanzarla de nuevo. Al reiniciarla cambia la IP pública; los contenedores
se vuelven a iniciar solos (`restart: unless-stopped`).

## 8. Problemas comunes

| Síntoma | Causa y solución |
|---|---|
| El tablero muestra "No fue posible generar la predicción" | La API no está arriba. Revisar `sudo docker compose ps` y `logs api` |
| No abre la página desde el navegador | Falta la regla del puerto en el grupo de seguridad |
| `dvc pull` falla por permisos | La instancia no tiene el perfil `LabInstanceProfile` o la sesión de AWS Academy expiró |
| `permission denied` con docker | Usar `sudo` o cerrar y abrir la sesión para aplicar el grupo docker |
