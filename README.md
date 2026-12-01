# Agente de IA para Arquitectura de Software

Agente conversacional especializado en **Arquitectura de Software**, construido para la asignatura *Arquitectura de Software (Corte 3)* bajo la modalidad **Ruta 2: Few-Shot Dinámico**.

- **Canal:** responde por **Telegram**.
- **Contenido:** cada respuesta se apoya en un corpus documental (RAG) y **cita documento y sección**.
- **Cálculos:** la disponibilidad y el downtime los resuelve una **herramienta propia y determinista**.
- **Trazas:** toda decisión queda registrada en `logs/traces.jsonl`.

**Repositorio:** https://github.com/dfgaitan83/agente-arquitectura-software

> **Estado:** las 6 fases están completas y verificadas, con 501 pruebas, evaluación real y trazas reales. **En producción** corre en **Render.com** como contenedor Docker construido con el `Dockerfile` de este repositorio, conectado a Telegram 24/7 (un cron externo consulta `/health` cada 5 minutos). Verificado el 2026-11-30: `GET /health` → `200 {"status": "ok"}` ([sección 9](#9-despliegue-productivo-en-contenedor-docker)).
>
> **Docente:** la guía para desplegarlo en su servidor está en [§9.1](#91-guía-de-despliegue-para-la-docente) y la lista de documentos que usa el agente, en [§11](#11-documentos-usados-por-el-agente-corpus-y-ejemplos).

## Contenido
1. [Stack tecnológico](#1-stack-tecnológico)
2. [Pipeline de 5 etapas](#2-pipeline-de-5-etapas)
3. [Estructura del repositorio](#3-estructura-del-repositorio)
4. [Módulos](#4-módulos)
5. [Resultados de la evaluación](#5-resultados-de-la-evaluación)
6. [Separación de datos: cero fuga](#6-separación-de-datos-cero-fuga)
7. [Configuración (.env)](#7-configuración-env)
8. [Ejecución local (reproducible)](#8-ejecución-local-reproducible)
9. [Despliegue productivo en contenedor Docker (local y Render.com)](#9-despliegue-productivo-en-contenedor-docker)
10. [Documentación y decisiones](#10-documentación-y-decisiones)
11. [Documentos usados por el agente (corpus y ejemplos)](#11-documentos-usados-por-el-agente-corpus-y-ejemplos)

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
| Despliegue | Contenedor Docker. Producción en Render.com (`render.yaml`, mismo `Dockerfile`); en cualquier servidor con docker-compose (`restart: unless-stopped`, volúmenes persistentes) |

## 2. Pipeline de 5 etapas

```
Mensaje Telegram ─► src/bot.py (límite de tasa, "escribiendo...", asyncio.to_thread)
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
│   ├── telegram_format.py  # HTML seguro, bloque de fuentes, /evidencia, anclas de GitHub, anti path traversal
│   ├── health.py           # Healthcheck HTTP en $PORT (solo si la plataforma lo define, p. ej. Render)
│   ├── router.py           # Etapas 1–5: classify, plan_route (if/elif), generate, Agent.answer
│   └── bot.py              # Telegram long polling
├── data/
│   ├── corpus/             # 3 PDFs reales en español + 13 síntesis + adr_dominio/ (3 ADRs) + FUENTES.md (44 referencias)
│   ├── examples.json       # Banco few-shot: 100 ejemplos (25 × 4 categorías)
│   ├── build_examples.py   # Generador reproducible del banco
│   └── chroma_db/          # Índice vectorial (generado, no versionado)
├── eval/
│   ├── eval_rag_dataset.json       # 18 preguntas con documento y sección esperados
│   ├── eval_compare_dataset.json   # 10 preguntas nuevas (cero fuga)
│   ├── metrics.py                  # Hit Rate, MRR, rúbrica C1–C5, detector de fuga
│   ├── evaluate_rag.py · compare_fewshot.py
│   └── results/                    # Informes reales (v1_* = corrida previa a la corrección)
├── tests/                  # 501 pruebas pytest (DeepSeek y Telegram simulados)
├── docs/
│   ├── adr/                # ADR-001 (modelo + few-shot), ADR-002 (RAG), ADR-003 (enrutamiento)
│   ├── GUIA_SUSTENTACION.md
│   └── TRAZAS_EVIDENCIA.md # 13 conversaciones reales + 2 fallos de decisión corregidos
├── logs/                   # traces.jsonl (no versionado) · traces_evidencia.jsonl (versionado)
├── Dockerfile · docker-compose.yml · render.yaml · requirements.txt · .env.example · pytest.ini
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
- **Lectura.** Una sección citable por página de PDF (`"Página N"`), por encabezado `##` (`"Sección N: Título"`) o por subencabezado `###` (`"Sección N.M: Padre › Subtítulo"`, que lleva el contexto del padre al fragmento).
- **Chunking.** 800 caracteres con 150 de solapamiento, siempre dentro de la sección.
- **Metadatos y IDs.** `source`, `page`, `title`, `chunk_index`, `doc_type`; IDs SHA-1 deterministas.
- **Corpus actual.** 19 documentos (3 PDFs reales + 16 Markdown), 455 secciones, 1557 fragmentos. **Todo en español** (requisito del autor, verificado por `tests/test_corpus_idioma.py`). Ver §5.3 y §5.4.
- **PDFs.** Cada página es una unidad citable: `[Fuente: 01_cisa_modelo_madurez_confianza_cero_v2_es.pdf, Página 10]`. El título del documento se toma del nombre del archivo y se antepone a cada página al vectorizar, para anclar el fragmento a su tema. Para añadir otro PDF basta con copiarlo en `data/corpus/` con un nombre descriptivo y reiniciar: el bot re-indexa solo.
- **Re-indexación automática.** Se guarda una huella SHA-256 del corpus junto al índice (`corpus_fingerprint.txt`). Si el corpus cambia, `build_agent()` re-indexa al arrancar, así que basta con `docker compose up -d --build`.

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

### Presentación en Telegram y auditoría de fuentes (`src/telegram_format.py` + `src/bot.py`)

**Formato visual** (`parse_mode="HTML"`, sin fine-tuning):
- `format_answer_html()` escapa `&`, `<` y `>` del texto del LLM con `html.escape` **antes** de insertar etiquetas propias.
- Las líneas-título terminadas en `:` pasan a `<b>negrita</b>`, y las viñetas `-` a `•`.
- Los nombres de archivo van en `<code>`, para que Telegram no convierta `tacticas.md` en un enlace roto (`https://tacticas.md`).
- Cada cita `[Fuente: archivo, sección]` se reemplaza por un marcador `[n]` y todas se agrupan al final:
  ```
  📚 Fuentes consultadas:
  • [1] patrones_sistemas_distribuidos.md — Sección 4: Circuit Breaker (cortocircuito)
  💡 Usa /evidencia para ver el fragmento literal o /fuente <archivo> para descargar el documento.
  ```
- Si Telegram rechaza el HTML, la respuesta se reenvía en texto plano: el usuario nunca se queda sin respuesta.

**Agrupación de citas.**
- La regla 2 del system prompt pide una sola cita por párrafo o viñeta, y el banco few-shot se regeneró con la misma regla (`_dedupe_citations` en `data/build_examples.py`).
- Medido con DeepSeek real (10 preguntas sin few-shot): las citas repetidas dentro de un párrafo bajaron de 25 % a 4 %.
- **La evaluación no pierde puntos.** `eval/` puntúa el texto crudo del LLM, que conserva el patrón `[Fuente: …]`. La comparación con y sin few-shot sigue en 5,00/5 en ambas condiciones.

**Comandos de auditoría:**

| Comando | Qué hace |
|---------|----------|
| `/evidencia` | Envía los fragmentos **literales** que recuperó el RAG en la última pregunta del chat: documento, sección o página exacta (por ejemplo, `Página 10`), similitud y enlace directo a GitHub con ancla. En `.md` el ancla es la de la sección (`#4-tácticas-de-disponibilidad`, con el algoritmo de anclas de GitHub). En `.pdf` es `#page=N`; el visor de GitHub puede ignorarla, por eso también está `/fuente`. |
| `/fuentes` | Lista los documentos de `data/corpus/` con su tamaño. |
| `/fuente <archivo>` | Envía el **archivo real** (`reply_document`), con la sección o página recuperada en el `caption`. Sin argumento, envía el documento más relevante de la última consulta. |

**Seguridad.**
- `resolve_corpus_file()` normaliza la ruta con `resolve()`, que también sigue los enlaces simbólicos.
- Rechaza todo lo que quede fuera de `data/corpus/`: `../.env`, `/etc/passwd`, `adr_dominio/../../.env`, rutas absolutas de Windows y bytes nulos.
- Solo permite `.md`, `.pdf` y `.txt`.
- La memoria de evidencias es por `chat_id` y está acotada a 1000 chats (LRU).

### Bot (`src/bot.py`)
- Long polling.
- Acción `typing` cada 4 s mientras el pipeline corre en un hilo.
- Límite de 8 mensajes por minuto por usuario.
- División de respuestas en partes de 4096 caracteres.
- `error_handler` global.
- `httpx` en WARNING e `InvalidToken` atrapada sin el token, para no filtrarlo en los logs.

## 5. Resultados de la evaluación

Todos los números provienen de ejecuciones reales (2026-11-29) y se pueden reproducir con los comandos de la [sección 8](#8-ejecución-local-reproducible).

### 5.1 RAG: Hit Rate @ k=4 ([informe completo](eval/results/rag_eval.md))

Hay acierto si el **documento y la sección** esperados aparecen entre los 4 fragmentos recuperados (18 preguntas, `eval/eval_rag_dataset.json`).

| Métrica | Resultado |
|---------|-----------|
| **Hit Rate @ 4** (corpus actual, 1557 fragmentos) | **12/18 = 66,7 %** |
| MRR @ 4 (corpus actual) | 0,542 |
| Hit Rate @ 4 / MRR con 391 fragmentos (antes del libro de Reynoso) | 13/18 = 72,2 % / 0,597 |
| Hit Rate @ 4 / MRR con el corpus original (94 fragmentos) | 14/18 = 77,8 % / 0,750 |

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

### 5.3 Ampliación del corpus con el temario completo ([verificación](eval/results/temario_cobertura.md))

Se añadieron 5 documentos, todos con encabezados `##`/`###` y fuentes reales en `FUENTES.md` [25]–[41]:
- `fundamentos_arquitectura_ieee.md`: definición, rol del arquitecto, IEEE 1471 / ISO/IEC/IEEE 42010, stakeholders, vistas y puntos de vista, RF/RNF, ASR y Matriz ASR;
- `calidad_iso25010_utility_tree.md`: ISO/IEC 25010 con sus 8 características y 31 subcaracterísticas, escenarios de calidad, Utility Tree de 4 niveles con [Importancia, Dificultad], matriz impacto-esfuerzo y estructura de ADRs;
- `estilos_patrones_arquitectonicos.md`: capas, tuberías y filtros, MVC, EDA, Arquitectura Limpia y Hexagonal;
- `monolitos_microservicios_ddd.md`: monolito tradicional, modular y microservicios, DDD, comunicación síncrona y asíncrona, REST frente a GraphQL frente a gRPC, ACID frente a BASE y Saga;
- `seguridad_zerotrust_ia_rag.md`: Zero Trust (NIST SP 800-207) y RAG frente a fine-tuning.

| Medición | Antes de ampliar | Después de ampliar |
|----------|------------------|--------------------|
| Fragmentos indexados | 94 | **191** |
| Temario nuevo: documento esperado en el top-4 (12 preguntas, DeepSeek real) | 5 de los temas no existían en el corpus | **12/12**, todas en la posición 1 |
| Temario nuevo: respuestas con "el corpus no cubre" | — | **0/12** |
| Evaluación formal original (18 preguntas): Hit Rate @ 4 / MRR | 77,8 % / 0,750 | **72,2 % / 0,597** |

**Trade-off declarado.** Los documentos nuevos se solapan en parte con los existentes (sagas, DDD, hexagonal). Con un modelo de embeddings entrenado sobre todo en inglés, el solapamiento desplaza a las secciones originales esperadas en algunas preguntas (RAG-07 salió del top-4) aunque haya contenido equivalente recuperado. No se modificó el dataset de evaluación para recuperar el número.

**Hallazgos de la verificación, ya corregidos:**
- **"¿Cuáles son los tres principios de Zero Trust?" se clasificaba como `directo` (fuera del dominio).** El RAG no se consultaba. Corrección: se ampliaron en `src/prompts.py` las definiciones de categoría con los temas nuevos. Los controles fuera de tema siguen en `directo`.
- **La lista de las 8 características de ISO 25010 estaba repartida en 8 subsecciones,** y el top-4 no podía traerlas juntas. Corrección: un párrafo de resumen al inicio de la sección (lo mismo para los 3 principios de Zero Trust).

Las 12 preguntas de `python -m eval.verify_temario` se usaron para depurar, así que **no son una evaluación ciega**.

### 5.4 PDFs oficiales en español y compendio

**Qué se añadió.**
- **`01_cisa_modelo_madurez_confianza_cero_v2_es.pdf`**: CISA, *Modelo de madurez de confianza cero v2.0* (2023). Es la traducción oficial al español, de dominio público y marcada TLP:CLEAR. 32 páginas.
- **`02_articulo_norma_iso_iec_25000_udistrital_es.pdf`**: "Norma ISO/IEC 25000", *Revista TIA*, Universidad Distrital (2015). Revista de acceso abierto. 7 páginas.
- **`04_compendio_estandares_diseno_arquitectonico.md`**: glosario de repaso con todos los conceptos del temario, cada uno con la referencia al documento que lo desarrolla.

**Descartados, con medición.** Se descargaron también los PDFs oficiales NIST SP 800-207 y AWS Well-Architected Framework, pero están **en inglés**. Un experimento con índices aparte mostró:

| Variante | Fragmentos | Hit Rate @ 4 (18) | ¿PDF en algún top-4? | Indexar al arrancar |
|----------|------------|-------------------|----------------------|---------------------|
| Corpus (191) | 191 | 72,2 % | — | ~20 s |
| + NIST (inglés) | 447 | 72,2 % | 0/18: nunca se recupera | 53 s |
| + NIST + AWS (inglés) | 4 421 | **66,7 %** | 0/18 | **373 s** |

El modelo de embeddings no conecta preguntas en español con texto en inglés, así que esos PDFs no aportaban y diluían el índice. Además, el de AWS es "All rights reserved". El PDF en español de Microsoft (`learn.microsoft.com/es-es/.../toc.pdf`) resultó estar en inglés, y la guía DDD N-Capas ya no existe en el sitio de descargas de Microsoft.

**Resultado con los PDFs en español** (tras anclar cada página al título del documento):

| Medición | Resultado |
|----------|-----------|
| "¿Cuáles son los cinco pilares del modelo de madurez de confianza cero de CISA?" | Responde los 5 pilares y las 3 capacidades citando `01_cisa…pdf, Página 10` |
| "¿Qué divisiones tiene la familia de normas ISO/IEC 25000?" | Responde citando `02_articulo…pdf, Página 2` |
| Temario (12 preguntas, `eval.verify_temario`) | 12/12 en el top-4 · 0 "no cubre" |
| Evaluación formal (18 preguntas) | 72,2 % / MRR 0,597, igual que sin los PDFs |

**Hallazgo corregido.** Sin el anclaje por título, una página del PDF de CISA salía primera para "¿Qué responsabilidad tiene el controlador en MVC?". El motivo: la etiqueta "Página 9" no da contexto semántico. La evaluación formal había caído a 66,7 % y aparecía un "no cubre" en el temario. Ahora `Chunk.embedding_text()` antepone el título del documento a cada página de PDF.

### Libro *Introducción a la Arquitectura de Software* (Reynoso y Kicillof, UBA, 2004)

`introduccion-a-la-arquitectura-de-software.pdf`: **crédito completo a Carlos Reynoso y Nicolás Kicillof** (Universidad de Buenos Aires, 2004), en la compilación gratuita de OpenLibro. Son 245 páginas en español que reúnen cuatro documentos:
- *Introducción a la Arquitectura de Software* (C. B. Reynoso);
- *Estilos y Patrones en la Estrategia de Arquitectura de Microsoft* (Reynoso y Kicillof);
- *Lenguajes de Descripción de Arquitectura (ADL)* (Reynoso y Kicillof);
- *Métodos Heterodoxos en Desarrollo de Software* (Reynoso, con revisión técnica de Kicillof).

La referencia completa está en `FUENTES.md` [44]. Se incluye sin modificaciones y con fines académicos.

| Medición (2026-11-30) | Resultado |
|-----------------------|-----------|
| Lectura | 245/245 páginas con texto extraíble, 97 % en español, 1166 fragmentos |
| Preguntas propias del libro (historia, ADL, arquitectura frente a diseño, problemas abiertos, Perry y Wolf) | 5/5 con el libro en la **posición 1** |
| Temario (12 preguntas, DeepSeek real) | 12/12 en el top-4 · 0 "no cubre": el libro no desplaza a los documentos del temario (ocupa 5 de 48 posiciones) |
| Evaluación formal (18 preguntas) | 66,7 % / MRR 0,542 (antes 72,2 % / 0,597): con 4 veces más fragmentos, algunas secciones esperadas salen del top-4 |

### 5.5 Trazas reales ([TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md))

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
| `GITHUB_CORPUS_URL` | Base de los enlaces de `/evidencia` | `https://github.com/dfgaitan83/agente-arquitectura-software/blob/main/data/corpus` |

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

pytest -q                          # 501 pruebas (no gasta tokens)
python -m src.rag ingest           # indexa el corpus → 1557 fragmentos (3 PDFs + 16 Markdown)
python -m src.router "¿Qué disponibilidad tienen dos servidores de 99 % en paralelo?"   # respuesta + traza
python -m src.bot                  # bot de Telegram en long polling

# Evaluación
python data/build_examples.py                  # regenera el banco (determinista)
python -m eval.evaluate_rag                    # Hit Rate @ 4 → eval/results/rag_eval.md
python -m eval.compare_fewshot --only-leakage  # chequeo de fuga (sin tokens)
python -m eval.compare_fewshot                 # con vs. sin few-shot (~30 llamadas a DeepSeek)
```

Con Docker en local: `docker compose up -d --build` y después `docker compose logs -f`.

## 9. Despliegue productivo en contenedor Docker

El agente se ejecuta como un **contenedor Docker aislado**. La misma imagen (`Dockerfile`) corre en tres escenarios sin cambios de código:

| Escenario | Cómo | Estado |
|-----------|------|--------|
| **Producción** | Render.com, Web Service Docker definido en `render.yaml` (`autoDeploy` desde `main`) | ✅ Activo 24/7; `/health` → 200 (2026-11-30) |
| Servidor propio / VM Linux | `docker compose up -d --build` | Ver [§9.1](#91-guía-de-despliegue-para-la-docente) |
| Equipo local | Docker Desktop + `docker compose up -d --build` | Verificado el 2026-11-30 (entorno de desarrollo) |

> **Historial de la decisión.** El plan original era una VM de Azure (`Standard_B2s`), pero la suscripción se bloqueó. Después se evaluó Hugging Face Spaces, que ahora exige un plan de pago para Spaces con Docker. Primero se usó Docker Desktop en el equipo del autor y finalmente **Render.com** (plan gratuito, mismo `Dockerfile`), que no depende de que el equipo esté encendido. El bot usa **long polling** (conexiones **salientes** a `api.telegram.org` y `api.deepseek.com`), así que **no requiere abrir puertos**, ni IP pública, ni dominio, ni certificados.

### Qué garantiza el contenedor

| Propiedad | Cómo se logra |
|-----------|---------------|
| Aislamiento | Imagen `python:3.11-slim` con dependencias fijadas, ejecutada como el usuario sin privilegios `agente` (UID 1000). |
| Reinicio automático | `restart: unless-stopped`: si el proceso cae o Docker se reinicia, el contenedor vuelve solo. |
| Persistencia | Volúmenes `./data/chroma_db` (índice vectorial) y `./logs` (trazas). El corpus se monta en solo lectura. |
| Secretos fuera de la imagen | `.env` se inyecta con `env_file`, está en `.gitignore` y en `.dockerignore`, y nunca entra en la imagen ni en git. |
| Logs sin secretos | El logger `httpx` está en WARNING (sus URLs llevan el token) e `InvalidToken` se registra sin el token. |
| Arranque autónomo | Si el índice está vacío, `build_agent()` indexa el corpus al iniciar. |
| Logs acotados | Rotación `json-file` de 10 MB × 3 archivos. |

### 9.1 Guía de despliegue para la docente

**Requisitos del servidor:** Linux con Docker Engine y el plugin `docker compose`, unos 4 GB de RAM y salida a Internet (no hace falta abrir puertos, ni IP pública, ni dominio, ni HTTPS). El primer build tarda unos minutos porque descarga torch (CPU), el modelo de embeddings e indexa el corpus.

**Credenciales: use las suyas.** El repositorio no incluye secretos. Necesita:
- una clave de DeepSeek (`DEEPSEEK_API_KEY`, en https://platform.deepseek.com);
- un bot de Telegram propio: en Telegram, hablar con **@BotFather**, enviar `/newbot` y copiar el token (`TELEGRAM_BOT_TOKEN`).

> ⚠️ **No reutilice el token del bot del autor.** Ese bot ya corre en Render, y Telegram rechaza dos procesos haciendo long polling con el mismo token (`409 Conflict`): uno de los dos dejaría de responder. Si prefiere probar con ese mismo bot, avise al autor para apagar la instancia de Render mientras tanto.

```bash
git clone https://github.com/dfgaitan83/agente-arquitectura-software.git
cd agente-arquitectura-software
cp .env.example .env                       # completar DEEPSEEK_API_KEY y TELEGRAM_BOT_TOKEN
mkdir -p data/chroma_db logs
sudo chown -R 1000:1000 data/chroma_db logs   # el contenedor corre con el usuario sin privilegios UID 1000
docker compose up -d --build               # construye la imagen e inicia el bot en segundo plano
docker compose logs --tail=30              # debe mostrar "Application started" sin errores
```

En el primer arranque el volumen `./data/chroma_db` está vacío y el bot **indexa el corpus solo** (1557 fragmentos; unos 6 minutos en CPU, medido el 2026-11-30). El build de la imagen tarda unos 12 minutos la primera vez.

**Verificado el 2026-11-30 exactamente así:** clon limpio desde GitHub, `docker compose build` (11 min 45 s, sin errores), volumen vacío → re-indexación automática y consulta real por la ruta RAG con DeepSeek (`error: null`).

> **Limitación conocida:** la pregunta corta "¿Qué es CQRS?" no recupera su sección (el agente responde que el corpus no lo cubre, sin inventar). Causa y mejoras posibles en [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md), "Limitación conocida observada". Después basta con escribirle `/start` al bot en Telegram.

**Comprobaciones rápidas, sin Telegram:**

```bash
docker compose exec agente python -m src.router "¿Qué es un circuit breaker?"           # ruta RAG con citas
docker compose exec agente python -m src.router "Dos servidores de 99 % en paralelo"     # ruta HERRAMIENTA
docker compose exec agente python -m src.rag search "circuit breaker"                     # recuperación top-4
tail -n 3 logs/traces.jsonl                                                               # trazas de la Etapa 5
```

**Comandos útiles en Telegram:** `/start`, `/fuentes` (lista del corpus), `/fuente <archivo>` (descarga el documento) y `/evidencia` (fragmentos literales usados en la última respuesta).

### Puesta en marcha en un equipo local (Docker Desktop)

Los mismos comandos de §9.1, sin `sudo chown` (en Windows y macOS no hace falta).

**Operación:**

| Tarea | Comando |
|-------|---------|
| Estado | `docker compose ps` (debe decir `Up`) |
| Logs en vivo | `docker compose logs -f` |
| Trazas en vivo | `tail -f logs/traces.jsonl` |
| Consulta de prueba sin Telegram | `docker compose exec agente python -m src.router "¿Qué es un circuit breaker?"` |
| Re-indexar el corpus | `docker compose run --rm agente python -m src.rag ingest` |
| Actualizar a la última versión | `git pull && docker compose up -d --build` |
| Detener | `docker compose down` |

### Verificación del despliegue (2026-11-30)
- `docker compose up -d --build` → `Container agente-arquitectura Started`, con `RestartPolicy=unless-stopped`.
- `docker compose logs --tail=20` → `Bot iniciado en modo Long Polling.` y `telegram.ext.Application: Application started`, sin errores. El token de Telegram fue aceptado.
- Consulta real dentro del contenedor (`docker compose exec`): "Tengo dos servidores de 99 % en paralelo…" → `calculo` / `HERRAMIENTA`, disponibilidad 0.9999, 1,9 s, `error=None`. La clave de DeepSeek fue aceptada, y la traza quedó en `logs/traces.jsonl` del host a través del volumen.

### Disponibilidad 24/7 en un equipo local: condiciones
El contenedor se reinicia solo, pero **solo corre mientras el equipo esté encendido y Docker Desktop activo**:
- En Docker Desktop, activar *Settings → General → Start Docker Desktop when you sign in to your computer*. Así, tras un reinicio del equipo, Docker arranca y `unless-stopped` levanta el bot.
- Desactivar la suspensión automática del equipo mientras deba estar disponible.
- Si el equipo pierde conexión, el long polling se reconecta solo cuando vuelve la red.

### Migración a una VM Linux
La imagen y el `docker-compose.yml` son los mismos. En la VM (Ubuntu u otra distribución con Docker Engine y el plugin compose, ver docs.docker.com/engine/install):

```bash
sudo systemctl enable docker      # Docker arranca con la VM → el bot también (unless-stopped)
mkdir -p data/chroma_db logs
sudo chown -R 1000:1000 data/chroma_db logs   # propiedad del usuario del contenedor (UID 1000)
docker compose up -d --build
```

### Despliegue en Render.com (Free Web Service)

El mismo `Dockerfile` se despliega en Render como **Web Service gratuito**. La infraestructura como código está en [`render.yaml`](render.yaml): Docker, plan `free`, `healthCheckPath: /health`, una sola instancia, y los secretos con `sync: false` (no se versionan).

**Qué se adaptó para Render:**

| Requisito de Render | Solución |
|---------------------|----------|
| El contenedor debe escuchar en `$PORT` | `src/health.py`: si `PORT` está definida, abre un `ThreadingHTTPServer` (subclase de `http.server.HTTPServer`) en `0.0.0.0:$PORT`, en un **hilo daemon**, que responde `200 {"status": "ok"}` a cualquier `GET` o `HEAD`. Se inicia **antes** de construir el agente. El long polling de Telegram sigue en el hilo principal. Sin `PORT` (en local) no se abre ningún puerto. |
| Instancia gratuita de **512 MB** y 0,1 CPU | **Medido** en el proceso real, con el corpus de entonces (391 fragmentos): la ingesta llega a **664 MB** (no cabe) y la operación normal con el índice ya construido usa **444 MB** (cabe). Con el corpus actual (1557 fragmentos, tras el libro de Reynoso) la ingesta es aún más pesada, así que construirla en el build es todavía más necesario; el servicio en producción opera con ese índice. Por eso el `Dockerfile` construye el índice **en el build** (`RUN python -m src.rag ingest`) y en Render el bot arranca sin indexar. También define `OMP_NUM_THREADS=1`, `TOKENIZERS_PARALLELISM=false` y `MALLOC_ARENA_MAX=2`. |
| Disco efímero | El índice viaja dentro de la imagen y su huella SHA-256 coincide con el corpus, así que no se re-indexa en cada arranque. `logs/traces.jsonl` se pierde al reiniciar; la evidencia versionada está en `logs/traces_evidencia.jsonl`. |
| Secretos | `DEEPSEEK_API_KEY` y `TELEGRAM_BOT_TOKEN` se cargan en el panel de Render. `.env` no entra en la imagen (`.dockerignore`). |

**Pasos:**
1. **Detener cualquier otra instancia del bot.** Telegram rechaza dos procesos haciendo long polling con el mismo token (`409 Conflict`).
2. En https://dashboard.render.com elegir **New → Blueprint**, seleccionar el repositorio `dfgaitan83/agente-arquitectura-software` y escribir los dos secretos cuando los pida. También sirve **New → Web Service → Docker** con los mismos valores de `render.yaml`.
3. Render construye la imagen; la primera vez tarda varios minutos, porque descarga torch, el modelo e indexa el corpus. En *Logs* deben aparecer:
   - `Healthcheck HTTP escuchando en 0.0.0.0:10000`
   - `Bot iniciado en modo Long Polling.`
   - `Application started`
4. Verificar que `https://<servicio>.onrender.com/health` responde `{"status":"ok"}` y que `/start` responde en Telegram.

**Disponibilidad 24/7 en el plan gratuito (importante).** Render suspende los Web Services gratuitos tras unos 15 minutos **sin tráfico HTTP entrante**. Los mensajes de Telegram **no** cuentan como tráfico: los recoge el bot con conexiones salientes. Sin tráfico, el servicio se duerme y el bot deja de responder.
- **Mitigación gratuita (en uso):** un cron externo (cron-job.org o [UptimeRobot](https://uptimerobot.com)) hace `GET https://agente-arquitectura-software.onrender.com/health` cada 5 minutos, así que el servicio nunca se suspende.
- **Horas del plan:** el plan gratuito incluye 750 horas de instancia al mes, suficientes para un servicio encendido todo el mes.

Conviene confirmar estas condiciones en la documentación vigente de Render.

**Verificación hecha sin Docker** (2026-11-30; no se levantó Docker localmente, a pedido del autor):
- `tests/test_health.py` (19 pruebas):
  - 200 y `{"status":"ok"}` en cualquier ruta;
  - `HEAD`, validación de `PORT` y que el servidor corre en un hilo daemon;
  - con `PORT`, el orden en `main()` es healthcheck, agente y polling; sin `PORT`, no se abre ningún puerto.
- Simulación del build: sobre una copia limpia del repositorio, sin `.env` ni credenciales, se ejecutó el mismo `python -m src.rag ingest` del `Dockerfile`. Con el corpus de entonces indexó 391 fragmentos, y un proceso nuevo confirmó `is_stale() = False`, es decir, que no re-indexaría al arrancar.

**Verificación en producción (2026-11-30):** Render construyó la imagen con el `Dockerfile` directamente desde GitHub (sin archivos locales del autor), lo que demuestra que el build funciona desde un clon limpio. `GET https://agente-arquitectura-software.onrender.com/health` → `HTTP 200 {"status": "ok"}`.

## 10. Documentación y decisiones

| Documento | Contenido |
|-----------|-----------|
| [ADR-001](docs/adr/ADR-001-seleccion-modelo-y-fewshot.md) | DeepSeek + few-shot dinámico: alternativas (GPT-4o, LLM local, fine-tuning, zero-shot) y hallazgos v1 frente a v2 |
| [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md) | Chunking 800/150 por sección y subsección, MiniLM local, metadatos, análisis del Hit Rate y trade-off de la ampliación del corpus |
| [ADR-003](docs/adr/ADR-003-criterio-logica-decision-y-enrutamiento.md) | Clasificación JSON + `if/elif` frente a agentes autónomos, y el fallo de clasificación de ATAM |
| [TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md) | 13 conversaciones reales y 2 fallos de decisión con su corrección verificada |
| [GUIA_SUSTENTACION.md](docs/GUIA_SUSTENTACION.md) | Recorrido del código fase por fase, preguntas probables y guion de demostración |
| [data/corpus/FUENTES.md](data/corpus/FUENTES.md) | Origen y referencias completas del corpus |

## 11. Documentos usados por el agente (corpus y ejemplos)

> **Aclaración: no hay entrenamiento ni fine-tuning.** Los pesos de DeepSeek no cambian. Los documentos se usan de dos formas: (1) el **corpus** se indexa en ChromaDB y el RAG recupera fragmentos que el agente cita, y (2) el **banco de ejemplos** se inyecta como *few-shot* dinámico en el prompt según la categoría de la pregunta (ver [ADR-001](docs/adr/ADR-001-seleccion-modelo-y-fewshot.md)).

Todos están versionados en este repositorio. El detalle de autores, años y enlaces de cada fuente (44 referencias) está en [`data/corpus/FUENTES.md`](data/corpus/FUENTES.md).

### 11.1 Corpus del RAG (`data/corpus/`, 19 documentos, todo en español)

**PDFs reales, sin modificar** (todo el crédito es de sus autores):

| Archivo | Documento | Ref. |
|---------|-----------|------|
| [`introduccion-a-la-arquitectura-de-software.pdf`](data/corpus/introduccion-a-la-arquitectura-de-software.pdf) | Reynoso, C. y Kicillof, N. (2004). *Introducción a la Arquitectura de Software*. Universidad de Buenos Aires (245 págs.) | [44] |
| [`01_cisa_modelo_madurez_confianza_cero_v2_es.pdf`](data/corpus/01_cisa_modelo_madurez_confianza_cero_v2_es.pdf) | CISA (2023). *Modelo de madurez de confianza cero*, v2.0, traducción oficial al español | [42] |
| [`02_articulo_norma_iso_iec_25000_udistrital_es.pdf`](data/corpus/02_articulo_norma_iso_iec_25000_udistrital_es.pdf) | "Norma ISO/IEC 25000". *Revista TIA*, Universidad Distrital Francisco José de Caldas (2015), acceso abierto | [43] |

**Síntesis originales en español** escritas para este proyecto a partir de las fuentes de `FUENTES.md`:

| Archivo | Tema | Refs. |
|---------|------|-------|
| [`atributos_calidad_y_tacticas.md`](data/corpus/atributos_calidad_y_tacticas.md) | Atributos de calidad y tácticas arquitectónicas | [1] |
| [`disponibilidad_y_slas.md`](data/corpus/disponibilidad_y_slas.md) | Disponibilidad, nueves, SLA/SLO | [1], [2] |
| [`vistas_4mas1_y_c4.md`](data/corpus/vistas_4mas1_y_c4.md) | Vistas 4+1 y modelo C4 | [3]–[5] |
| [`principios_solid_y_ddd.md`](data/corpus/principios_solid_y_ddd.md) | SOLID y Domain-Driven Design | [6]–[8] |
| [`estilos_arquitectonicos.md`](data/corpus/estilos_arquitectonicos.md) | Estilos: capas, hexagonal, monolito modular, microservicios, eventos | [9]–[13] |
| [`patrones_sistemas_distribuidos.md`](data/corpus/patrones_sistemas_distribuidos.md) | CQRS, Saga, Circuit Breaker, Retry, Bulkhead, API Gateway | [14]–[19] |
| [`tradeoffs_y_atam.md`](data/corpus/tradeoffs_y_atam.md) | Trade-offs, puntos de sensibilidad y ATAM | [9], [20]–[23] |
| [`fundamentos_arquitectura_ieee.md`](data/corpus/fundamentos_arquitectura_ieee.md) | Fundamentos, IEEE 1471 / ISO 42010, stakeholders y ASR | [1], [9], [25], [26] |
| [`calidad_iso25010_utility_tree.md`](data/corpus/calidad_iso25010_utility_tree.md) | ISO/IEC 25010, escenarios de calidad y árbol de utilidad | [1], [20], [24], [27], [28] |
| [`estilos_patrones_arquitectonicos.md`](data/corpus/estilos_patrones_arquitectonicos.md) | Catálogo de estilos y patrones | [6], [9], [10], [29], [30] |
| [`monolitos_microservicios_ddd.md`](data/corpus/monolitos_microservicios_ddd.md) | Monolito modular, microservicios y DDD estratégico | [7], [8], [11], [15], [16], [31]–[35] |
| [`seguridad_zerotrust_ia_rag.md`](data/corpus/seguridad_zerotrust_ia_rag.md) | Zero Trust y adaptación de LLMs: RAG frente a fine-tuning | [36]–[41] |
| [`04_compendio_estandares_diseno_arquitectonico.md`](data/corpus/04_compendio_estandares_diseno_arquitectonico.md) | Glosario de repaso del temario | todas |
| [`adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md`](data/corpus/adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md) | ADR del dominio: monolito modular frente a microservicios | [11], [24] |
| [`adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md`](data/corpus/adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md) | ADR del dominio: saga orquestada | [15], [16], [24] |
| [`adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md`](data/corpus/adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md) | ADR del dominio: circuit breaker | [17]–[19], [24] |

Al indexar: 455 secciones citables y **1557 fragmentos** (800 caracteres con 150 de solapamiento; ver [ADR-002](docs/adr/ADR-002-estrategia-chunking-e-indexacion-rag.md)).

### 11.2 Ejemplos few-shot y datasets de evaluación

| Archivo | Contenido |
|---------|-----------|
| [`data/examples.json`](data/examples.json) | Banco de **100 ejemplos resueltos** (25 por categoría técnica: `conceptual`, `patron`, `calculo`, `tradeoff`), generado de forma determinista por [`data/build_examples.py`](data/build_examples.py) |
| [`eval/eval_rag_dataset.json`](eval/eval_rag_dataset.json) | 18 preguntas para medir Hit Rate @ 4 y MRR del RAG |
| [`eval/eval_compare_dataset.json`](eval/eval_compare_dataset.json) | 10 preguntas nuevas para comparar con y sin few-shot (cero fuga frente al banco) |
| [`logs/traces_evidencia.jsonl`](logs/traces_evidencia.jsonl) | 17 trazas reales versionadas (evidencia de [TRAZAS_EVIDENCIA.md](docs/TRAZAS_EVIDENCIA.md)) |
