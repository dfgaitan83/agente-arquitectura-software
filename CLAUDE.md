# CLAUDE.md — Especificación Completa del Proyecto: Agente de IA para Arquitectura de Software

## 0. Protocolo Obligatorio de Auto-Marcación y Control de Progreso
Este archivo funciona como la **única fuente de verdad del estado del proyecto**. Como tengo el tiempo limitado para entregar y sustentar, debes cumplir estas reglas estrictamente al finalizar cada fase o sub-tarea:

1. **Auto-chuleo inmediato:** Apenas termines y verifiques una tarea o fase, **DEBES editar este mismo archivo `CLAUDE.md`** cambiando `- [ ]` por `- [x]`, agregando al lado la etiqueta `[COMPLETADO]` y listando brevemente los archivos creados/modificados.
2. **Actualización del puntero de estado:** Inmediatamente después de chulearte una fase, actualiza el bloque `ESTADO ACTUAL DEL PROYECTO` (más abajo) indicando cuál fase acaba de terminar y cuál es exactamente la siguiente que debes ejecutar.
3. **Regla de no-chuleo sin verificación:** Está **PROHIBIDO** marcar `- [x]` una tarea si el código tiene errores de sintaxis, si no has ejecutado una verificación básica (ej. importar el módulo o correr `pytest`) o si olvidaste actualizar la documentación (`README.md`, ADRs o `GUIA_SUSTENTACION.md`).
4. **Reporte de cierre por fase:** Al terminar cada fase, muéstrame un resumen corto de 3 líneas con: (a) qué archivos quedaron listos, (b) qué se chuleó en `CLAUDE.md`, y (c) el comando exacto para probarlo o confirmar el paso a la siguiente fase.

### ESTADO ACTUAL DEL PROYECTO (Actualizar automáticamente al cerrar cada fase)
- **Última fase completada:** Fase 6 — Consolidación de Documentación y ADRs (2026-11-29). **Las 6 fases de construcción están completas.**
- **Siguiente acción obligatoria:** Ninguna de construcción. **Proyecto completo y desplegado.** Antes de sustentar, revisar el checklist de `docs/GUIA_SUSTENTACION.md`.
- **Repositorio:** https://github.com/dfgaitan83/agente-arquitectura-software (rama `main`; Fases 1 a 6 subidas).
- **Credenciales:** `.env` creado con `DEEPSEEK_API_KEY` y `TELEGRAM_BOT_TOKEN` (ignorado por git y por `.dockerignore`).
- **Entorno local:** `.venv` con Python 3.11.9 (instalado con winget en `%LOCALAPPDATA%\Programs\Python\Python311`). El Python 3.11 de la Microsoft Store está roto y Python 3.13 no tiene wheels de `torch==2.5.1` ni de `chroma-hnswlib`.
- **Despliegue productivo actual (2026-11-30): Render.com**, Web Service Docker con el mismo `Dockerfile` (`render.yaml`, `autoDeploy` desde `main`), mantenido despierto por un cron externo que consulta `/health` cada 5 min. Verificado: `https://agente-arquitectura-software.onrender.com/health` → 200 `{"status": "ok"}`. Docker Desktop local quedó solo como entorno de desarrollo (no ejecutarlo a la vez: 409 Conflict).
- **Entrega a la docente (2026-11-30):** README §9.1 "Guía de despliegue para la docente" (credenciales propias, advertencia 409, `chown 1000:1000`, comprobaciones) y README §11 "Documentos usados por el agente" (19 documentos del corpus, banco de ejemplos y datasets). Cifras de 391 fragmentos aclaradas como históricas (actual: 1557).
- **Historial del despliegue local:** contenedor Docker aislado en Docker Desktop, con `docker compose up -d --build` (migrable sin cambios a cualquier VM Linux).
  - Azure bloqueó la suscripción y Hugging Face Spaces con Docker exige pago, así que se revirtió el healthcheck HTTP del puerto 7860.
  - Verificado: `RestartPolicy=unless-stopped`; logs `Application started` sin errores; consulta real dentro del contenedor → `calculo`/`HERRAMIENTA`, `error=None`.
- **Ampliación del corpus (2026-11-30):** 5 documentos nuevos del temario. El corpus pasó a 15 archivos, 163 secciones y 191 fragmentos; `FUENTES.md` tiene ahora 41 referencias.
  - `src/rag.py`: soporte de `###` ("Sección N.M: Padre › Subtítulo") y re-indexación automática por huella SHA-256 del corpus.
  - `src/prompts.py`: categorías del clasificador ampliadas (Zero Trust caía en `directo`).
  - Verificación del temario (`eval/verify_temario.py`): 12/12 en el top-4 y 0 "no cubre".
  - Evaluación formal: 72,2 % / MRR 0,597 (antes 77,8 % / 0,750), por el solapamiento temático; documentado en ADR-002 §7.
