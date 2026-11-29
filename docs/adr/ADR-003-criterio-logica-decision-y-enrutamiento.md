# ADR-003: Clasificación JSON con `temperature=0` y enrutamiento determinista `if/elif` en lugar de un agente autónomo

- **Estado:** Aceptado (2026-11-29). Ajuste del prompt del clasificador tras el fallo 2 (§5).
- **Relacionados:** [ADR-001](ADR-001-seleccion-modelo-y-fewshot.md), [ADR-002](ADR-002-estrategia-chunking-e-indexacion-rag.md). Código: `src/router.py`, `src/prompts.py`.

## 1. Contexto

Cada mensaje debe terminar en una de tres rutas:
- **HERRAMIENTA:** cálculo exacto de disponibilidad o downtime en `src/calculator.py`;
- **RAG:** respuesta citada sobre el corpus;
- **DIRECTO:** saludo o tema fuera del dominio, sin gastar RAG ni herramienta.

Requisitos que condicionan cómo se toma esa decisión:
1. **Explicabilidad línea por línea** en la sustentación. Están prohibidos `AgentExecutor`, `create_tool_calling_agent`, LangGraph y similares.
2. **Trazabilidad.** Cada decisión debe quedar registrada (categoría, ruta, razón) en `logs/traces.jsonl`.
3. **Determinismo y pruebas.** La misma pregunta debe tomar la misma ruta, y la lógica debe probarse sin gastar tokens.
4. **Un cálculo nunca lo hace el LLM.** Si la consulta es de cálculo, los números salen de la herramienta.

## 2. Decisión

**Etapa 1: clasificación (`classify`, `parse_classification`).**
- Una llamada a `deepseek-chat` con `temperature=0` y `response_format=json_object`.
- El prompt (`CLASSIFIER_SYSTEM_PROMPT`) define las 5 categorías, las reglas de extracción de parámetros (porcentaje a fracción, componentes repetidos) y 7 ejemplos de salida.
- Salida: `{"categoria", "operacion", "parametros", "razon"}`.
- `parse_classification` es una **función pura**:
  - extrae el objeto `{…}`, lo que tolera bloques Markdown;
  - valida la categoría contra `CATEGORIES`;
  - normaliza `operacion` y `parametros`;
  - ante cualquier anomalía devuelve la categoría de respaldo **`conceptual`** con `is_fallback=True`.

**Etapa 2: enrutamiento (`Agent.plan_route`).** Un `if/elif` explícito que devuelve un `RoutePlan` inmutable:

```python
if category == CATEGORY_CALCULATION:      # HERRAMIENTA: calculator.execute(); NO se consulta el RAG
elif category in RAG_CATEGORIES:          # RAG: top-4 fragmentos con fuente y sección
elif category == CATEGORY_DIRECT:         # DIRECTO: prompt breve, sin RAG ni herramienta
else:                                     # inalcanzable: AssertionError documenta la cobertura total
```

**Separar el plan de la generación** (`plan_route` frente a `generate`) permite que la evaluación genere dos veces sobre el mismo plan (ADR-001 §5).

**Robustez.** `Agent.answer` nunca lanza excepciones:

| Falla | Comportamiento |
|-------|----------------|
| Clasificador caído o JSON inválido | Respaldo `conceptual` → RAG. Es preferible una respuesta anclada al corpus a un "no sé". |
| Parámetros inválidos o ausentes | `CalculationResult(ok=False, error=...)` → el generador pide los datos (traza 11 de la evidencia). |
| RAG caído | Continúa sin contexto; el generador declara que el corpus no cubre el punto. |
| Generador caído | Mensaje fijo de respaldo; el error queda en la traza. |
| Entrada vacía o de más de 2000 caracteres | Se rechaza sin llamar a la API. |

## 3. Alternativas consideradas

