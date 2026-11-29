# Agente de IA para Arquitectura de Software

Agente conversacional especializado en **Arquitectura de Software**, construido para la asignatura *Arquitectura de Software (Corte 3)* bajo la modalidad **Ruta 2: Few-Shot Dinámico**. Responde por **Telegram**. Cada respuesta de contenido se apoya en un corpus documental (RAG) y cita documento y página. Los cálculos de disponibilidad los resuelve con una herramienta propia.

**Repositorio:** https://github.com/dfgaitan83/agente-arquitectura-software

```bash
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git
cd agente-arquitectura-software
```

> **Estado:** Fases 1 a 5 completadas (infraestructura, herramienta de cálculo, RAG, motor de decisión, bot de Telegram, banco de 100 ejemplos few-shot y evaluación). Falta la Fase 6: ADRs del agente, guía final y evidencias.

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
│   ├── rag.py            # RAG: lectura PDF/MD/TXT, chunking, embeddings, ChromaDB, búsqueda top-k
│   ├── prompts.py        # Textos de los prompts (clasificador, generador, directo) y categorías
│   ├── fewshot.py        # Etapa 3: carga del banco y selección dinámica de ejemplos
│   ├── traces.py         # Etapa 5: trazas JSONL en logs/traces.jsonl
│   ├── router.py         # Motor de decisión: clasificar → enrutar (if/elif) → few-shot → generar → trazar
│   └── bot.py            # Telegram Long Polling con acción "typing" y límite de tasa
├── data/
│   ├── corpus/           # 7 documentos de síntesis + adr_dominio/ (3 ADRs) + FUENTES.md
│   ├── examples.json     # Banco few-shot: 100 ejemplos (25 × conceptual/patron/calculo/tradeoff)
│   ├── build_examples.py # Generador reproducible del banco (citas exactas + números de la calculadora)
│   └── chroma_db/        # Base vectorial persistente (generada, no versionada)
├── eval/
│   ├── eval_rag_dataset.json      # 18 preguntas con documento/sección esperados
│   ├── eval_compare_dataset.json  # 10 preguntas nuevas (cero fuga respecto al banco)
│   ├── metrics.py                 # Hit Rate, MRR, rúbrica C1–C5, detector de fuga
│   ├── evaluate_rag.py            # Hit Rate @ k=4 → results/rag_eval.md
│   ├── compare_fewshot.py         # Con vs. sin few-shot → results/compare_fewshot.md
│   └── results/                   # Informes generados (v1_* = corrida previa a la corrección)
├── tests/                # pytest: calculator, rag, router, fewshot, traces, bot, config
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
| `FEWSHOT_MODE` | `categoria` \| `coseno` \| `ninguno` | `categoria` |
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

## Motor de decisión (`src/router.py`)

`Agent.answer(query, user_id)` ejecuta las 5 etapas y **nunca lanza excepciones**:

| Etapa | Implementación |
|-------|----------------|
| 1. Clasificación | `classify()` llama a `deepseek-chat` con `temperature=0` y `response_format=json_object`, y devuelve `{"categoria", "operacion", "parametros", "razon"}`. `parse_classification()` valida el JSON. Si el JSON es inválido, la categoría no existe o la API falla, usa `conceptual` como respaldo, para que la respuesta siga anclada al RAG. |
| 2. Enrutamiento | `if category == "calculo"` → `calculator.execute()` · `elif category in RAG_CATEGORIES` → `rag.search(top_k=4)` · `elif category == "directo"` → sin RAG ni herramienta. |
| 3. Few-shot | `FewShotSelector.select()` filtra los ejemplos de la **misma categoría**, los ordena por solapamiento léxico (Jaccard) y toma 3. Modos alternativos: `coseno` (embeddings) y `ninguno` (línea base). |
| 4. Generación | Mensajes `[system, (ejemplo usuario, ejemplo asistente) × 3, contexto + pregunta]` a `deepseek-chat` con `temperature=0.3`. El system prompt exige citar `[Fuente: archivo, sección]`, usar los números exactos de la herramienta y decir "El corpus no cubre este punto" en vez de inventar. |
| 5. Traza | `TraceLogger` añade una línea a `logs/traces.jsonl` con `timestamp`, `user_id`, `query`, `category`, `route_taken`, `tool_input_output`, `fewshot_example_ids`, `rag_sources`, `response`, `latency_seconds`, además de `classifier` y `error`. |

Manejo de errores:
- Si falla el LLM generador, el usuario recibe un mensaje amable y el error queda en la traza.
- Si falla el RAG, el agente sigue sin contexto.
- Las entradas vacías o de más de 2000 caracteres se rechazan sin llamar a la API.

```bash
python -m src.router "¿Cuáles son los estados del patrón Circuit Breaker?"   # respuesta + traza, sin Telegram
```

## Banco few-shot (`data/examples.json`)

El banco tiene 100 ejemplos resueltos, **25 por cada categoría técnica**, con el esquema `{"id", "category", "question", "answer"}`. Los de cálculo añaden `tool_call`. Lo genera `python data/build_examples.py`:
- Las citas se escriben con marcadores (`{A4}`, `{R3_5}`) que el script reemplaza por la etiqueta **exacta** que produce `src/rag.py`. Una prueba verifica que las 75 respuestas de contenido solo citan secciones que existen.
- Las 25 respuestas de cálculo se redactan con la salida **real** de `src/calculator.py`.
- `tests/test_examples_bank.py` exige que cada ejemplo cumpla las reglas del generador: entre 80 y 250 palabras, línea `Fuentes:` y formato Telegram.
- Quedan excluidos a propósito los temas de las 10 preguntas de comparación, para que no haya fuga de datos.