- **PDFs oficiales (2026-11-30):** el corpus quedó en 18 archivos, 210 secciones y 391 fragmentos; **todo en español** (requisito del autor, verificado por `tests/test_corpus_idioma.py`).
  - Añadidos: CISA *Modelo de madurez de confianza cero v2.0* (ES, dominio público), el artículo "Norma ISO/IEC 25000" (Revista TIA, acceso abierto) y `04_compendio_estandares_diseno_arquitectonico.md`.
  - NIST SP 800-207 y AWS Well-Architected se descartaron por estar en inglés: no se recuperaban nunca y AWS bajaba el Hit Rate a 66,7 %.
  - `rag.py`: el título del PDF sale del nombre del archivo y se antepone a cada página al vectorizar.
  - Resultado: evaluación formal 72,2 % / MRR 0,597; temario 12/12 y 0 "no cubre"; `pytest` → 428 passed.
- **Presentación y auditoría en Telegram (2026-11-30):**
  - `src/telegram_format.py`: HTML seguro con `html.escape`, citas como `[n]` y bloque "📚 Fuentes consultadas", nombres de archivo en `<code>`.
  - Comandos `/evidencia` (fragmentos literales y enlace a GitHub con ancla), `/fuentes` y `/fuente <archivo>` (archivo real, con protección contra path traversal).
  - Prompt y banco: citas agrupadas por párrafo (las repetidas bajaron de 25 % a 4 %).
  - Evaluación sin pérdida (5,00/5); `pytest` → 481 passed y 1 skipped (symlink en Windows).
- **Render.com (2026-11-30):**
  - `src/health.py`: healthcheck en `$PORT`, solo si existe, en un hilo daemon, iniciado antes de `build_agent()`.
  - `Dockerfile`: índice construido en el build y variables de bajo consumo.
  - `render.yaml`: sin secretos.
  - Memoria medida: ingesta 664 MB, operación 444 MB (límite de 512 MB).
  - `pytest` → 500 passed y 1 skipped.
  - Pendiente del autor: crear el servicio en Render, configurar un monitor de `/health` cada 5 min y no ejecutar el bot en local a la vez (409 Conflict).
- **Libro de Reynoso y Kicillof (UBA, 2004) añadido al corpus:** `introduccion-a-la-arquitectura-de-software.pdf` (245 págs., 1166 fragmentos), con crédito completo en `FUENTES.md` [44].
  - Corpus: 19 archivos y 1557 fragmentos.
  - Recuperación: libro 5/5 en la posición 1 para sus temas; temario 12/12; evaluación formal 66,7 % (antes 72,2 %).
- **Credenciales:** rotadas el 2026-11-30 (nueva API key de DeepSeek y nuevo token de Telegram) y verificadas en el contenedor. `.env` sigue ignorado por git y por `.dockerignore`.
- **Pendientes del usuario:**
  1. Enviar a la docente el link del repositorio, indicándole que use su propia `DEEPSEEK_API_KEY` y su propio bot de @BotFather (README §9.1).
  2. Mantener activo el cron que consulta `/health` en Render.
  3. Las credenciales nuevas también se compartieron por chat: conviene rotarlas una vez más después de la sustentación.

---

## 1. Contexto Académico y Objetivo del Proyecto
Este proyecto es una actividad individual para la asignatura **Arquitectura de Software** (Corte 3). El objetivo es construir, evaluar y desplegar un **Agente de IA especializado en Arquitectura de Software** bajo la modalidad **Ruta 2: Few-Shot Dinámico**.

El proyecto será sometido a una **sustentación técnica individual en vivo** donde debo explicar el código **línea por línea** y demostrar el agente funcionando 24/7 en producción desde un servidor remoto. Por lo tanto, la prioridad máxima es **claridad arquitectónica, código limpio/modular en Python puro y documentación exhaustiva sincronizada con el código**.

---

## 2. Arquitectura del Sistema y Stack Tecnológico (Decisiones Cerradas)
No propongas ni cambies ninguna de estas herramientas. Este es el stack definitivo seleccionado por eficiencia, bajo costo operativo y facilidad de explicación:

