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
- Recuperación imperfecta en español (77,8 %).
- El corpus son síntesis propias y no los textos originales (por derechos de autor). Lo compensan las referencias completas de `FUENTES.md`.
- Re-indexar exige `python -m src.rag ingest`, o vaciar el volumen para que el arranque lo haga.
