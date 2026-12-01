# =============================================================================
# Dockerfile — Imagen del Agente de IA de Arquitectura de Software
# -----------------------------------------------------------------------------
# Decisiones de diseño:
#   1. Base "python:3.11-slim": versión exigida por el proyecto y ligera.
#   2. torch CPU-only: ni Render ni un servidor estándar tienen GPU; evita ~2 GB de CUDA.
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
    HF_HOME=/app/.cache/huggingface \
    OMP_NUM_THREADS=1 \
    TOKENIZERS_PARALLELISM=false \
    MALLOC_ARENA_MAX=2
# Las tres últimas reducen CPU y memoria: Render Free ofrece 0,1 CPU y 512 MB
# (medido: ~444 MB en operación normal con el índice ya construido).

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

# Paso 5: índice vectorial construido EN EL BUILD. En Render el disco es efímero y la
# ingesta en caliente alcanza ~664 MB (más que los 512 MB del plan gratuito); así el
# bot arranca con el índice listo. La huella del corpus coincide, por lo que no
# re-indexa al iniciar. En local, docker-compose monta ./data/chroma_db encima.
RUN python -m src.rag ingest

# Carpetas persistentes (montadas como volúmenes en docker-compose.yml).
RUN mkdir -p /app/data/chroma_db /app/logs \
    && chown -R agente:agente /app

USER agente

# Punto de entrada: bot de Telegram en modo Long Polling. Si la plataforma define
# PORT (Render), src/health.py abre además un healthcheck HTTP en ese puerto.
CMD ["python", "-m", "src.bot"]