1. **Lenguaje y Orquestación:** `Python 3.11` puro.
   - **Prohibición estricta:** NO usar funciones de agentes prefabricados ni grafos automáticos (`AgentExecutor`, `create_tool_calling_agent`, `LangGraph`, `OpenClaw`, `Hermes`). La lógica de decisión debe ser un flujo explícito (`if / elif / else`) escrito por nosotros para poder explicarlo línea por línea.
2. **Modelo de Lenguaje (LLM):** `DeepSeek API` (modelo `deepseek-chat`) consumido mediante el SDK oficial `openai` de Python (`base_url="https://api.deepseek.com"`).
   - Cumple dos funciones separadas en el flujo: (a) **Clasificador de intención** (salida JSON estructurada) y (b) **Generador de respuesta final** (redactando estrictamente sobre el contexto recuperado + ejemplos *few-shot*).
3. **Sistema RAG (Recuperación Aumentada por Generación):**
   - **Base Vectorial:** `ChromaDB` persistente en disco (`./data/chroma_db`).
   - **Embeddings:** Modelo local gratuito `all-MiniLM-L6-v2` mediante `sentence-transformers` (corre en CPU sin consumir API).
   - **Extracción de documentos:** `pypdf` para PDFs y lectura nativa para archivos `.md` / `.txt`.
   - **Regla de metadatos:** Cada fragmento (*chunk*) indexado DEBE guardar obligatoriamente `source` (nombre del documento/estándar) y `page` (número de página o sección exacta). El agente tiene prohibido responder con su conocimiento paramétrico; toda respuesta de contenido debe basarse en los fragmentos recuperados y citar documento + página/sección.
4. **Herramienta de Cálculo Propia (`src/calculator.py`):**
   - Implementa cálculos matemáticos del dominio de Arquitectura de Software: **Disponibilidad Compuesta de Sistemas** (topologías en **serie**, en **paralelo** y **redundancia $k$-de-$n$**), además del cálculo de **tiempo de inactividad anual esperado (downtime)** en horas/minutos según los "nueves" de disponibilidad.
   - Debe validar rigurosamente sus entradas (probabilidades estrictamente en el intervalo $(0, 1]$, listas no vacías, $1 \le k \le n$ enteros) y manejar casos límite devolviendo errores descriptivos sin romper la ejecución del bot.
5. **Canal de Mensajería (`src/bot.py`):**
   - **Telegram Bot API** usando la librería `python-telegram-bot` (versión 20+ asíncrona) en modo **Long Polling**. No requiere dominio, IP pública fija ni certificados SSL/HTTPS. Debe enviar la acción `typing` mientras procesa.
6. **Infraestructura y Despliegue:**
   - **Servidor (final):** **Render.com**, Web Service Docker con el mismo `Dockerfile` (`render.yaml`). El plan original era una VM de Azure (`Standard_B2s`), pero **Azure no se utilizó**: la suscripción se bloqueó.
   - **Contenerización:** `Dockerfile` + `docker-compose.yml` con política `restart: unless-stopped` y volúmenes persistentes para `./data/chroma_db` y `./logs`.

---

## 3. Funcionamiento Detallado del Pipeline (Flujo de Ejecución)
Cada mensaje que un usuario envía por Telegram debe atravesar exactamente estas 5 etapas trazables:

1. **Etapa 1 — Clasificación de la Consulta:**
   - Se envía la pregunta a `deepseek-chat` con `temperature=0` para clasificarla en una de estas **5 categorías exactas** (devolviendo JSON válido):
     - `conceptual`: Definiciones, fundamentos de atributos de calidad, tácticas arquitectónicas, vistas (4+1, C4), principios SOLID/DDD.
     - `patron`: Selección o comparación de estilos y patrones arquitectónicos (Microservicios, Monolito Modular, Event-Driven, CQRS, Hexagonal, Layered, Saga, Circuit Breaker).
     - `calculo`: Cualquier solicitud que implique calcular disponibilidad en serie, paralelo, redundancia $k$-de-$n$ o downtime de componentes. (El clasificador también extrae los parámetros numéricos estructurados en JSON para pasarlos a la herramienta).
     - `tradeoff`: Evaluación de compromisos (*trade-offs*) y puntos de sensibilidad entre atributos de calidad (ej. latencia vs. consistencia fuerte, escalabilidad vs. complejidad operativa, disponibilidad vs. costo).
     - `directo`: Saludos, agradecimientos o preguntas fuera del dominio de arquitectura de software.