## Evaluación (Fase 5)

```bash
python -m eval.evaluate_rag                    # Hit Rate @ 4 (sin LLM, solo recuperación)
python -m eval.compare_fewshot --only-leakage  # verifica la fuga de datos sin gastar tokens
python -m eval.compare_fewshot                 # con vs. sin few-shot (DeepSeek real, ~30 llamadas)
```

### RAG: Hit Rate @ k=4 ([informe](eval/results/rag_eval.md))

Hay acierto si el documento **y** la sección esperados aparecen entre los 4 fragmentos recuperados.

| Métrica | Resultado |
|---------|-----------|
| Hit Rate @ 4 | **14/18 = 77,8 %** |
| MRR @ 4 | 0,750 |
| Fallos | RAG-02 (redundancia activa/pasiva), RAG-11 (capa anticorrupción → recuperó la sección vecina), RAG-12 (reglas de Vernon), RAG-15 (aislamiento de la saga → recuperó la sección vecina) |

Los fallos se explican porque `all-MiniLM-L6-v2` está entrenado sobre todo en inglés y distingue peor secciones vecinas en español. No se ajustó el sistema al conjunto de prueba.

### Few-shot: con vs. sin ejemplos ([informe](eval/results/compare_fewshot.md), [respuestas](eval/results/compare_fewshot_respuestas.md))

**Diseño.** Se usa la misma clasificación, el mismo system prompt y los mismos fragmentos RAG o el mismo resultado de la herramienta. La **única** variable es la inyección de los 3 ejemplos de la categoría.

**Rúbrica.** Cinco criterios binarios (C1 a C5) derivados de las reglas del generador:
- C1 anclaje: cita válida o número exacto;
- C2 fidelidad: sin citas inventadas o con el downtime exacto;
- C3: línea `Fuentes:`;
- C4: entre 80 y 250 palabras;
- C5: formato Telegram.

**Cero fuga.** Antes de gastar tokens se verifica que ninguna pregunta coincida literalmente con el banco, ni tenga Jaccard ≥ 0,5 o coseno ≥ 0,90 contra él.

| Corrida | Sin few-shot | Con few-shot | Observación |
|---------|--------------|--------------|-------------|
| v1 (banco original) | 5,00/5 | **4,60/5** | El few-shot **empeoró** el resultado: CMP-03 copió una cita de un ejemplo que no estaba en su contexto, y los ejemplos de cálculo (37–63 palabras) enseñaron a responder por debajo del mínimo de 80. |
| v2 (banco y prompt corregidos) | 5,00/5 | **5,00/5** | Sin citas inventadas. Con few-shot hay más citas válidas (3,1 frente a 2,8) y respuestas más concisas (162 frente a 178 palabras). |

**Conclusión honesta.** Con un system prompt estricto, el few-shot no mejora el cumplimiento de formato, que ya está en el techo de la rúbrica. Su valor medible está en la densidad de citas y en la concisión, y su riesgo principal es que un banco de baja calidad contamine las respuestas. El detalle está en la [guía de sustentación](docs/GUIA_SUSTENTACION.md).

## Bot de Telegram (`src/bot.py`)

- **Long polling** (`run_polling`): no necesita dominio, IP pública ni HTTPS.
- **Indicador "escribiendo...".** El pipeline corre en un hilo (`asyncio.to_thread`) mientras una tarea reenvía `ChatAction.TYPING` cada 4 s.
- **Comandos.** `/start`, `/ayuda` y `/help` muestran la presentación; cualquier otro texto va al agente.
- **Protecciones:**
  - límite de 8 mensajes por usuario por minuto;
  - división de respuestas largas en partes de 4096 caracteres;
  - manejador global de errores;
  - logger `httpx` en WARNING, para no imprimir el token del bot.
- **Primer arranque.** Si la base vectorial está vacía, `build_agent()` indexa el corpus automáticamente.

```bash
python -m src.bot             # local
docker compose up -d          # producción (VM Azure)
```

## Pruebas

```bash
pytest -v                                   # 397 pruebas (incluye validación del banco y métricas)
pytest -m "not integration"                 # solo unitarias, sin cargar el modelo (~5 s)
pytest --cov=src --cov-report=term-missing  # cobertura total 87 % (src + eval)
```

Las pruebas del router **no llaman a DeepSeek**: `FakeLLM` devuelve respuestas programadas y registra cada llamada (temperatura, modo JSON y prompt exacto), y `FakeRetriever` reemplaza a ChromaDB. El bot se prueba con `AsyncMock`, sin conectarse a Telegram.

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

La imagen ejecuta `python -m src.bot`. Decisiones de la imagen:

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
- [x] Fase 4: router, few-shot dinámico y bot de Telegram
- [x] Fase 5: banco de 100 ejemplos y scripts de evaluación
- [ ] Fase 6: ADRs, guía de sustentación y evidencias
