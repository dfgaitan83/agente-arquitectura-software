# ADR-002: Chunking por sección (800/150), embeddings locales `all-MiniLM-L6-v2` y ChromaDB con citas de página/sección

- **Estado:** Aceptado (2026-11-29). Las limitaciones medidas se documentan en §5.
- **Relacionados:** [ADR-001](ADR-001-seleccion-modelo-y-fewshot.md), [ADR-003](ADR-003-criterio-logica-decision-y-enrutamiento.md). Código: `src/rag.py`.

## 1. Contexto

- **Regla del proyecto.** El agente tiene prohibido responder con conocimiento paramétrico: toda respuesta de contenido debe salir de fragmentos recuperados y citar **documento + página/sección**.
- **Corpus.** 10 documentos Markdown en español (`data/corpus/`, con fuentes en `FUENTES.md`): 7 síntesis temáticas y 3 ADRs del dominio. El sistema también admite PDF y TXT.
- **Restricciones:**
  - VM sin GPU con 4 GB de RAM;
  - cero costo por embeddings;
  - índice persistente entre reinicios del contenedor;
  - stack fijado: ChromaDB, sentence-transformers y pypdf.

## 2. Decisión

| Aspecto | Decisión | Justificación |
|---------|----------|---------------|
| Unidad citable | PDF: **una página** (`"Página N"`). Markdown: **una sección `##`** (`"Sección N: Título"`). TXT: una sección. | Es la granularidad que el usuario puede verificar abriendo el documento. |
| Chunking | Ventanas de **800 caracteres** con **150 de solapamiento**, cortando en espacios y **dentro** de cada página o sección. | Ningún fragmento mezcla dos secciones, así que la cita siempre es exacta. 800 caracteres son unas 170 palabras en español y caben en los 256 tokens que admite MiniLM sin truncarse. El solapamiento evita partir una idea entre dos fragmentos. |
| Ruido | Se descartan los fragmentos de menos de 40 caracteres, las citas `> …` del preámbulo y `FUENTES.md`. | La nota de fuentes del preámbulo se parecía a todo y contaminaba resultados. |
| Texto vectorizado | `encabezado de sección + texto` (`Chunk.embedding_text`). Se muestra y se cita solo el texto. | Medido en la Fase 3 (§4): mejora el MRR. |
| Embeddings | `all-MiniLM-L6-v2` (384 dimensiones), en CPU, normalizados. El modelo se pre-descarga en el build de Docker. | Gratuito, unos 90 MB y rápido en CPU. Al normalizar, coseno = producto punto. |
| Índice | ChromaDB `PersistentClient` en `./data/chroma_db` (volumen Docker), `hnsw:space = cosine`, `embedding_function=None`. | Nosotros calculamos los vectores: se controla y se explica qué modelo los genera. |
| Metadatos obligatorios | `source`, `page`, `title`, `chunk_index`, `doc_type`. | `source` y `page` alimentan la cita y el campo `rag_sources` de la traza. |
| IDs | Los primeros 16 caracteres hexadecimales del SHA-1 de `fuente\|página\|índice`. | Re-ingestar produce los mismos IDs. `ingest(reset=True)` borra lo obsoleto. |
| Recuperación | `top_k = 4`, `score = 1 − distancia coseno`. | Cuatro fragmentos dan contexto suficiente sin diluir el prompt. |

## 3. Alternativas consideradas

| Alternativa | Por qué se descartó |
|-------------|---------------------|
| Embeddings por API (OpenAI `text-embedding-3-small`) | Mejor en español, pero añade costo, dependencia de red en cada consulta y otra credencial. El stack fija embeddings locales. |
| Modelo multilingüe local (`paraphrase-multilingual-MiniLM-L12-v2`, `multilingual-e5-small`) | Probablemente mejor en español, pero de 2 a 5 veces más pesado en RAM y fuera del stack fijado. **Es la mejora recomendada** (§5). |
| Chunking de tamaño fijo sobre el documento completo | Un fragmento podría abarcar dos secciones y la cita sería ambigua. |
| Un fragmento por sección completa | Algunas secciones superan los 256 tokens de MiniLM y su final se truncaría sin llegar a vectorizarse. |
| Búsqueda léxica (BM25) sola | No captura sinónimos ni paráfrasis. Una búsqueda **híbrida** (BM25 + vectores) sí es una mejora candidata. |
| FAISS en lugar de ChromaDB | No persiste metadatos de forma nativa y requiere más código propio. |