2. **Etapa 2 — Enrutamiento Explícito (`if / elif`):**
   - Si `categoria == "calculo"`: se invoca `src/calculator.py` con los parámetros extraídos. NO se consulta el RAG.
   - Si `categoria in ["conceptual", "patron", "tradeoff"]`: se consulta `src/rag.py` recuperando los `top_k = 4` fragmentos más relevantes con su documento y página.
   - Si `categoria == "directo"`: se prepara una respuesta breve directa (o aclaración de alcance si está fuera de tema) sin gastar RAG ni herramienta.
3. **Etapa 3 — Selección de Few-Shot Dinámico (`data/examples.json`):**
   - El sistema lee el banco `data/examples.json` (que contiene **al menos 100 ejemplos resueltos** etiquetados por categoría: mínimo 25 por cada una de las 4 categorías técnicas).
   - Filtra únicamente los ejemplos que coinciden con la `categoria` clasificada y selecciona los `N = 3` más pertinentes (usando coincidencia por categoría como criterio activo obligatorio; opcionalmente se puede implementar un segundo modo por similitud coseno para comparar ambos en la evaluación).
   - Los pesos del LLM no cambian; cambia dinámicamente el contexto inyectado en el prompt según el tipo de pregunta.
4. **Etapa 4 — Generación de Respuesta Estructurada:**
   - Se construye el prompt final combinando: (a) System Prompt con reglas estrictas de formato y citación, (b) los 3 ejemplos *few-shot* seleccionados dinámicamente para esa categoría, y (c) los fragmentos recuperados del RAG (con fuente y página) o el resultado exacto de la herramienta de cálculo.
   - Se llama a `deepseek-chat` para redactar la respuesta final al usuario.
5. **Etapa 5 — Registro de Trazas (`logs/traces.jsonl`):**
   - Antes de responder en Telegram, se guarda una línea JSON en `logs/traces.jsonl` con: `timestamp`, `user_id`, `query`, `category`, `route_taken` (`RAG` | `HERRAMIENTA` | `DIRECTO`), `tool_input_output` (si aplica), `fewshot_example_ids` (IDs de los ejemplos inyectados), `rag_sources` (archivo, página y score), `response` y `latency_seconds`.

---

## 4. Tablero Maestro de Fases y Entregables (Auto-Chuleable)

### Fases de Construcción del Código
- [x] **Fase 1 — Infraestructura Base y Contenedores:** Crear estructura de carpetas (`src/`, `data/corpus/`, `eval/`, `tests/`, `docs/adr/`, `logs/`), `requirements.txt`, `.env.example`, `.gitignore`, `Dockerfile`, `docker-compose.yml` y `README.md` inicial. **[COMPLETADO]** Archivos: `src/__init__.py`, `src/config.py` (configuración inmutable + `require_secrets()`), `requirements.txt`, `.env.example`, `.gitignore`, `.dockerignore`, `Dockerfile` (torch CPU, modelo pre-descargado, usuario no-root), `docker-compose.yml`, `README.md`, carpetas con `.gitkeep` (incl. `data/chroma_db/`). Verificado: `py_compile`, import de `src.config`, `docker compose config`, resolución de dependencias py3.11/Linux.
- [x] **Fase 2 — Herramienta de Cálculo Propia:** Implementar y documentar `src/calculator.py` (disponibilidad serie, paralelo, $k$-de-$n$ y downtime) + pruebas unitarias en `tests/test_calculator.py` ejecutadas con `pytest`. **[COMPLETADO]** Archivos: `src/calculator.py` (funciones puras + `execute()` que nunca lanza excepciones y devuelve `CalculationResult` inmutable; operaciones `serie`, `paralelo`, `k_de_n`, `downtime` por disponibilidad o por nueves), `tests/test_calculator.py` (63 pruebas, 100 % de cobertura), `pytest.ini`, `requirements.txt` (+`pytest-cov`), `README.md`, `docs/GUIA_SUSTENTACION.md` (nuevo, secciones Fase 1 y 2). Verificado: `pytest` → 63 passed.
- [x] **Fase 3 — Sistema RAG Verificable:** Implementar y documentar `src/rag.py` (ingesta de PDFs/Markdown con metadatos de archivo y página, chunking, embeddings `all-MiniLM-L6-v2` y búsqueda top-$k$ en ChromaDB) + documentos base iniciales en `data/corpus/` y `data/corpus/FUENTES.md`. **[COMPLETADO]** Archivos:
  - `src/rag.py`: lectura PDF por página, MD por sección `##` y TXT; chunking de 800/150 dentro de cada sección; metadatos `source`/`page`/`title`/`chunk_index`/`doc_type`; IDs SHA-1 deterministas; ChromaDB coseno; `RagIndex.search()`, `format_context()` y CLI `ingest`/`search`.
  - Corpus en `data/corpus/`: 7 documentos de síntesis (`atributos_calidad_y_tacticas`, `disponibilidad_y_slas`, `vistas_4mas1_y_c4`, `principios_solid_y_ddd`, `estilos_arquitectonicos`, `patrones_sistemas_distribuidos`, `tradeoffs_y_atam`), 3 ADRs en `adr_dominio/` (D01 monolito modular, D02 saga orquestada, D03 circuit breaker) y `FUENTES.md` con 24 referencias.
  - `tests/test_rag.py`: 30 pruebas, incluida la integración con el modelo real y un PDF sintético. Además se actualizaron `pytest.ini` (marcador `integration`), `README.md` y `docs/GUIA_SUSTENTACION.md`.
  - Verificado: `pytest` → 93 passed (calculator 100 %, rag 91 %); ingesta → 94 fragmentos de 66 secciones en 10 archivos; prueba preliminar top-4 → 12/14 (86 %).
