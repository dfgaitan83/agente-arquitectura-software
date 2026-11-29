# Agente de IA para Arquitectura de Software

Agente conversacional especializado en **Arquitectura de Software**, construido para la asignatura *Arquitectura de Software (Corte 3)* bajo la modalidad **Ruta 2: Few-Shot Dinámico**. Responde por **Telegram**. Cada respuesta de contenido se apoya en un corpus documental (RAG) y cita documento y página. Los cálculos de disponibilidad los resuelve con una herramienta propia.

**Repositorio:** https://github.com/dfgaitan83/agente-arquitectura-software

```bash
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git
cd agente-arquitectura-software
```

> **Estado:** Fases 1, 2 y 3 completadas (infraestructura, herramienta de cálculo y RAG). Los módulos `router` y `bot` se implementan en la Fase 4.

---

## Stack tecnológico

| Capa | Tecnología |
|------|------------|
| Lenguaje / orquestación | Python 3.11 puro, flujo explícito `if / elif / else` (sin agentes prefabricados) |
| LLM | DeepSeek `deepseek-chat` vía SDK `openai` (`base_url=https://api.deepseek.com`) |
| Base vectorial | ChromaDB persistente en `./data/chroma_db` |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers, CPU local) |
| Extracción | `pypdf` (PDF) + lectura nativa (`.md` / `.txt`) |
| Canal | Telegram Bot API, `python-telegram-bot` 21 (Long Polling) |
| Despliegue | Docker + docker-compose en VM Azure Ubuntu 24.04 (`Standard_B2s`) |

## Pipeline de 5 etapas

```
Mensaje Telegram
   │
   ▼
[1] Clasificación (deepseek-chat, temperature=0, JSON)
    → conceptual | patron | calculo | tradeoff | directo
   │
   ▼
[2] Enrutamiento explícito (if / elif)
    ├─ calculo                          → HERRAMIENTA (src/calculator.py)
    ├─ conceptual / patron / tradeoff   → RAG (top_k = 4, con fuente y página)
    └─ directo                          → DIRECTO (sin RAG ni herramienta)
   │
   ▼
[3] Few-Shot dinámico: 3 ejemplos de data/examples.json de la misma categoría
   │
   ▼
[4] Generación final (system prompt + few-shot + contexto RAG / resultado)
   │
   ▼
[5] Traza JSONL en logs/traces.jsonl → respuesta al usuario
```

## Estructura del repositorio

```
.
├── src/                  # Código fuente del agente
│   ├── __init__.py
│   ├── config.py         # Configuración centralizada e inmutable (lee .env)
│   ├── calculator.py     # Herramienta propia: disponibilidad serie/paralelo/k-de-n y downtime
│   └── rag.py            # RAG: lectura PDF/MD/TXT, chunking, embeddings, ChromaDB, búsqueda top-k
├── data/
│   ├── corpus/           # 7 documentos de síntesis + adr_dominio/ (3 ADRs) + FUENTES.md
│   └── chroma_db/        # Base vectorial persistente (generada, no versionada)
├── eval/                 # Datasets y scripts de evaluación (Fase 5)
├── tests/                # pytest: test_calculator.py, test_rag.py
├── docs/adr/             # Architecture Decision Records del agente (Fase 6)
├── logs/                 # Trazas traces.jsonl (generadas, no versionadas)
├── docs/GUIA_SUSTENTACION.md  # Guía para explicar el código en la sustentación
├── pytest.ini            # Configuración de pytest (pythonpath = .)
├── requirements.txt      # Dependencias con versiones fijas
├── .env.example          # Plantilla de variables de entorno (sin secretos)
├── Dockerfile            # Imagen python:3.11-slim + torch CPU + modelo pre-descargado
└── docker-compose.yml    # Servicio con restart: unless-stopped y volúmenes persistentes
```

## Configuración (`.env`)

```bash
cp .env.example .env
# Editar .env y completar DEEPSEEK_API_KEY y TELEGRAM_BOT_TOKEN
```