## 4. Evidencia de diseño (Fase 3, prueba preliminar de 14 preguntas)

| Variante | Hit @ 4 | MRR |
|----------|---------|-----|
| 800/150, título del documento + sección | 12/14 | 0,786 |
| **800/150, solo encabezado de sección (elegida)** | 12/14 | **0,821** |
| 500/100, solo sección | 12/14 | 0,810 |
| 400/80, solo sección | 12/14 | 0,857 |
| 500/100, sin encabezado | 11/14 | 0,732 |

**Por qué se eligió 800/150 y no 400/80.**
- Las diferencias de MRR son pequeñas con 14 preguntas.
- 400/80 duplica el número de fragmentos (171 frente a 94) y entrega ideas más fragmentadas al generador.
- **No se ajustó** el sistema mirando el conjunto de evaluación final de 18 preguntas.

## 5. Resultado de la evaluación y análisis (Fase 5)

`python -m eval.evaluate_rag` (18 preguntas, `eval/eval_rag_dataset.json`). Hay acierto si el documento **y** la sección esperados aparecen en el top-4.

| Métrica | Valor |
|---------|-------|
| **Hit Rate @ 4** | **14/18 = 77,8 %** |
| MRR @ 4 | 0,750 (13 de los 14 aciertos en la posición 1) |

| Fallo | Esperado | Recuperado | Diagnóstico |
|-------|----------|------------|-------------|
| RAG-02 | `atributos_calidad_y_tacticas` §4 (redundancia activa/pasiva) | `disponibilidad_y_slas` §6 y ADR-D03 | La sección 4 es larga y densa en términos. El fragmento con "redundancia" compite con muchos otros conceptos. |
| RAG-11 | `principios_solid_y_ddd` §8 (capa anticorrupción) | §9 del **mismo documento** | Sección vecina: el vocabulario de DDD es muy parecido entre §8 y §9. |
| RAG-12 | `principios_solid_y_ddd` §9 (reglas de Vernon) | ADRs del dominio | El nombre propio "Vernon" aporta poco a un modelo semántico. Una búsqueda léxica lo habría encontrado. |
| RAG-15 | `patrones_sistemas_distribuidos` §2 (aislamiento de la saga) | §3 del **mismo documento** | Sección vecina sobre el mismo patrón. |

**Interpretación.**
- La recuperación encuentra casi siempre el **documento** correcto.
- Falla al distinguir **secciones vecinas** de vocabulario similar y con términos muy específicos (nombres propios, siglas).
- Es consistente con que `all-MiniLM-L6-v2` está entrenado sobre todo en inglés.
- La evaluación de few-shot mostró el impacto real. En CMP-03 ("CQRS en un catálogo de streaming") no se recuperó la sección de CQRS. La respuesta lo reconoce y no inventa nada (ver ADR-001 §5), pero no puede responder la pregunta.

**Mejoras recomendadas, en orden de costo-beneficio. No se implementaron para respetar el stack fijado y no sobreajustar:**
1. **Búsqueda híbrida.** Sumar un puntaje BM25 al coseno: recupera siglas y nombres propios (CQRS, Vernon).
2. **Modelo multilingüe** (`paraphrase-multilingual-MiniLM-L12-v2`). Cambio de una línea en `.env` (`EMBEDDING_MODEL`) más una re-ingesta; habría que verificar que el consumo de RAM cabe en la B2s.
3. **Re-ranking** del top-10 con un cross-encoder antes de entregar el top-4.
4. **Umbral de score mínimo.** Si el mejor score es menor que X, avisar de que no hay contexto suficiente. Hoy esa decisión la toma el generador a partir de las reglas del prompt.

