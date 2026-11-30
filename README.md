---
title: Agente Arquitectura de Software
emoji: 🏛️
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
short_description: Bot de Telegram con RAG y few-shot dinámico
---

<!-- El bloque YAML de arriba lo exige Hugging Face Spaces (sdk: docker, app_port: 7860). -->

# Agente de IA para Arquitectura de Software

Agente conversacional especializado en **Arquitectura de Software**, construido para la asignatura *Arquitectura de Software (Corte 3)* bajo la modalidad **Ruta 2: Few-Shot Dinámico**.

- **Canal:** responde por **Telegram**.
- **Contenido:** cada respuesta se apoya en un corpus documental (RAG) y **cita documento y sección**.
- **Cálculos:** la disponibilidad y el downtime los resuelve una **herramienta propia y determinista**.
- **Trazas:** toda decisión queda registrada en `logs/traces.jsonl`.

**Repositorio:** https://github.com/dfgaitan83/agente-arquitectura-software

> **Estado:** las 6 fases están completas y verificadas en local, con 403 pruebas, evaluación real, trazas reales e imagen Docker construida y probada. El despliegue en la nube se hace en **Hugging Face Spaces** (contenedor Docker); los pasos están en la [sección 9](#9-despliegue-en-hugging-face-spaces-docker).

## Contenido
1. [Stack tecnológico](#1-stack-tecnológico)
2. [Pipeline de 5 etapas](#2-pipeline-de-5-etapas)
3. [Estructura del repositorio](#3-estructura-del-repositorio)
4. [Módulos](#4-módulos)
5. [Resultados de la evaluación](#5-resultados-de-la-evaluación)
6. [Separación de datos: cero fuga](#6-separación-de-datos-cero-fuga)
7. [Configuración (.env)](#7-configuración-env)
8. [Ejecución local (reproducible)](#8-ejecución-local-reproducible)
9. [Despliegue en Hugging Face Spaces (Docker)](#9-despliegue-en-hugging-face-spaces-docker)
10. [Documentación y decisiones](#10-documentación-y-decisiones)

---

## 1. Stack tecnológico

| Capa | Tecnología |
|------|------------|
| Lenguaje y orquestación | Python 3.11 puro, con flujo explícito `if / elif / else` (sin agentes prefabricados) |
| LLM | DeepSeek `deepseek-chat` vía SDK `openai` (`base_url=https://api.deepseek.com`): clasificador JSON y generador |
| Base vectorial | ChromaDB persistente en `./data/chroma_db` (distancia coseno) |
| Embeddings | `all-MiniLM-L6-v2` (sentence-transformers, CPU local, 384 dimensiones) |
| Extracción | `pypdf` (PDF, por página) y lectura nativa (`.md` por sección, `.txt`) |
| Canal | Telegram Bot API, `python-telegram-bot` 21 (long polling) |
| Despliegue | Contenedor Docker en **Hugging Face Spaces** (SDK Docker, healthcheck en el puerto 7860). Alternativa: docker-compose en una VM |

## 2. Pipeline de 5 etapas

```
Mensaje Telegram ─► src/bot.py (límite de tasa, "escribiendo...", asyncio.to_thread)   ·   hilo aparte: GET /health :7860 → 200 OK
   │
   ▼
[1] CLASIFICACIÓN   deepseek-chat · temperature=0 · response_format=json_object
                    → {"categoria", "operacion", "parametros", "razon"}   (respaldo: conceptual)
   ▼
[2] ENRUTAMIENTO    Agent.plan_route() — if / elif explícito
                    ├─ calculo                         → HERRAMIENTA  src/calculator.py (no consulta el RAG)
                    ├─ conceptual · patron · tradeoff  → RAG          top_k=4 con fuente y sección
                    └─ directo                         → DIRECTO      sin RAG ni herramienta
   ▼
[3] FEW-SHOT        3 ejemplos de data/examples.json de la MISMA categoría (ordenados por Jaccard)
   ▼
[4] GENERACIÓN      [system con reglas de citación] + [3 ejemplos] + [contexto + pregunta] · temperature=0.3
   ▼
[5] TRAZA           logs/traces.jsonl ─► respuesta al usuario
```

## 3. Estructura del repositorio

```
.
├── src/
│   ├── config.py           # Configuración inmutable (dataclass frozen) + require_secrets()
│   ├── calculator.py       # Herramienta: serie, paralelo, k-de-n, downtime (execute() nunca lanza)
│   ├── rag.py              # Lectura PDF/MD/TXT, chunking 800/150, embeddings, ChromaDB, search()
│   ├── prompts.py          # Prompts del clasificador, el generador y la ruta directa
│   ├── fewshot.py          # Etapa 3: carga y selección dinámica de ejemplos
│   ├── traces.py           # Etapa 5: trazas JSONL
│   ├── router.py           # Etapas 1–5: classify, plan_route (if/elif), generate, Agent.answer
│   └── bot.py              # Telegram long polling
├── data/
│   ├── corpus/             # 7 síntesis + adr_dominio/ (3 ADRs) + FUENTES.md (24 referencias)
│   ├── examples.json       # Banco few-shot: 100 ejemplos (25 × 4 categorías)
│   ├── build_examples.py   # Generador reproducible del banco
│   └── chroma_db/          # Índice vectorial (generado, no versionado)
├── eval/
│   ├── eval_rag_dataset.json       # 18 preguntas con documento y sección esperados
│   ├── eval_compare_dataset.json   # 10 preguntas nuevas (cero fuga)
│   ├── metrics.py                  # Hit Rate, MRR, rúbrica C1–C5, detector de fuga
│   ├── evaluate_rag.py · compare_fewshot.py
│   └── results/                    # Informes reales (v1_* = corrida previa a la corrección)
├── tests/                  # 403 pruebas pytest (DeepSeek y Telegram simulados)
├── docs/
│   ├── adr/                # ADR-001 (modelo + few-shot), ADR-002 (RAG), ADR-003 (enrutamiento)
│   ├── GUIA_SUSTENTACION.md
│   └── TRAZAS_EVIDENCIA.md # 13 conversaciones reales + 2 fallos de decisión corregidos
├── logs/                   # traces.jsonl (no versionado) · traces_evidencia.jsonl (versionado)
├── Dockerfile · docker-compose.yml · requirements.txt · .env.example · pytest.ini
```

## 4. Módulos

### Herramienta de cálculo (`src/calculator.py`)

| Operación | Fórmula | Parámetros JSON |
|-----------|---------|-----------------|
| `serie` | $A = \prod A_i$ | `{"availabilities": [0.99, 0.999]}` |
| `paralelo` | $A = 1 - \prod (1 - A_i)$ | `{"availabilities": [0.99, 0.99]}` |
| `k_de_n` | $A = \sum_{i=k}^{n} \binom{n}{i} a^i (1-a)^{n-i}$ | `{"k": 2, "n": 3, "availability": 0.99}` |
| `downtime` | $(1 - A) \cdot 8760$ h, con $A = 1 - 10^{-\text{nueves}}$ | `{"availability": 0.999}` o `{"nines": 3}` |

- **Validación.** Las probabilidades deben estar en $(0, 1]$, las listas no pueden estar vacías y $k$, $n$ deben ser enteros con $1 \le k \le n$. Si llega `99.9`, el error sugiere dividir entre 100.
- **Robustez.** `execute()` devuelve un `CalculationResult` inmutable y nunca tumba el bot.
- **Pruebas.** 100 % de cobertura.

### RAG (`src/rag.py`), ver [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md)
- **Lectura.** Una sección citable por página de PDF (`"Página N"`) o por encabezado `##` (`"Sección N: Título"`).
- **Chunking.** 800 caracteres con 150 de solapamiento, siempre dentro de la sección.
- **Metadatos y IDs.** `source`, `page`, `title`, `chunk_index`, `doc_type`; IDs SHA-1 deterministas.
- **Corpus actual.** 10 documentos, 66 secciones, 94 fragmentos.

### Motor de decisión (`src/router.py`), ver [ADR-003](docs/adr/ADR-003-criterio-logica-decision-y-enrutamiento.md)
- `Agent.answer()` nunca lanza excepciones.
- **Respaldos ante fallas:**
  - clasificador caído → `conceptual`;
  - herramienta con error → pide los datos;
  - RAG caído → declara que no hay contexto;
  - generador caído → mensaje fijo.
- **Inyección de dependencias** mediante `Protocol`: pytest usa `FakeLLM` y `FakeRetriever` y no gasta tokens.

### Few-shot dinámico (`src/fewshot.py` + `data/examples.json`), ver [ADR-001](docs/adr/ADR-001-seleccion-modelo-y-fewshot.md)
- **Banco.** 100 ejemplos, 25 por cada categoría técnica, generados por `data/build_examples.py`:
  - las citas se insertan con la etiqueta exacta del corpus;
  - los cálculos salen de la herramienta.
- **Validación.** `tests/test_examples_bank.py` exige que cada ejemplo cumpla las reglas del generador.
- **Selección.** Ejemplos de la misma categoría, ordenados por Jaccard, N = 3.
- **Modos.** `FEWSHOT_MODE` = `categoria` | `coseno` | `ninguno`.

### Bot (`src/bot.py`)
- Long polling.
- Acción `typing` cada 4 s mientras el pipeline corre en un hilo.
- Límite de 8 mensajes por minuto por usuario.
- División de respuestas en partes de 4096 caracteres.
- `error_handler` global.
- `httpx` en WARNING y `InvalidToken` atrapada sin el token, para no filtrarlo en los logs.
- Servidor HTTP de salud en un hilo daemon (`GET /health` → 200 OK, puerto `HEALTH_PORT` = 7860) para el healthcheck de Hugging Face Spaces.

## 5. Resultados de la evaluación

Todos los números provienen de ejecuciones reales (2026-11-29) y se pueden reproducir con los comandos de la [sección 8](#8-ejecución-local-reproducible).

### 5.1 RAG: Hit Rate @ k=4 ([informe completo](eval/results/rag_eval.md))

Hay acierto si el **documento y la sección** esperados aparecen entre los 4 fragmentos recuperados (18 preguntas, `eval/eval_rag_dataset.json`).

| Métrica | Resultado |
|---------|-----------|
| **Hit Rate @ 4** | **14/18 = 77,8 %** |
| MRR @ 4 | 0,750 (13 de 14 aciertos en la posición 1) |

| Fallo | Diagnóstico ([ADR-002 §5](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md#5-resultado-de-la-evaluación-y-análisis-fase-5)) |
|-------|------|
| RAG-02 (redundancia activa/pasiva) | Sección larga y densa: el término compite con muchos otros conceptos. |
| RAG-11 (capa anticorrupción) | Recuperó la sección **vecina** del mismo documento. |
| RAG-12 (reglas de Vernon) | Un nombre propio aporta poco a un modelo semántico; lo resolvería una búsqueda híbrida con BM25. |
| RAG-15 (aislamiento de la saga) | Recuperó la sección **vecina** del mismo documento. |

Causa común: `all-MiniLM-L6-v2` está entrenado sobre todo en inglés. Las mejoras recomendadas, sin aplicar para no sobreajustar al conjunto de prueba, son búsqueda híbrida, un modelo multilingüe y re-ranking.

### 5.2 Few-shot: con vs. sin ejemplos ([informe](eval/results/compare_fewshot.md) · [respuestas completas](eval/results/compare_fewshot_respuestas.md))

**Diseño controlado.** La misma clasificación, el mismo system prompt y los mismos fragmentos RAG o el mismo resultado de la herramienta (`Agent.plan_route` se ejecuta una vez). La única variable es la inyección de los 3 ejemplos.

**Criterio escrito:** rúbrica de 5 puntos, derivada de las reglas del generador.

| Criterio | Ruta RAG | Ruta HERRAMIENTA |
|----------|----------|------------------|
| C1 anclaje | ≥ 1 cita que coincide con un fragmento recuperado | Disponibilidad exacta de la herramienta |
| C2 fidelidad | 0 citas a secciones no recuperadas | Downtime exacto |
| C3 fuentes | Línea final `Fuentes:` | Ídem |
| C4 extensión | Entre 80 y 250 palabras | Ídem |
| C5 formato | Sin `#`, `**` ni tablas | Ídem |

| Corrida | Sin few-shot | Con few-shot | Hallazgo |
|---------|--------------|--------------|----------|
| v1 ([informe](eval/results/v1_compare_fewshot.md)) | 5,00/5 | **4,60/5** | CMP-03 **copió una cita de CQRS de un ejemplo** que no estaba en su contexto (3 citas inválidas). Los ejemplos de cálculo (37–63 palabras) enseñaron a responder por debajo del mínimo de 80. |
| v2 (corregida) | 5,00/5 | **5,00/5** | 0 citas inválidas. Con few-shot: más citas válidas (3,1 frente a 2,8) y respuestas más concisas (162 frente a 178 palabras). |

**Conclusión.**
- Con un system prompt estricto, el few-shot no mejora el cumplimiento de formato, que ya está en el techo.
- Aporta densidad de citas y concisión.
- Su riesgo real es la **calidad del banco**.
- Limitación: son 10 preguntas y la rúbrica mide formato, no contenido.

### 5.3 Trazas reales ([TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md))

Son 13 conversaciones reales que cubren las 5 categorías (`conceptual` × 4, `patron` × 2, `calculo` × 3, `tradeoff` × 2, `directo` × 2). Incluyen **2 fallos de decisión con su corrección verificada**:
1. **Alucinación de una cita desde un ejemplo few-shot (CMP-03).** Se corrigió con una advertencia en los ejemplos y un recordatorio de citación.
2. **Clasificación de ATAM inconsistente con el banco.** Se corrigió alineando el prompt del clasificador con las etiquetas del banco.

La latencia en caliente va de 2 a 5 s por mensaje (mediana de 3,1 s). El primer mensaje tarda unos 27 s por el arranque en frío.

## 6. Separación de datos: cero fuga

Declaración explícita: **ninguna pregunta usada para evaluar el few-shot aparece en el banco de ejemplos, ni literal ni reformulada.**

| Conjunto | Archivo | Uso | Relación con los otros |
|----------|---------|-----|------------------------|
| Banco few-shot | `data/examples.json` (100) | Se inyecta en el prompt en producción | Los temas de las 10 preguntas de comparación (vista de procesos, regla de dependencia, CQRS en módulos de mucha lectura, Strangler Fig, Bulkhead, CAP en saldos, rendimiento frente a modificabilidad, microservicios en un equipo pequeño, serie 99,95/99,8/99,9, quórum 3-de-5) se **excluyeron** del banco al construirlo. |
| Comparación few-shot | `eval/eval_compare_dataset.json` (10) | Solo evaluación | Verificado automáticamente antes de cada ejecución (`python -m eval.compare_fewshot --only-leakage`): ninguna coincidencia literal, Jaccard máximo de 0,357 (umbral 0,5) y coseno máximo de 0,804 (umbral 0,90). |
| Evaluación RAG | `eval/eval_rag_dataset.json` (18) | Solo recuperación (sin LLM ni few-shot) | Mide el índice, no el generador, así que el banco no interviene. |

- **El detector funciona.** En su primera ejecución encontró una fuga real: CMP-10 frente a CAL-018 (Jaccard 0,50). Se corrigió **el banco**, no la prueba.
- **Regresión.** `tests/test_examples_bank.py::test_no_lexical_leakage_against_compare_dataset` mantiene la garantía léxica en cada `pytest`.

## 7. Configuración (`.env`)

```bash
cp .env.example .env     # completar DEEPSEEK_API_KEY y TELEGRAM_BOT_TOKEN (nunca se versiona)
```

| Variable | Descripción | Por defecto |
|----------|-------------|-------------|
| `DEEPSEEK_API_KEY` | Clave de la API de DeepSeek | *(obligatoria)* |
| `DEEPSEEK_BASE_URL` / `DEEPSEEK_MODEL` | Endpoint y modelo | `https://api.deepseek.com` / `deepseek-chat` |
| `TELEGRAM_BOT_TOKEN` | Token de @BotFather | *(obligatoria)* |
| `CHROMA_PATH` / `CORPUS_PATH` / `CHROMA_COLLECTION` | RAG | `./data/chroma_db` / `./data/corpus` / `arquitectura_software` |
| `EMBEDDING_MODEL` / `RAG_TOP_K` | Embeddings y k | `all-MiniLM-L6-v2` / `4` |
| `EXAMPLES_PATH` / `FEWSHOT_N` / `FEWSHOT_MODE` | Few-shot | `./data/examples.json` / `3` / `categoria` |
| `TRACES_PATH` / `LOG_LEVEL` | Trazas y logs | `./logs/traces.jsonl` / `INFO` |
| `HEALTH_PORT` | Puerto del healthcheck HTTP (`/health`) | `7860` |

Seguridad:
- `.env` está en `.gitignore` y en `.dockerignore`.
- `settings.require_secrets()` detiene el bot si faltan las credenciales.
- Ningún commit contiene claves (verificado con `git diff --cached` antes de cada commit).

## 8. Ejecución local (reproducible)

> Requiere **Python 3.11**. En 3.13 no existen wheels de `torch==2.5.1` ni de `chroma-hnswlib==0.7.6`.

```bash
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git
cd agente-arquitectura-software
py -3.11 -m venv .venv            # Linux/macOS: python3.11 -m venv .venv
.venv\Scripts\activate             # Linux/macOS: source .venv/bin/activate
pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
cp .env.example .env               # y completar las 2 credenciales

pytest -q                          # 403 pruebas (no gasta tokens)
python -m src.rag ingest           # indexa el corpus → 94 fragmentos
python -m src.router "¿Qué disponibilidad tienen dos servidores de 99 % en paralelo?"   # respuesta + traza
python -m src.bot                  # bot de Telegram en long polling

# Evaluación
python data/build_examples.py                  # regenera el banco (determinista)
python -m eval.evaluate_rag                    # Hit Rate @ 4 → eval/results/rag_eval.md
python -m eval.compare_fewshot --only-leakage  # chequeo de fuga (sin tokens)
python -m eval.compare_fewshot                 # con vs. sin few-shot (~30 llamadas a DeepSeek)
```

Con Docker en local: `docker compose up -d --build` y después `docker compose logs -f`.

## 9. Despliegue en Hugging Face Spaces (Docker)

La suscripción de Azure se bloqueó, así que el despliegue en la nube se hace en un **Space de Hugging Face con SDK Docker** (free tier: 2 vCPU y 16 GB de RAM). HF construye el mismo `Dockerfile` que se usa en local.

### Cómo encaja el contenedor en HF Spaces

| Requisito de HF Spaces | Cómo lo cumple el proyecto |
|------------------------|----------------------------|
| El contenedor debe responder en `app_port` | `src/bot.py` inicia `start_health_server(7860)`: un `ThreadingHTTPServer` en un **hilo daemon** que responde `GET /health` y `GET /` con `200 OK`. Arranca **antes** de la ingesta del corpus, así que el puerto responde desde el segundo 2. El long polling de Telegram sigue en el hilo principal y no se ve afectado. |
| Metadatos del Space | Bloque YAML al inicio de este README: `sdk: docker` y `app_port: 7860`. El `Dockerfile` declara `EXPOSE 7860` y `ENV HEALTH_PORT=7860`. |
| Usuario sin privilegios (UID 1000) | El `Dockerfile` ya ejecuta como `agente` (UID 1000), con `/app` y la caché del modelo como propiedad de ese usuario. |
| Credenciales | Se definen como **Secrets** del Space: `DEEPSEEK_API_KEY` y `TELEGRAM_BOT_TOKEN`. Llegan como variables de entorno, las lee `src/config.py` y no hay `.env` en la imagen. |
| HF **no** usa `docker-compose.yml` ni volúmenes | El disco es efímero. En cada arranque, `build_agent()` encuentra el índice vacío y re-indexa el corpus (94 fragmentos, unos 20 s). |

### Pasos

1. **Crear el Space.** En https://huggingface.co/new-space elige SDK **Docker** (plantilla *Blank*) y hardware **CPU basic (free)**.
2. **Configurar los Secrets.** En *Settings → Variables and secrets* agrega `DEEPSEEK_API_KEY` y `TELEGRAM_BOT_TOKEN` como **Secrets**, no como Variables.
3. **Subir el código.** HF pide un *access token* con permiso `write` como contraseña:
   ```bash
   git remote add space https://huggingface.co/spaces/<tu-usuario>/<nombre-del-space>
   git push space main          # HF construye la imagen automáticamente (~10 min la primera vez)
   ```
4. **Verificar:**
   - en la pestaña *Logs* del Space deben aparecer `Servidor de salud escuchando en 0.0.0.0:7860/health`, `Ingesta: 10 archivos, 66 secciones, 94 fragmentos.` y `Application started`;
   - `https://<tu-usuario>-<nombre-del-space>.hf.space/health` debe responder `OK`;
   - `/start` en Telegram debe responder con la presentación del bot.
5. **Actualizar:** `git push origin main && git push space main`.

### Limitaciones conocidas del free tier (para declararlas en la sustentación)
- **Suspensión por inactividad.** HF suspende los Spaces gratuitos que no reciben **tráfico HTTP** durante un tiempo, y el long polling es saliente, así que no cuenta. Mitigación: un monitor externo gratuito (por ejemplo UptimeRobot) que consulte `/health` cada 5 minutos. Conviene revisar la política vigente en la documentación de HF.
- **Trazas efímeras.** `logs/traces.jsonl` se pierde en cada reinicio o rebuild. La evidencia de la entrega está versionada en `logs/traces_evidencia.jsonl`. El almacenamiento persistente de HF es de pago.
- **Arranque en frío.** Cada reinicio re-indexa el corpus (~20 s) antes de atender Telegram. El `/health` responde desde el principio.
- **Salida a Internet.** El bot necesita conectarse a `api.telegram.org` y `api.deepseek.com` por el puerto 443. Si los logs muestran errores de conexión hacia Telegram, la causa está en la red de la plataforma y no en el código.

### Verificación local previa (simulación de HF: sin volúmenes, credenciales como variables de entorno)

```bash
docker compose build
docker run --rm --env-file .env -p 7860:7860 agente-arquitectura:latest
curl http://localhost:7860/health        # → OK
```

Resultado de la simulación (2026-11-30):
- `/health` respondió 200 a los 2 s;
- la ingesta sin volúmenes generó 94 fragmentos;
- `python-telegram-bot` incluía el token completo en el mensaje de `InvalidToken`, así que `src/bot.py` atrapa esa excepción y registra un aviso **sin el token**: 0 apariciones en los logs, verificado.

### Alternativa: VM con Docker (por ejemplo Azure Ubuntu 24.04 `Standard_B2s`)

Si se dispone de una VM, el despliegue es el de `docker-compose.yml`, con volúmenes persistentes y `restart: unless-stopped`:

```bash
# En la VM, con Docker Engine y el plugin compose instalados (docs.docker.com/engine/install/ubuntu):
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git && cd agente-arquitectura-software
cp .env.example .env && nano .env
mkdir -p data/chroma_db logs
docker compose up -d --build && docker compose logs -f
```

## 10. Documentación y decisiones

| Documento | Contenido |
|-----------|-----------|
| [ADR-001](docs/adr/ADR-001-seleccion-modelo-y-fewshot.md) | DeepSeek + few-shot dinámico: alternativas (GPT-4o, LLM local, fine-tuning, zero-shot) y hallazgos v1 frente a v2 |
| [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md) | Chunking 800/150 por sección, MiniLM local, metadatos y análisis del 77,8 % |
| [ADR-003](docs/adr/ADR-003-criterio-logica-decision-y-enrutamiento.md) | Clasificación JSON + `if/elif` frente a agentes autónomos, y el fallo de clasificación de ATAM |
| [TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md) | 13 conversaciones reales y 2 fallos de decisión con su corrección verificada |
| [GUIA_SUSTENTACION.md](docs/GUIA_SUSTENTACION.md) | Recorrido del código fase por fase, preguntas probables y guion de demostración |
| [data/corpus/FUENTES.md](data/corpus/FUENTES.md) | Origen y referencias completas del corpus |