| Variable | Descripción | Valor por defecto |
|----------|-------------|-------------------|
| `DEEPSEEK_API_KEY` | Clave de la API de DeepSeek | *(obligatoria)* |
| `DEEPSEEK_BASE_URL` | URL compatible con OpenAI | `https://api.deepseek.com` |
| `DEEPSEEK_MODEL` | Modelo clasificador y generador | `deepseek-chat` |
| `TELEGRAM_BOT_TOKEN` | Token de @BotFather | *(obligatoria)* |
| `CHROMA_PATH` | Carpeta de ChromaDB | `./data/chroma_db` |
| `CORPUS_PATH` | Carpeta del corpus | `./data/corpus` |
| `CHROMA_COLLECTION` | Nombre de la colección | `arquitectura_software` |
| `EMBEDDING_MODEL` | Modelo de embeddings | `all-MiniLM-L6-v2` |
| `RAG_TOP_K` | Fragmentos recuperados | `4` |
| `EXAMPLES_PATH` | Banco few-shot | `./data/examples.json` |
| `FEWSHOT_N` | Ejemplos inyectados | `3` |
| `TRACES_PATH` | Archivo de trazas | `./logs/traces.jsonl` |
| `LOG_LEVEL` | Nivel de logging | `INFO` |

`src/config.py` carga estas variables en un `dataclass(frozen=True)` inmutable. Las credenciales se validan al arrancar el bot con `settings.require_secrets()`: si falta alguna, el proceso se detiene con un mensaje claro.

## Herramienta de cálculo (`src/calculator.py`)

Resuelve de forma exacta y determinista los cálculos que el LLM no debe "adivinar":

| Operación (`execute`) | Fórmula | Parámetros JSON |
|-----------------------|---------|-----------------|
| `serie` | $A = \prod A_i$ | `{"availabilities": [0.99, 0.999]}` |
| `paralelo` | $A = 1 - \prod (1 - A_i)$ | `{"availabilities": [0.99, 0.99]}` |
| `k_de_n` | $A = \sum_{i=k}^{n} \binom{n}{i} a^i (1-a)^{n-i}$ | `{"k": 2, "n": 3, "availability": 0.99}` |
| `downtime` | $(1 - A) \cdot 8760$ h/año, con $A = 1 - 10^{-\text{nueves}}$ | `{"availability": 0.999}` o `{"nines": 3}` |

- **Validación.** Las probabilidades deben estar en $(0, 1]$, las listas no pueden estar vacías, $k$ y $n$ deben ser enteros con $1 \le k \le n$ y los nueves deben estar entre 1 y 9. Si llega `99.9`, el error sugiere dividir entre 100.
- **Robustez.** `execute()` nunca lanza excepciones. Devuelve un `CalculationResult` inmutable con `ok`, `inputs`, `output` (disponibilidad, porcentaje y downtime en horas y minutos) y `error`. El bot sigue vivo aunque el clasificador extraiga mal los parámetros.

```python
from src.calculator import execute
execute("k_de_n", {"k": 2, "n": 3, "availability": 0.99}).to_dict()
# {'ok': True, 'operation': 'k_de_n', ..., 'output': {'availability': 0.999702, ...}, 'error': None}
```

## Sistema RAG (`src/rag.py`)

| Paso | Implementación |
|------|----------------|
| Lectura | PDF: una sección por página (`"Página N"`, vía `pypdf`). Markdown: una sección por encabezado `##` (`"Sección N: Título"`). TXT: una sección. `FUENTES.md` no se indexa. |
| Chunking | Ventanas de 800 caracteres con 150 de solapamiento, cortando en espacios y **dentro** de cada página o sección, para que cada fragmento conserve una cita exacta. |
| Metadatos | `source` (ruta relativa del archivo), `page` (página o sección), `title`, `chunk_index`, `doc_type`. |
| Embeddings | `all-MiniLM-L6-v2` normalizados (384 dimensiones). Se vectoriza "encabezado de sección + texto". |
| Índice | ChromaDB persistente con distancia coseno. Los IDs son deterministas (SHA-1 de fuente\|página\|índice). |
| Búsqueda | `RagIndex.search(query, top_k=4)` devuelve `RetrievedChunk` (texto, fuente, página, `score` = similitud coseno). |