## 6. Consecuencias

**Positivas**
- Cada cita del agente es verificable abriendo el archivo en la sección indicada.
- Costo de embeddings cero.
- El índice sobrevive a reinicios y rebuilds gracias al volumen. `build_agent()` indexa solo si la colección está vacía.

**Negativas**
- Recuperación imperfecta en español (77,8 % con el corpus original; 72,2 % tras la ampliación, ver §7).
- El corpus son síntesis propias y no los textos originales (por derechos de autor). Lo compensan las referencias completas de `FUENTES.md`.
- Re-indexar exige `python -m src.rag ingest`, o vaciar el volumen para que el arranque lo haga.

## 7. Actualización: ampliación del corpus con el temario completo (2026-11-30)

**Cambio.** Se añadieron 5 documentos (fundamentos e ISO/IEC/IEEE 42010, ISO/IEC 25010 y Utility Tree, estilos y patrones, monolitos/microservicios/DDD/comunicación, Zero Trust y RAG frente a fine-tuning). El corpus pasó de 10 archivos, 66 secciones y 94 fragmentos a **15 archivos, 163 secciones y 191 fragmentos**.

**Decisiones de indexación añadidas:**

| Decisión | Justificación |
|----------|---------------|
| `###` como unidad citable `"Sección N.M: Padre › Subtítulo"` | Las secciones largas del temario se dividen en subtemas. Cada fragmento conserva el título del padre (también en el texto vectorizado), y la cita apunta al subtema exacto. Los documentos anteriores no usan `###`, así que sus etiquetas no cambiaron (lo verifica `tests/test_examples_bank.py`). |
| Párrafo de resumen al inicio de las secciones que enumeran | Una lista repartida en N subsecciones no cabe en un top-4. El resumen deja la enumeración completa en una sola unidad (las 8 características de ISO 25010, los 3 principios de Zero Trust). |
| Huella SHA-256 del corpus (`corpus_fingerprint.txt` junto al índice) | Antes, `build_agent()` solo indexaba con el índice vacío, así que un contenedor reconstruido seguía con el corpus viejo guardado en el volumen. Ahora `RagIndex.is_stale()` re-indexa al arrancar si cambió cualquier documento. |

**Resultados medidos:**

| Medición | Antes | Después |
|----------|-------|---------|
| Temario nuevo (12 preguntas, agente completo con DeepSeek): documento esperado en el top-4 | — | 12/12 (todas en la posición 1); 0/12 respuestas con "no cubre" |
| Evaluación formal original (18 preguntas): Hit Rate @ 4 | 77,8 % | **72,2 %** |
| MRR @ 4 | 0,750 | **0,597** |

**Análisis del trade-off.**
- Se ganó cobertura: 5 temas del temario no existían.
- Se perdió precisión de posición en las preguntas originales.
- Causa: el **solapamiento temático** (sagas, DDD, hexagonal y arquitectura limpia aparecen en documentos viejos y nuevos) y un modelo de embeddings débil en español.
  - En varias preguntas, la sección original esperada cae a la posición 2 o 3 detrás de una sección equivalente del documento nuevo. Eso baja el MRR sin perder contenido.
  - En RAG-07 (SLA frente a SLO), un falso positivo (`monolitos_microservicios_ddd` §3.3) sacó del top-4 a la sección correcta.
- **No se modificó el dataset de evaluación.**

**Mitigaciones recomendadas** (además de las de §5):
- deduplicar el contenido solapado, dejando un único documento por tema y referencias cruzadas;
- búsqueda híbrida con BM25;
- un modelo de embeddings multilingüe.

## 8. Actualización: PDFs oficiales y requisito de idioma (2026-11-30)