- [x] **Fase 4 — Motor de Decisión, Few-Shot Dinámico y Bot Telegram:** Implementar `src/router.py` (clasificador JSON, selector de *few-shot*, enrutador explícito `if/elif`, generador con citación estricta y logger JSONL) + `src/bot.py` (Telegram Long Polling con acción `typing`). **[COMPLETADO]** Archivos:
  - `src/router.py`: `classify` con temperature=0 y `json_object`; `parse_classification` con respaldo `conceptual`; `Agent.answer` con `if/elif` explícito; `_generate` con few-shot en turnos; `DeepSeekClient`; `build_agent()`; CLI.
  - `src/prompts.py`, `src/fewshot.py` (modos `categoria`/Jaccard, `coseno` y `ninguno`) y `src/traces.py` (JSONL con lock).
  - `src/bot.py`: long polling, typing cada 4 s con `asyncio.to_thread`, límite de 8 mensajes/min, división en partes de 4096, `error_handler` y httpx en WARNING para no filtrar el token.
  - `src/config.py` (+`FEWSHOT_MODE`), `src/rag.py` (+`embed()` público), `.env.example`.
  - Pruebas: `tests/test_router.py`, `test_fewshot.py`, `test_bot.py`, `test_traces.py`, `test_config.py`, con DeepSeek y Telegram simulados. También se actualizaron `README.md` y `docs/GUIA_SUSTENTACION.md`.
  - Verificado: `pytest` → 171 passed, 91 % de cobertura; prueba real con DeepSeek de las 4 rutas (RAG/patron, HERRAMIENTA/k_de_n, RAG/tradeoff, DIRECTO), con 4 trazas en `logs/traces.jsonl`; el bot arrancó y se conectó a Telegram ("Application started").
- [x] **Fase 5 — Banco de 100 Ejemplos y Scripts de Evaluación:** Generar `data/examples.json` (100 entradas reales de Arquitectura de Software: 25 por categoría), `eval/eval_rag_dataset.json` (18 preguntas), `eval/eval_compare_dataset.json` (10 preguntas nuevas sin fuga de datos) y los scripts `eval/evaluate_rag.py` y `eval/compare_fewshot.py`. **[COMPLETADO]** Archivos:
  - `data/examples.json` (100 = 25×4) generado por `data/build_examples.py`, con citas exactas del corpus y números de la calculadora.
  - `eval/eval_rag_dataset.json` (18) y `eval/eval_compare_dataset.json` (10, cero fuga).
  - `eval/metrics.py` (Hit Rate, MRR, rúbrica C1–C5, detector de fuga), `eval/evaluate_rag.py` y `eval/compare_fewshot.py`.
  - Resultados en `eval/results/` (`rag_eval.md`, `compare_fewshot.md`, respuestas completas y la corrida `v1_*`).
  - `src/router.py`: se extrajo `plan_route()`/`RoutePlan` y se añadieron `generate()` y `FEWSHOT_USER_PREFIX`. `src/prompts.py`: recordatorio de citas en `RAG_USER_TEMPLATE`.
  - Pruebas `tests/test_examples_bank.py` y `tests/test_eval_metrics.py`. Se actualizaron `README.md` y `docs/GUIA_SUSTENTACION.md`.
  - Verificado: `pytest` → 397 passed (87 % de cobertura en src + eval).
  - RAG: Hit Rate @ 4 = 14/18 (77,8 %), MRR 0,750.
  - Few-shot: v1 dio 5,00 sin frente a 4,60 con (contaminación de citas y ejemplos cortos). Tras la corrección, v2 dio 5,00 frente a 5,00, con más citas válidas (3,1 frente a 2,8).
  - El detector encontró y se corrigió una fuga real (CMP-10 frente a CAL-018).