```bash
python -m src.rag ingest                                         # Indexa data/corpus → 94 fragmentos
python -m src.rag search "¿Cuáles son los estados de un circuit breaker?"
# [1] score=0.66 | patrones_sistemas_distribuidos.md | Sección 4: Circuit Breaker (cortocircuito)
```

En Docker: `docker compose run --rm agente python -m src.rag ingest`. El índice queda en el volumen `./data/chroma_db`.

**Corpus** (`data/corpus/`, detalle en [`FUENTES.md`](data/corpus/FUENTES.md)):
- Documentos de síntesis propios en español, cada uno con sus fuentes bibliográficas reales:
  - atributos de calidad y tácticas (Bass, Clements y Kazman);
  - disponibilidad y SLAs (Google SRE);
  - vistas 4+1 y C4;
  - SOLID y DDD;
  - estilos arquitectónicos;
  - patrones distribuidos (CQRS, Saga, Circuit Breaker);
  - trade-offs, ATAM y CAP/PACELC.
- 3 ADRs del dominio (`adr_dominio/`) sobre el sistema ficticio "PedidosUni":
  - monolito modular frente a microservicios;
  - saga orquestada;
  - Circuit Breaker en la pasarela de pagos.

**Verificación preliminar.** Con 14 preguntas de prueba, el documento y la sección esperados aparecen en el top-4 en 12 de ellas (86 %). Los 2 fallos se deben a que MiniLM está entrenado sobre todo en inglés: distingue peor secciones muy parecidas en español. La evaluación formal (18 preguntas, Hit Rate @ k=4) se hace en la Fase 5.

## Pruebas

```bash
pytest -v                                   # 93 pruebas (calculadora + RAG)
pytest -m "not integration"                 # solo unitarias, sin cargar el modelo
pytest --cov=src --cov-report=term-missing  # calculator 100 %, rag 91 % (solo falta la CLI)
```

## Ejecución local (sin Docker)

> Requiere **Python 3.11**. En Python 3.13 no existen wheels de `torch==2.5.1` ni de `chroma-hnswlib==0.7.6`.

```bash
py -3.11 -m venv .venv        # Linux: python3.11 -m venv .venv
# Windows: .venv\Scripts\activate    |    Linux: source .venv/bin/activate
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
python -c "from src.config import settings; print(settings.deepseek_model, settings.rag_top_k)"
```

## Ejecución con Docker

```bash
docker compose build          # Construye la imagen (incluye el modelo de embeddings)
docker compose up -d          # Levanta el bot en segundo plano
docker compose logs -f        # Sigue los logs
docker compose down           # Detiene el servicio
```

La imagen ejecuta `python -m src.bot`, que se implementa en la Fase 4. Decisiones de la imagen:

- **torch CPU-only.** La VM `Standard_B2s` no tiene GPU, así que no se descargan ~2 GB de CUDA.
- **Modelo de embeddings pre-descargado en el build.** El contenedor arranca sin depender de Hugging Face.
- **Usuario sin privilegios (`agente`, UID 1000).** Aplica el principio de mínimo privilegio.
- **`restart: unless-stopped`.** El bot se levanta solo tras caídas o reinicios de la VM, para operar 24/7.
- **Volúmenes.** `./data/chroma_db` y `./logs` persisten entre reconstrucciones. `./data/corpus` se monta en solo lectura para re-indexar sin reconstruir.

## Despliegue en Azure

*(Se documenta en detalle en la Fase 6.)*

## Hoja de ruta

- [x] Fase 1: infraestructura base y contenedores
- [x] Fase 2: herramienta de cálculo (`src/calculator.py`) + pruebas
- [x] Fase 3: sistema RAG (`src/rag.py`) + corpus
- [ ] Fase 4: router, few-shot dinámico y bot de Telegram
- [ ] Fase 5: banco de 100 ejemplos y scripts de evaluación
- [ ] Fase 6: ADRs, guía de sustentación y evidencias