**Requisito del autor.** Todo el corpus debe estar en español.

**Decisión.** Se indexan PDFs oficiales **en español**:
- CISA *Modelo de madurez de confianza cero v2.0*, de dominio público;
- el artículo "Norma ISO/IEC 25000" de la Revista TIA, de acceso abierto.

Ambos se guardan sin modificar, junto con un glosario del temario (`04_compendio_estandares_diseno_arquitectonico.md`). El corpus quedó en 18 archivos, 210 secciones y 391 fragmentos.

**Alternativa descartada con datos: PDFs oficiales en inglés** (NIST SP 800-207 y AWS Well-Architected). Se probaron en índices aparte:
- con NIST, el PDF no apareció en ningún top-4 de las 18 preguntas;
- con NIST y AWS (4 421 fragmentos), el Hit Rate bajó a 66,7 % y la ingesta subió a 373 s.

`all-MiniLM-L6-v2` no hace recuperación entre idiomas español-inglés de forma útil. El requisito de idioma coincide con la evidencia técnica y queda protegido por `tests/test_corpus_idioma.py`.

**Decisión de indexación: anclar cada página de PDF al título del documento.**
- **Motivo.** En Markdown se vectoriza `encabezado + texto`. En un PDF el "encabezado" sería `Página N`, que no aporta nada, y sus metadatos de título suelen ser basura (`"cisa"`, el nombre de la revista).
- **Solución.** El título se deriva del nombre del archivo (`_title_from_filename`) y `Chunk.embedding_text()` lo antepone a cada página.
- **Medido:**
  - sin anclaje, una página de CISA era el primer resultado para una pregunta sobre MVC, la evaluación formal caía a 66,7 % y el temario a 11/12;
  - con anclaje, MVC recupera sus secciones en las posiciones 1 y 2, la evaluación vuelve a 72,2 % / MRR 0,597 y el temario a 12/12.

**Observación de fragilidad.** Cambiar una sola palabra del glosario movió la evaluación entre 12/18 y 13/18. Con 18 preguntas y un modelo débil en español, diferencias de ±1 pregunta están dentro del ruido.

**Actualización (2026-11-30): libro de Reynoso y Kicillof.**
- Se añadió el PDF *Introducción a la Arquitectura de Software* (UBA, 2004; 245 páginas en español, 1166 fragmentos). El corpus pasó a 1557 fragmentos.
- Ganancia: 5/5 preguntas propias del libro con el libro en la posición 1, y el temario se mantiene en 12/12.
- Costo: la evaluación formal baja a 66,7 % (MRR 0,542). Es el mismo trade-off de cobertura frente a precisión de §7: cuanto más grande el índice, más competencia por las 4 posiciones con un modelo de embeddings débil en español.

**Limitación conocida observada (2026-11-30): CQRS.**
- **Síntoma.** "¿Qué es CQRS?" no recupera `patrones_sistemas_distribuidos.md` §1, aunque está indexada. El top-4 lo ocupan páginas del libro de Reynoso (scores 0,47–0,49), y el agente responde que el corpus no cubre el punto.
- **Causa.** El acrónimo inglés "CQRS" en una consulta corta y en español aporta poca señal a `all-MiniLM-L6-v2`; las 1166 páginas del libro compiten por las 4 posiciones. Es la misma causa raíz del fallo CMP-03 (`docs/TRAZAS_EVIDENCIA.md`).
- **Comportamiento correcto ante el fallo.** El agente **no inventa**: declara que los fragmentos no cubren CQRS y cita lo que sí recuperó. La regla de "solo responder desde el contexto" funciona.
- **Mejoras posibles (no aplicadas antes de la entrega para no alterar la evaluación medida):** recuperación híbrida (BM25 + vectores) que premie coincidencias exactas de siglas, o un modelo de embeddings multilingüe (por ejemplo `paraphrase-multilingual-MiniLM-L12-v2`), y luego volver a medir con `eval/evaluate_rag.py`.