| Alternativa | Ventaja | Por qué se descartó |
|-------------|---------|---------------------|
| **Agente autónomo con tool calling** (el LLM decide en un bucle cuándo llamar a `buscar_corpus` o `calcular`) | Flexible y capaz de combinar herramientas en una pregunta. | No es determinista: la ruta depende de un bucle de razonamiento difícil de trazar y explicar línea por línea. Puede omitir el RAG y responder con conocimiento paramétrico, lo que viola la regla de citación. El número de llamadas por mensaje (costo y latencia) no está acotado. Lo prohíbe la especificación. |
| **LangGraph / `AgentExecutor`** | Grafo de estados ya hecho. | Prohibido por la especificación. La lógica quedaría dentro del framework. |
| **Reglas por palabras clave** (`if "%" in query → calculo`) | Gratis e instantáneo. | Frágil: "¿Qué es la disponibilidad en serie?" no lleva números y es conceptual; "tres nodos de noventa y nueve por ciento" sí es cálculo. Además, no extrae los parámetros estructurados. |
| **Clasificador por embeddings** (vecino más cercano en el banco) | Sin costo de API. | Tampoco extrae los parámetros numéricos del cálculo. Distingue mal intenciones con vocabulario parecido (ver ADR-002 §5). |
| **Una sola llamada** (clasificar y responder a la vez) | Menos latencia. | El LLM tendría que decidir si usa la herramienta *después* de empezar a responder, y se perdería la separación auditable de etapas. |

## 4. Consecuencias

**Positivas**
- **Explicable.** Toda la decisión cabe en `plan_route`, unas 25 líneas.
- **Trazable.** Cada traza registra `category`, `route_taken` y `classifier` (razón, operación, parámetros, `is_fallback`).
- **Probable sin red.** `LLMClient` y `Retriever` son `Protocol`. `tests/test_router.py` usa `FakeLLM` y `FakeRetriever` y verifica temperatura, modo JSON, prompt exacto, ruta y campos de la traza. Pasan 397 pruebas sin gastar tokens.
- **Costo acotado.** Exactamente 2 llamadas al LLM por mensaje (1 si la entrada es inválida).
- **Los cálculos son exactos.** En las trazas 9 y 10, el clasificador extrajo `serie [0.999, 0.9995]` y `k_de_n {k:3, n:5, a:0.99}` desde lenguaje natural, y los números provienen de la calculadora.

**Negativas**
- **Una consulta, una ruta.** Una pregunta mixta ("¿qué es la redundancia k-de-n y cuánto da 2 de 3 con 99 %?") se resuelve solo por una ruta (calculo). Un agente autónomo podría combinar RAG y herramienta.
- **La llamada de clasificación** añade aproximadamente 1 s de latencia y su costo en tokens.
- **La calidad de la ruta depende del prompt del clasificador**, que hay que mantener coherente con el banco few-shot (fallo 2).

## 5. Fallo de decisión observado y corrección (fallo 2 de `TRAZAS_EVIDENCIA.md`)

- **Síntoma.** "En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso?" se clasificó como `conceptual` (traza 13). La ruta RAG era correcta, pero el selector inyectó ejemplos conceptuales en lugar de los de ATAM.
- **Causa raíz.** Había dos fuentes de verdad contradictorias. El prompt ponía "ATAM como método" en `conceptual`, y el banco etiquetaba todos los ejemplos de ATAM (TRA-002 a TRA-007) como `tradeoff`.
- **Corrección.** Todo lo relativo a ATAM pasó a `tradeoff` en el prompt, y se añadió un ejemplo de clasificación distinto de la pregunta que falló.
- **Verificación con DeepSeek real.** La pregunta pasó a `tradeoff` (traza 17, con ejemplos TRA-003, TRA-004 y TRA-002). Las preguntas de control mantuvieron su categoría: "¿Qué es la modificabilidad?" → `conceptual`, "¿Qué es la disponibilidad en serie?" → `conceptual`, "Dos servidores de 99 % en paralelo" → `calculo`.
- **Lección.** En un enrutamiento por categorías, **las definiciones de categoría del clasificador y las etiquetas del banco few-shot deben ser una misma especificación**. Si divergen, la Etapa 1 y la Etapa 3 trabajan con criterios distintos.