- [x] **Fase 6 — Consolidación de Documentación y ADRs:** Redactar `docs/adr/ADR-001-seleccion-modelo-y-fewshot.md`, `docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md`, `docs/adr/ADR-003-criterio-logica-decision-y-enrutamiento.md`, `docs/GUIA_SUSTENTACION.md`, `docs/TRAZAS_EVIDENCIA.md` y actualizar `README.md` final. **[COMPLETADO]** Archivos:
  - 3 ADRs en `docs/adr/` (contexto, alternativas, decisión, consecuencias y evidencia medida).
  - `docs/TRAZAS_EVIDENCIA.md`: 13 conversaciones reales que cubren las 5 categorías, más el FALLO 1 (CMP-03, cita copiada de un ejemplo, v1 frente a v2) y el FALLO 2 (ATAM clasificado como `conceptual`, corregido y verificado).
  - `logs/traces_evidencia.jsonl`: 17 trazas versionadas.
  - `README.md` reescrito: resultados reales, declaración de cero fuga y pasos para local y Azure.
  - `docs/GUIA_SUSTENTACION.md`: sección de la Fase 6, preguntas difíciles y guion de la demostración.
  - `src/prompts.py`: corrección del FALLO 2 (ATAM pasa a `tradeoff`).
  - Verificado: `pytest` → 397 passed; clasificación real de la pregunta que falló y de 4 controles.

### Checklist Final de Entregables Académicos
- [x] Repositorio limpio sin credenciales (`.env.example` y `.gitignore` activos). **[COMPLETADO]** Verificado en cada commit: 0 coincidencias de las claves en el diff y `.env` fuera del stage. Aun así, rotar las claves expuestas en el chat.
- [x] Corpus del RAG con al menos 2-3 ADRs propios del dominio + `FUENTES.md` con referencias completas. **[COMPLETADO]** 3 ADRs en `data/corpus/adr_dominio/` + `data/corpus/FUENTES.md` (24 referencias).
- [x] Banco `data/examples.json` con >= 100 entradas organizadas en las 4 categorías. **[COMPLETADO]** 100 entradas, 25 por categoría.
- [x] Tabla de evaluación RAG (15-20 preguntas) con Hit Rate @ $k=4$. **[COMPLETADO]** `eval/results/rag_eval.md`: 18 preguntas, 77,8 %.
- [x] Tabla de comparación Few-Shot (10 preguntas, con vs. sin ejemplos) con criterio escrito y cero fuga de datos. **[COMPLETADO]** `eval/results/compare_fewshot.md` (rúbrica C1–C5 y chequeo de fuga).
- [x] Registro de 10 trazas reales en `docs/TRAZAS_EVIDENCIA.md` (incluyendo 1 fallo de decisión y su corrección). **[COMPLETADO]** 13 conversaciones reales y 2 fallos de decisión con su corrección verificada.
- [x] 3 ADRs propios del agente + `README.md` reproducible + Bot desplegado y activo en VM de Azure. **[COMPLETADO]** 3 ADRs y README reproducible. Bot desplegado y activo en un **contenedor Docker aislado** (`docker compose up -d --build`, `restart: unless-stopped`), verificado el 2026-11-30 (`Application started` y una consulta real dentro del contenedor). Sustituye a la VM de Azure: la suscripción se bloqueó y HF Spaces con Docker es de pago. Migrable sin cambios a cualquier VM Linux (README §9).

---

## 5. Reglas de Estilo y Documentación Continua (OBLIGATORIO)
1. **Comentarios pedagógicos en el código:** Escribe *docstrings* completos en español en todos los módulos, clases y funciones (explicando propósito, parámetros, retorno y decisiones de diseño) y comenta los bloques clave línea por línea para facilitar la sustentación oral.
2. **Sincronización automática de documentación:** Cada vez que crees o modifiquemos un archivo de código en cualquier fase, **debes actualizar inmediatamente** el `README.md`, los ADRs correspondientes o la `docs/GUIA_SUSTENTACION.md` para que la documentación refleje exactamente la realidad del código.