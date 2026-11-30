# =============================================================================
# Dockerfile — Imagen del Agente de IA de Arquitectura de Software
# -----------------------------------------------------------------------------
# Decisiones de diseño:
#   1. Base "python:3.11-slim": versión exigida por el proyecto y ligera.
#   2. torch CPU-only: la VM Standard_B2s no tiene GPU; evita ~2 GB de CUDA.
#   3. El modelo de embeddings se descarga EN EL BUILD, así el contenedor
#      arranca sin depender de Internet para Hugging Face.
#   4. Se ejecuta con un usuario sin privilegios (principio de mínimo privilegio).
# =============================================================================
FROM python:3.11-slim

# Variables de entorno del intérprete:
#  - PYTHONDONTWRITEBYTECODE: no genera archivos .pyc dentro del contenedor.
#  - PYTHONUNBUFFERED: los print/logs salen al instante en "docker logs".
#  - HF_HOME: ubicación fija de la caché de modelos de Hugging Face.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    HF_HOME=/app/.cache/huggingface

WORKDIR /app

# Usuario sin privilegios que ejecutará el bot.
RUN useradd --create-home --uid 1000 agente

# Paso 1: torch en variante CPU (se instala antes para que pip no traiga CUDA).
RUN pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu

# Paso 2: resto de dependencias. Se copia solo requirements.txt primero para
# aprovechar la caché de capas de Docker cuando únicamente cambia el código.
COPY requirements.txt .
RUN pip install -r requirements.txt

# Paso 3: pre-descarga del modelo de embeddings all-MiniLM-L6-v2 (~90 MB).
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Paso 4: código fuente y datos base (corpus, banco de ejemplos).
COPY src/ ./src/
COPY data/ ./data/

# Carpetas persistentes (montadas como volúmenes en docker-compose.yml).
RUN mkdir -p /app/data/chroma_db /app/logs \
    && chown -R agente:agente /app

USER agente

# Puerto del healthcheck HTTP (/health). Hugging Face Spaces exige que el contenedor
# responda en su app_port (7860 por defecto). El bot sigue usando Long Polling saliente.
ENV HEALTH_PORT=7860
EXPOSE 7860

# Punto de entrada: bot de Telegram en modo Long Polling (se implementa en Fase 4).
CMD ["python", "-m", "src.bot"]
