# Guía de Sustentación

Guía para explicar el agente en la sustentación técnica. Se completa fase a fase y siempre refleja el código actual.

---

## Fase 1: Infraestructura base

### `src/config.py`
- **Qué hace.** Lee todas las variables de entorno en un único lugar y las expone en `settings`, una instancia de `Settings`.
- **Por qué `@dataclass(frozen=True)`.** La configuración no puede cambiar en ejecución, lo que evita efectos secundarios ocultos. Si alguien intenta `settings.rag_top_k = 10`, Python lanza `FrozenInstanceError`.
- **Por qué `require_secrets()` y no validar al importar.** Así la calculadora y el RAG se pueden probar sin claves. El bot sí llama a `require_secrets()` al arrancar (*fail fast*).
- **`_get_int()`.** Valida que `RAG_TOP_K` y `FEWSHOT_N` sean enteros positivos.

### Docker
- **Pregunta probable: "¿por qué torch CPU?"** El servidor de producción (Render) no tiene GPU. La variante CPU pesa unos 200 MB, frente a unos 2 GB de la versión con CUDA.
- **Pregunta probable: "¿por qué descargar el modelo en el build?"** El contenedor arranca sin depender de Hugging Face y el primer mensaje no espera la descarga.
- **`restart: unless-stopped`.** Si el proceso cae o el servidor se reinicia, Docker lo vuelve a levantar.
- **Volúmenes.** `chroma_db` y `logs` sobreviven a `docker compose build`. El corpus se monta en solo lectura (`:ro`).

---

## Fase 2: Herramienta de cálculo (`src/calculator.py`)

### ¿Por qué una herramienta y no dejar que el LLM calcule?
Un LLM predice texto, no multiplica. Con $0.99 \cdot 0.999$ puede equivocarse en el quinto decimal. La herramienta es determinista: la misma entrada siempre da la misma salida y se puede probar con pytest.

### Fórmulas (con ejemplo para el tablero)

| Topología | Fórmula | Ejemplo | Intuición |
|-----------|---------|---------|-----------|
| Serie | $A = A_1 \cdot A_2 \cdots A_n$ | $0.99 \cdot 0.999 = 0.98901$ | Funciona solo si **todos** funcionan. Nunca supera al componente más débil. |
| Paralelo | $A = 1 - \prod (1 - A_i)$ | $1 - 0.01 \cdot 0.01 = 0.9999$ | Falla solo si **todos** fallan. Siempre supera al mejor componente. |
| $k$-de-$n$ | $\sum_{i=k}^{n} \binom{n}{i} a^i (1-a)^{n-i}$ | 2-de-3 con $a=0.99$: $0.029403 + 0.970299 = 0.999702$ | Binomial: probabilidad de que funcionen **al menos** $k$. Es el caso de un quórum (Raft, Zookeeper). |
| Downtime | $(1 - A) \cdot 8760$ h | $0.999 \Rightarrow 8.76$ h/año $= 525.6$ min | 8760 = 365 · 24 (año no bisiesto, convención de SLA). |
| Nueves | $A = 1 - 10^{-\text{nueves}}$ | 3 nueves $\Rightarrow 0.999$ | |

**Casos límite que demuestran que la fórmula k-de-n es coherente:**
- $k = n$ equivale a la serie ($a^n$).
- $k = 1$ equivale al paralelo ($1 - (1-a)^n$).

Las pruebas `test_k_equals_n_matches_series` y `test_k_equals_one_matches_parallel` lo verifican.

### Recorrido del código
1. **Constantes** (`HOURS_PER_YEAR`, `MAX_NINES`, `OP_*`). No hay números mágicos.
2. **`CalculatorError(ValueError)`.** Es una excepción propia, para distinguir errores de validación de bugs.
3. **Validadores privados (`_validate_*`).**
   - Rechazan `bool`, porque en Python `True == 1` y pasaría como disponibilidad 1.
   - Rechazan NaN e infinito.
   - Rechazan valores fuera de $(0, 1]$. El 0 se excluye porque un componente que nunca funciona no tiene sentido. Si el valor es mayor que 1, el error sugiere dividir entre 100, porque suele ser un porcentaje mal escrito.
   - Rechazan listas vacías y cadenas de texto.
   - Aceptan `3.0` como entero, porque el JSON del LLM a veces lo devuelve así, pero rechazan `2.5`.
4. **Funciones puras de cálculo.** Usan `math.prod`, `math.comb` y `math.fsum`. `fsum` suma con precisión extendida para reducir el error de redondeo.
5. **`execute(operation, params)`.**
   - Es el único punto de entrada que usará el router.
   - Despacha la operación con un `if / elif` explícito, coherente con la regla del proyecto.
   - Atrapa `CalculatorError` y devuelve `CalculationResult(ok=False, error=...)`. **Nunca tumba el bot.**
   - Hace una copia defensiva de `params` (`dict(params)`): la traza guarda exactamente lo recibido.
6. **`CalculationResult` inmutable + `to_dict()`.** Se serializa directo en `logs/traces.jsonl` (campo `tool_input_output`) y en el prompt del generador.

### Pruebas (`tests/test_calculator.py`)
- Son 63 pruebas con patrón Arrange-Act-Assert y **100 % de cobertura** del módulo.
- Los valores esperados están calculados a mano en los comentarios de cada prueba.
- Usan `pytest.approx` porque los floats tienen error del orden de $10^{-16}$.
- Usan `@pytest.mark.parametrize` para cubrir muchos casos inválidos sin repetir código.

```bash
pytest -v tests/test_calculator.py
pytest --cov=src.calculator --cov-report=term-missing
```

---

## Fase 3: Sistema RAG (`src/rag.py`)

### Idea central
El agente **no responde con lo que "sabe" el LLM**. Primero recupera fragmentos del corpus y después redacta solo sobre ellos, citando `source` y `page`. Así cada afirmación es verificable.

### Recorrido del código, en el orden del pipeline de ingesta
1. **Lectura → `Section`.** Una sección es la unidad mínima citable.
   - `read_pdf`: una `Section` por página, numerada desde 1 (`enumerate(..., start=1)`), igual que en el documento impreso.
   - `read_markdown`: una `Section` por encabezado `##`, con la regex `_SECTION_HEADING`. El texto previo al primer `##` es la "Sección 0", sin el título ni las citas `> ...`.
   - `load_corpus`: recorre la carpeta con `rglob` y `sorted` (orden reproducible). Excluye `FUENTES.md`. Si un archivo está dañado, lo registra con `logger.exception` y sigue: **un PDF roto no aborta la ingesta**.
2. **Chunking → `Chunk`.**
   - `chunk_text` usa ventanas de 800 caracteres con 150 de solapamiento.
   - Corta en el último espacio (`rfind`) para no partir palabras.
   - El siguiente fragmento arranca 150 caracteres antes del corte. Si ese punto cae a mitad de palabra, retrocede al inicio de la palabra. Este caso lo detectó la prueba `test_documented_example`.
   - **Por qué 800.** MiniLM trunca a 256 tokens y 800 caracteres en español son unas 170 palabras, que caben sin truncar.
   - **Por qué se fragmenta dentro de cada sección.** Así ningún fragmento mezcla dos páginas y la cita siempre es exacta.
3. **IDs deterministas (`_chunk_id`).** SHA-1 de `fuente|página|índice`. Re-ingestar produce los mismos IDs.
4. **Embeddings (`RagIndex._embed`).**
   - Usa `SentenceTransformer("all-MiniLM-L6-v2")` con `normalize_embeddings=True`. Con vectores de norma 1, la similitud coseno es el producto punto.
   - El modelo se carga de forma perezosa, solo la primera vez.
   - Se vectoriza "encabezado + texto" (`Chunk.embedding_text`). Primero se probó con "título del documento + sección", pero el título se repite en todas las secciones de un archivo y las volvía indistinguibles. Se midió: el MRR pasó de 0,786 a 0,821.
5. **ChromaDB.**
   - `PersistentClient` en disco, con telemetría desactivada.
   - Colección con `{"hnsw:space": "cosine"}`.
   - `embedding_function=None`: **nosotros** calculamos los vectores, Chroma solo los almacena y busca.
   - `ingest(reset=True)` borra y recrea la colección para que no queden fragmentos de documentos eliminados.
6. **Búsqueda (`search`).**
   - Embedding de la pregunta, luego `collection.query(n_results=k)`.
   - `score = 1 − distancia_coseno`.
   - Valida `top_k >= 1` y devuelve una lista vacía si la pregunta está vacía o el índice no tiene documentos.
7. **`format_context`.** Numera los fragmentos como `[1] Fuente: ... | Sección ... | score ...` para que el generador (Fase 4) pueda citar.

### Preguntas probables
- **"¿Por qué el corpus no son los libros originales?"** Los libros tienen derechos de autor. El corpus son síntesis propias en español, y cada documento declara su fuente con capítulo; `FUENTES.md` trae las referencias completas. Para agregar PDFs oficiales (por ejemplo, el reporte del ATAM del SEI) basta con copiarlos al corpus y re-ingestar: se citan por página.
- **"¿Por qué en español?"** Para que coincida con el idioma de las preguntas por Telegram.
- **"¿Limitaciones?"** `all-MiniLM-L6-v2` está entrenado sobre todo en inglés. En la prueba preliminar acertó en 12 de 14 preguntas (86 %). Los fallos fueron entre secciones muy parecidas, como "vista de procesos" frente a "vista física". El modelo está fijado por el stack del proyecto; la alternativa sería un modelo multilingüe, que es más pesado.
- **"¿Qué son los ADRs del dominio?"** Tres decisiones de ejemplo sobre un sistema ficticio ("PedidosUni"), en formato de Nygard. Sirven para que el agente responda preguntas de patrones y trade-offs con un caso concreto.

### Comandos para la demostración
```bash
python -m src.rag ingest
python -m src.rag search "¿Qué es un punto de sensibilidad en ATAM?" --k 4
pytest tests/test_rag.py -v
```

---

## Fase 4: Motor de decisión y bot de Telegram

### Mapa de archivos (una responsabilidad por archivo)

| Archivo | Etapa | Qué explicar |
|---------|-------|--------------|
| `src/prompts.py` | 1 y 4 | Textos de los prompts y tupla `CATEGORIES`. Separarlos del código permite revisar los prompts sin tocar la lógica. |
| `src/router.py` | 1, 2 y 4 | `classify`, `parse_classification`, `Agent.answer` (el `if/elif`), `_generate` y `DeepSeekClient`. |
| `src/fewshot.py` | 3 | `load_examples` (validación del banco) y `FewShotSelector.select`. |
| `src/traces.py` | 5 | `Trace` (dataclass inmutable) y `TraceLogger.write` (JSONL con lock). |
| `src/bot.py` | Canal | Long polling, typing, límite de tasa, división de mensajes y manejador de errores. |

### Recorrido de `Agent.answer()` (el corazón del agente)
1. **Validación de entrada.** Una consulta vacía o de más de 2000 caracteres se responde sin llamar a la API y queda en la traza con ruta DIRECTO.
2. **Etapa 1: `classify()`.**
   - Usa `temperature=0`, para que la misma pregunta dé siempre la misma categoría, y `json_mode=True`, que envía `response_format={"type": "json_object"}`. DeepSeek exige que la palabra "json" aparezca en el prompt.
   - `parse_classification()` busca el objeto `{...}` con una regex, lo parsea y valida que la categoría esté en `CATEGORIES`.
   - Si falla, usa **`conceptual` como respaldo**: es preferible una respuesta anclada al corpus a un "no sé".
3. **Etapa 3: few-shot.** Se ejecuta antes del enrutamiento porque solo depende de la categoría. `select()` hace tres pasos:
   - filtra la **misma categoría** (criterio obligatorio);
   - ordena por **Jaccard** = |palabras comunes| / |palabras totales|, sin tildes ni palabras vacías;
   - toma los 3 primeros, con desempate por id.
4. **Etapa 2: el `if / elif`.** Es explícito y explicable línea por línea:
   - `calculo` → `calculator.execute(operacion, parametros)`. El resultado (incluso un error de validación) se pasa como JSON al generador. **No se consulta el RAG.**
   - `conceptual / patron / tradeoff` → `self._retriever.search(query, 4)` y luego `format_context()`.
   - `directo` → prompt corto, sin RAG ni herramienta.
   - `else` → `AssertionError`. Es inalcanzable, porque el parser solo devuelve categorías válidas, y documenta que todas las ramas están cubiertas.
5. **Etapa 4: `_generate()`.** Arma `[system, ejemplo-usuario, ejemplo-asistente, … , contexto + pregunta]`.
   - Los ejemplos van como turnos previos de la conversación: el modelo imita su estructura **sin cambiar sus pesos**. Eso es el few-shot dinámico.
   - Usa `temperature=0.3`: redacción fluida, pero sin creatividad que invente datos.
6. **Etapa 5: traza.** Se construye un `Trace` con los 10 campos exigidos, más `classifier` y `error`, y se escribe **antes** de responder en Telegram.

### Por qué inyección de dependencias
`Agent` recibe `llm`, `retriever`, `selector` y `tracer` como parámetros, y `LLMClient` y `Retriever` son `Protocol`. En producción `build_agent()` entrega DeepSeek y ChromaDB reales; en pytest se entregan `FakeLLM` y `FakeRetriever`. Así **las 171 pruebas no gastan tokens** y verifican exactamente qué prompt, temperatura y modo JSON recibió el modelo.

### Manejo de errores (pregunta segura en la sustentación)

| Falla | Comportamiento |
|-------|----------------|
| Clasificador caído o JSON inválido | Categoría `conceptual` con `is_fallback=True` en la traza. |
| Parámetros de cálculo inválidos (ej. `99.9`) | La herramienta devuelve `ok=False` con el error y el generador le pide al usuario corregir los datos. |
| RAG caído | Continúa sin contexto; el generador dice que el corpus no cubre el punto y el error queda en la traza. |
| Generador caído | Mensaje amable fijo (`FALLBACK_ERROR_MESSAGE`) y error en la traza. |
| Banco few-shot ausente o corrupto | Funciona sin ejemplos (degradación elegante). |
| Error inesperado en Telegram | `error_handler` lo registra y avisa al usuario; el bot sigue vivo. |
| Escritura de traza falla | Se registra en el log, pero se responde igual. |

### Bot (`src/bot.py`)
- **Por qué `asyncio.to_thread`.** El SDK de OpenAI y ChromaDB son bloqueantes. Si corrieran en el bucle de eventos, el bot dejaría de atender a otros usuarios y no podría enviar "escribiendo...".
- **Por qué reenviar `typing` cada 4 s.** Telegram muestra la acción solo unos 5 s y una respuesta con RAG tarda de 4 a 20 s.
- **`RateLimiter`.** Ventana deslizante con `deque`: se descartan las marcas de hace más de 60 s y se permiten 8 mensajes. Protege la cuota de DeepSeek.
- **`logging.getLogger("httpx").setLevel(WARNING)`.** En nivel INFO, httpx imprime `https://api.telegram.org/bot<TOKEN>/getUpdates`, lo que filtraría el token en `docker logs`.

### Verificación real (2026-11-29, DeepSeek en vivo)

| Pregunta | Categoría → ruta | Evidencia |
|----------|------------------|-----------|
| Estados del Circuit Breaker | patron → RAG | 4 fragmentos (top: `patrones_sistemas_distribuidos.md`, Sección 4, score 0,66). La respuesta cita archivo y sección. |
| 3 réplicas de 99,5 % con quórum 2 de 3 | calculo → HERRAMIENTA | El clasificador extrajo `k_de_n {k:2, n:3, availability:0.995}`. Resultado: 0,99992525, 39,29 min/año. |
| Latencia vs consistencia multirregión | tradeoff → RAG | Cita la Sección 6 (PACELC) y la Sección 7 de `tradeoffs_y_atam.md`. |
| "Hola, ¿quién ganó el mundial de 2022?" | directo → DIRECTO | Aclara el alcance y sugiere preguntas válidas. |

Ajuste tras la verificación: la respuesta de tradeoff empezaba con "El corpus sí cubre este punto". Se ajustó la regla 3 del prompt del generador: "si sí la contiene, responde directamente".

### Comandos para la demostración
```bash
python -m src.router "¿Qué disponibilidad tienen dos servidores de 99 % en paralelo?"
pytest tests/test_router.py -v
python -m src.bot
```

---

## Fase 5: Banco few-shot y evaluación

### Banco `data/examples.json` (100 ejemplos)
- **Por qué se genera con un script (`data/build_examples.py`).** Escribir a mano 75 citas como "Sección 4: Circuit Breaker (cortocircuito)" es propenso a errores. Los ejemplos usan marcadores (`{D4}`) y el script inserta la etiqueta exacta que produce `src/rag.py`. Un ejemplo con una cita falsa enseñaría al modelo a inventar citas.
- **Cálculo.** Las 25 respuestas usan la salida real de `execute()`. La prueba `test_calculation_answers_contain_exact_tool_output` recalcula cada una.
- **Distribución.** 25 ejemplos por categoría técnica. `directo` no tiene ejemplos, porque su prompt es corto y no cita.
- **Cómo se usa en tiempo de ejecución.** `FewShotSelector` filtra la categoría, ordena por Jaccard y toma 3. Los ejemplos entran como turnos previos `user`/`assistant`.

### Evaluación del RAG (`eval/evaluate_rag.py`)
- **Métricas.**
  - **Hit Rate @ 4** = preguntas cuyo documento y sección esperados aparecen en el top-4, divididas entre el total.
  - **MRR** = promedio de 1/posición. Premia que la sección correcta salga primero.
- **Aislamiento.** No usa el LLM, así que se mide solo la recuperación.
- **Resultado (corpus original de 94 fragmentos).** **14/18 = 77,8 %**, MRR 0,750. Tras ampliar el corpus a 191 fragmentos: 13/18 = 72,2 %, MRR 0,597 (ver la sección final).
  - Fallos: RAG-02, RAG-11, RAG-12 y RAG-15.
  - En RAG-11 y RAG-15 el recuperador trajo la **sección vecina del mismo documento**. El modelo de embeddings (entrenado sobre todo en inglés) distingue mal secciones parecidas en español.
  - **No se ajustó nada para mejorar este número.** Ajustar el sistema mirando el conjunto de prueba sería sobreajuste. La alternativa (un modelo multilingüe o una búsqueda híbrida por palabras clave) se discute en el ADR-002.

### Comparación con vs. sin few-shot (`eval/compare_fewshot.py`)

**Control de variables (la pregunta más probable del jurado).**
1. `classify()` se ejecuta **una sola vez** por pregunta.
2. `Agent.plan_route()` se ejecuta **una sola vez**: los mismos fragmentos RAG o el mismo resultado de la herramienta. Para garantizarlo, el `if/elif` se extrajo de `answer()` a `plan_route()`, que devuelve un `RoutePlan` inmutable.
3. `Agent.generate(plan, fewshot)` se llama dos veces: con `fewshot=[]` y con los 3 ejemplos. Lo demás es idéntico.

**Cero fuga de datos.**
- Las 10 preguntas son escenarios concretos (ERP heredado, etcd, fintech, streaming…). Sus temas se **excluyeron** del banco.
- Antes de gastar tokens, `check_leakage()` compara cada pregunta con las 100 del banco: coincidencia literal, Jaccard (≥ 0,5 = fuga) y coseno de embeddings (≥ 0,90 = reformulación).
- **El detector encontró una fuga real.** CMP-10 (etcd, quórum 3 de 5) y el ejemplo CAL-018 (clúster de consenso 4 de 7 por mayoría) tenían Jaccard 0,50: la misma pregunta con otros números. Se corrigió **el banco**, no la prueba: CAL-018 pasó a un escenario de capacidad. Máximos finales: Jaccard 0,357 y coseno 0,804.

**Rúbrica.** 5 criterios binarios, tomados de las reglas del system prompt:

| Criterio | Ruta RAG | Ruta HERRAMIENTA |
|----------|----------|------------------|
| C1 anclaje | ≥ 1 cita que coincide con un fragmento recuperado | Disponibilidad exacta de la herramienta |
| C2 fidelidad | 0 citas a secciones no recuperadas | Downtime exacto |
| C3 fuentes | Línea final `Fuentes:` | Ídem |
| C4 extensión | Entre 80 y 250 palabras | Ídem |
| C5 formato | Sin `#`, `**` ni tablas | Ídem |

**Resultados.**

| Corrida | Sin few-shot | Con few-shot |
|---------|--------------|--------------|
| v1 (`eval/results/v1_compare_fewshot.md`) | 5,00 | **4,60** |
| v2 (`eval/results/compare_fewshot.md`) | 5,00 | **5,00** (citas válidas 3,1 frente a 2,8; 162 frente a 178 palabras) |

**Qué falló en v1 y cómo se corrigió (fallo de decisión documentado).**
1. **Contaminación de citas (CMP-03).** El RAG no recuperó la sección de CQRS. Sin few-shot, el modelo citó lo que tenía. Con few-shot, **copió la cita de CQRS del ejemplo PAT-014**, que no estaba en su contexto.
   - Corrección: el prefijo `FEWSHOT_USER_PREFIX` en `src/router.py` advierte que las citas del ejemplo pertenecen a otro contexto, y `RAG_USER_TEMPLATE` termina con "cita únicamente archivos y secciones que aparezcan en el CONTEXTO".
   - En v2, CMP-03 responde "El corpus disponible no cubre este punto" y cita solo lo recuperado.
2. **El banco contradecía al prompt.** Las respuestas de cálculo tenían de 37 a 63 palabras (el mínimo es 80) y el modelo las imitó.
   - Corrección: se completaron los ejemplos (supuestos del cálculo, interpretación).
   - Para que no vuelva a pasar, `tests/test_examples_bank.py` exige que los 100 ejemplos cumplan la rúbrica.

**Conclusión.**
- Con un system prompt estricto y `deepseek-chat`, el cumplimiento de formato ya está en el techo sin ejemplos.
- El few-shot aporta más citas por respuesta y más concisión.
- Su riesgo real es que **un banco de mala calidad empeora las respuestas** (v1).
- Limitación: con 10 preguntas y una rúbrica de formato, la diferencia de contenido no se mide. Un juez de contenido (humano o LLM) sobre `compare_fewshot_respuestas.md` sería el siguiente paso.

### Comandos para la demostración
```bash
python data/build_examples.py
python -m eval.evaluate_rag
python -m eval.compare_fewshot --only-leakage
pytest tests/test_examples_bank.py -q
```

---

## Fase 6: Decisiones, evidencia y guion de la sustentación

### Los 3 ADRs del agente en una frase cada uno
- **ADR-001.** DeepSeek por API porque una VM de 4 GB sin GPU no puede alojar un LLM útil. El few-shot dinámico es por categoría porque la Ruta 2 adapta el contexto, no los pesos. La evaluación mostró que su valor depende de la calidad del banco.
- **ADR-002.** Se fragmenta **dentro** de cada sección o página para que la cita sea exacta, con 800/150 para no superar los 256 tokens de MiniLM. El 77,8 % se explica por secciones vecinas en español.
- **ADR-003.** Clasificar en JSON con `temperature=0` y enrutar con `if/elif` es determinista, trazable y se prueba sin red. Un agente autónomo podría saltarse el RAG y no se puede explicar línea por línea.

### Los dos fallos de decisión (pregunta casi segura del jurado)

| | Fallo 1: CMP-03 | Fallo 2: ATAM |
|--|-----------------|---------------|
| **Etapa** | 3 y 4 (few-shot y generación) | 1 (clasificación) |
| **Síntoma** | Citó `patrones_sistemas_distribuidos.md, Sección 1` (CQRS) sin que estuviera en el contexto | Una pregunta de punto de compromiso se clasificó como `conceptual` |
| **Causa raíz** | El RAG no recuperó CQRS y el modelo copió la cita del ejemplo PAT-014 | El prompt ponía ATAM en `conceptual` y el banco lo etiquetaba `tradeoff` |
| **Corrección** | `FEWSHOT_USER_PREFIX` + recordatorio en `RAG_USER_TEMPLATE` | ATAM movido a `tradeoff` en el prompt + un ejemplo de clasificación |
| **Verificación** | v2: 0 citas inválidas; responde "el corpus no cubre este punto" | Traza 17: `tradeoff`, con ejemplos TRA-003/004/002; los controles sin cambio |
| **Evidencia** | `eval/results/v1_*` frente a `compare_fewshot*`, TRAZAS §3 | `logs/traces_evidencia.jsonl` líneas 13 y 17, TRAZAS §4 |

**Mensaje para el jurado.** Los dos fallos se encontraron **midiendo**, no por intuición. En los dos, la causa raíz fue una **inconsistencia entre dos artefactos** (el banco frente al prompt). La corrección se verificó con datos reales y quedó protegida por pruebas (`tests/test_examples_bank.py`).

### Preguntas difíciles y respuestas cortas
- **"¿Por qué el few-shot no mejora el puntaje en v2?"** Porque la rúbrica mide formato y el system prompt ya lo garantiza: hay techo. El few-shot aportó más citas por respuesta y más concisión. Medir el contenido requeriría un juez; queda declarado como limitación.
- **"¿No hiciste trampa ajustando el sistema con el conjunto de prueba?"**
  - En el RAG, no se tocó nada tras ver el 77,8 %.
  - En el few-shot, se corrigieron defectos **del banco y del prompt** que eran violaciones de las propias reglas del sistema (longitud mínima, citas fuera de contexto), no ajustes a las preguntas.
  - Se conserva la corrida v1 para que cualquiera vea el antes y el después.
- **"¿Qué pasa si DeepSeek se cae?"**
  - Clasificador caído → `conceptual` (respuesta anclada al RAG).
  - Generador caído → mensaje de respaldo.
  - En ambos casos el error queda en la traza y el bot no se detiene.
- **"¿Cómo sabes que el bot no responde con conocimiento propio?"**
  - La regla 1 del system prompt lo exige.
  - La rúbrica C2 detecta citas a secciones no recuperadas.
  - CMP-03 y la traza 8 muestran al agente diciendo "el corpus no cubre este punto" cuando no hay contexto.
- **"¿Por qué no LangGraph?"** Lo prohíbe la especificación. Además, toda la decisión cabe en `plan_route`, unas 25 líneas legibles, y se prueba con `FakeLLM`.
- **"¿Cuánto cuesta un mensaje?"**
  - Exactamente 2 llamadas al LLM: clasificación (unos 300 tokens de salida como máximo) y generación (hasta 900).
  - El few-shot añade cerca de 1 000 tokens de entrada.
  - Los embeddings son locales y gratuitos.

### Guion de la demostración en vivo (unos 10 minutos)
1. **Arquitectura (1 min).** Diagrama de 5 etapas del README §2 y `docker compose ps` mostrando el contenedor productivo en estado `Up`.
2. **Telegram en vivo (4 min)**, una pregunta por ruta, mientras otra terminal muestra `tail -f logs/traces.jsonl`:
   - `/start`
   - Después de una respuesta RAG: `/evidencia` (fragmento literal y enlace a GitHub) y `/fuente` (el documento real).
   - "¿Cuáles son los estados del patrón Circuit Breaker?" → RAG, citas de la Sección 4.
   - "Tengo 3 réplicas de 99,5 % con quórum 2 de 3, ¿qué disponibilidad tengo?" → HERRAMIENTA, 0,99992525.
   - "¿Qué compromiso hay entre latencia y consistencia en una base multirregión?" → RAG tradeoff, PACELC.
   - "¿Me recomiendas una receta de arepas?" → DIRECTO.
3. **Código (3 min).** `Agent.answer` → `classify` → `plan_route` (el `if/elif`) → `FewShotSelector.select` → `_generate` → `TraceLogger.write`.
4. **Evidencia (2 min).**
   - `pytest -q` (501 en verde y 1 omitida, sin tokens).
   - `eval/results/rag_eval.md`.
   - El caso CMP-03 en `TRAZAS_EVIDENCIA.md`.

### Checklist antes de la sustentación
- [ ] Rotar las credenciales que se compartieron durante el desarrollo (DeepSeek: nueva key; Telegram: `/revoke` en @BotFather) y actualizarlas en el panel de Render (*Environment*).
- [ ] Render en verde: `https://agente-arquitectura-software.onrender.com/health` → 200 y el bot respondiendo `/start`.
- [ ] Cron externo de `/health` (cada 5 min) activo.
- [ ] **No** ejecutar el bot en local a la vez que Render (409 Conflict).
- [ ] Una terminal con `tail -f logs/traces.jsonl` lista para mostrar las trazas en vivo.

---

## Despliegue productivo: contenedor Docker aislado

### Qué se desplegó y por qué así
- **Historial.** El plan era una VM de Azure, pero la suscripción se bloqueó. Hugging Face Spaces con Docker pasó a exigir un plan de pago.
- **Primera decisión.** Correr **la misma imagen Docker** con `docker compose up -d --build` en Docker Desktop (sección actual).
- **Decisión final.** Producción en **Render.com** con el mismo `Dockerfile` (ver "Despliegue en Render.com" más abajo), porque no depende de que el equipo del autor esté encendido.
- **Por qué es válido como producción del bot.** El long polling solo abre conexiones **salientes**: no hay puertos expuestos, ni IP pública, ni certificados. Lo único que cambia entre "local" y "VM en la nube" es la máquina que ejecuta el mismo `docker compose`.
- **Por qué no quedó código de Hugging Face.** El servidor HTTP del puerto 7860 solo existía para el healthcheck de HF, así que se **revirtió** (YAGNI): un puerto abierto sin necesidad es superficie de ataque.
- **Qué se conservó.** El manejo de `InvalidToken` sin filtrar el token: es una mejora de seguridad válida en cualquier entorno.

### Lo que el jurado puede verificar en vivo
```bash
docker compose ps                                   # agente-arquitectura · Up · restart unless-stopped
docker compose logs --tail=20                       # "Application started", sin errores
docker compose exec agente python -m src.router "¿Qué es el patrón Saga?"   # pipeline dentro del contenedor
tail -f logs/traces.jsonl                           # trazas persistidas en el volumen del host
```

### Recorrido del `docker-compose.yml` (pregunta probable)
- **`env_file: .env`.** Los secretos se inyectan al arrancar. No están en la imagen (`.dockerignore`) ni en git (`.gitignore`).
- **`environment:`.** Fija las rutas internas del contenedor (`/app/data/chroma_db`, `/app/logs`…).
- **`volumes:`.** El índice y las trazas sobreviven a `docker compose up --build`. El corpus está en solo lectura (`:ro`).
- **`restart: unless-stopped`.** Si el proceso muere (por ejemplo, por un `SystemExit(1)` con un token inválido) o Docker se reinicia, el contenedor vuelve. Solo no vuelve si se detiene a mano.
- **`logging`.** Rotación de 10 MB × 3, para no llenar el disco.

### Verificación registrada (2026-11-30)
- `Container agente-arquitectura Started`, con `RestartPolicy=unless-stopped`.
- Logs: `Bot iniciado en modo Long Polling.` y `Application started`, sin errores. El token es válido.
- `docker compose exec` con una consulta real → `calculo` / `HERRAMIENTA`, A = 0.9999 en 1,9 s, `error=None`. La clave de DeepSeek es válida y la traza quedó en el volumen.

### Limitación declarada (y por qué se pasó a Render)
"24/7" en un equipo local depende de que el equipo esté encendido, sin suspensión y con Docker Desktop iniciando con la sesión. Para una disponibilidad real de servidor, el mismo `docker compose up -d --build` se ejecuta en cualquier VM Linux con `systemctl enable docker` (README §9). Si el jurado pregunta por la disponibilidad del propio despliegue, este es un buen ejemplo de trade-off disponibilidad frente a costo: ADR-001 y `disponibilidad_y_slas.md` §6.

---

## Ampliación del corpus: temario completo

### Qué se añadió
Cinco documentos que cubren el temario que faltaba:
- IEEE 1471 / ISO/IEC/IEEE 42010, rol del arquitecto, RF/RNF, ASR y Matriz ASR;
- ISO/IEC 25010 (8 características y 31 subcaracterísticas), escenarios, Utility Tree [Importancia, Dificultad], matriz impacto-esfuerzo y estructura de ADRs;
- tuberías y filtros, MVC, Arquitectura Limpia, Hexagonal, Capas y EDA;
- monolito tradicional, modular y microservicios, DDD, REST/GraphQL/gRPC, ACID/BASE y Saga;
- Zero Trust y RAG frente a fine-tuning.

Todos tienen fuentes reales (`FUENTES.md` [25]–[41]). El corpus pasó de 94 a **191 fragmentos**.

### Tres cambios de código que conviene explicar
1. **`read_markdown` entiende `###`.** Cada subsección es una unidad citable `"Sección 2.5: Las 8 características… › Fiabilidad"`, y el título del padre entra en el texto vectorizado para conservar el contexto. Los documentos viejos no usan `###`, así que sus etiquetas no cambiaron (las 100 citas del banco few-shot siguen siendo válidas).
2. **`corpus_fingerprint()` y `RagIndex.is_stale()`.** El índice vive en un volumen Docker y antes solo se creaba si estaba vacío: reconstruir la imagen **no** cargaba el corpus nuevo. Ahora una huella SHA-256 del corpus detecta cualquier cambio y `build_agent()` re-indexa al arrancar.
3. **Definiciones del clasificador ampliadas (`src/prompts.py`).** La verificación mostró que "¿Cuáles son los tres principios de Zero Trust?" se clasificaba como `directo` (fuera del dominio), y el RAG nunca se consultaba. **Ampliar el corpus sin ampliar el clasificador deja parte del conocimiento inalcanzable.** Es la misma lección del fallo 2 (ATAM): el corpus, el banco y el prompt del clasificador son una sola especificación.

### Pregunta probable: "¿Mejoró o empeoró el RAG?"
Las dos cosas, y se midieron por separado:
- **Cobertura del temario:** 12/12 preguntas nuevas con el documento correcto en la posición 1 y 0 respuestas "el corpus no cubre", verificado con `python -m eval.verify_temario`. Se aclara que esas preguntas se usaron para depurar, así que no son una evaluación ciega.
- **Precisión en la evaluación formal original:** Hit Rate de 77,8 % a 72,2 % y MRR de 0,750 a 0,597. El solapamiento temático entre documentos viejos y nuevos, con un modelo de embeddings débil en español, desplaza secciones esperadas.
- **No se tocó el dataset.** Las mitigaciones (deduplicar, búsqueda híbrida y un modelo multilingüe) están en ADR-002 §7.

---

## PDFs oficiales en el corpus

### Qué responder si preguntan "¿el bot usa documentos reales?"
Sí. Además de las síntesis, indexa dos **PDFs reales en español, sin modificar**:
- el *Modelo de madurez de confianza cero v2.0* de CISA, traducción oficial y de dominio público;
- el artículo "Norma ISO/IEC 25000" de la Revista TIA (Universidad Distrital), de acceso abierto.

Cada página se cita con su número:
- "¿Cuáles son los cinco pilares del modelo de madurez de confianza cero de CISA?" → responde citando `01_cisa…pdf, Página 10`;
- "¿Qué divisiones tiene la familia ISO/IEC 25000?" → responde citando `02_articulo…pdf, Página 2`.

### Por qué no hay PDFs en inglés (decisión medida, ADR-002 §8)
- NIST SP 800-207 y AWS Well-Architected se descargaron, pero en un experimento el PDF de NIST **nunca** salió en el top-4 de las 18 preguntas.
- AWS (4 421 fragmentos) bajó el Hit Rate a 66,7 % y la ingesta a 373 s.
- MiniLM no conecta preguntas en español con texto en inglés. El requisito "todo en español" es también la decisión técnica correcta, y `tests/test_corpus_idioma.py` lo hace cumplir.

### Código nuevo: anclar las páginas de PDF a su documento
- `read_pdf` toma el título del **nombre del archivo** (`_title_from_filename`), porque los metadatos de los PDFs suelen ser basura.
- `Chunk.embedding_text()` antepone ese título a cada página.
- Sin esto, una página de CISA salía primera para una pregunta sobre MVC, porque "Página 9" no aporta contexto semántico. Con el anclaje, la evaluación volvió a 72,2 % y el temario a 12/12.

### Cómo añadir más PDFs en vivo
Copiar el PDF en español en `data/corpus/` con un nombre descriptivo (por ejemplo `05_guia_microservicios_es.pdf`) y ejecutar `docker compose restart`. La huella SHA-256 del corpus cambia y el bot re-indexa solo al arrancar.

---

## Presentación en Telegram y auditoría de fuentes

### Qué cambió (sin fine-tuning)
1. **System prompt (`src/prompts.py`, reglas 2 y 5).** Pide una sola cita por párrafo o viñeta y permite un título breve terminado en ":".
2. **Banco few-shot.** Se regeneró con `_dedupe_citations()`: si los ejemplos repitieran la cita en cada oración, el modelo la repetiría. Siete ejemplos quedaron por debajo de 80 palabras al quitar citas y se completaron con una frase; `tests/test_examples_bank.py` lo exige.
3. **Formateo de Telegram (`src/telegram_format.py`).** Es una función pura que convierte el texto del LLM en HTML seguro.

### La pregunta clave: "¿por qué el LLM sigue escribiendo `[Fuente: …]` si en Telegram no se ve?"
Porque **la evaluación puntúa el texto crudo**. La rúbrica C1/C2 detecta citas válidas e inventadas con ese patrón, y el formato visual se aplica solo al enviar a Telegram. Así se separa el **contenido** (lo que se evalúa) de la **presentación** (lo que ve el usuario). Verificado: la comparación con y sin few-shot sigue en 5,00/5, y las citas repetidas en un mismo párrafo bajaron de 25 % a 4 % (sin few-shot).

### Recorrido de `format_answer_html()` (en orden)
1. Las citas se cambian por marcadores internos `\x00n\x00` y se acumulan, sin duplicados y en orden, en la lista de fuentes.
2. Se quita la línea cruda `Fuentes:` (la reemplaza el bloque visual).
3. **`html.escape()`** sobre todo el texto del LLM. Ningún `<` del modelo puede convertirse en una etiqueta.
4. Nombres de archivo → `<code>` (Telegram tomaría `.md` como dominio de Moldavia).
5. Viñetas → `•` y títulos → `<b>`.
6. Marcadores → `<i>[n]</i>`, bloque `📚 Fuentes consultadas` y, en RAG, la pista de `/evidencia`.

### Comandos de auditoría
- **`/evidencia`:**
  - El bot guarda por `chat_id` la última consulta y sus `RetrievedChunk` (texto literal, documento, sección/página y score) en un `EvidenceStore` acotado a 1000 chats (LRU).
  - Envía un mensaje por fragmento con el texto en `<blockquote>`.
  - El enlace a GitHub apunta a la sección exacta: `markdown_anchor()` repite la numeración del RAG y el algoritmo de anclas de GitHub, incluidos los duplicados `-1`, `-2`.
- **`/fuentes` y `/fuente <archivo>`:** envían el archivo **real** del corpus, con la página o sección recuperada en el pie.
- **Seguridad.** Path traversal bloqueado con `resolve()` + `is_relative_to()` (también para enlaces simbólicos) y lista blanca de extensiones. Las pruebas intentan `../.env`, `/etc/passwd`, `adr_dominio/../../.env`, rutas de Windows y bytes nulos.

### Compatibilidad
`AgentResponse` ganó el campo `chunks`. Si un agente no lo entrega, el bot responde en texto plano como antes, y por eso **las 428 pruebas anteriores pasan sin modificarse**.

---

## Despliegue en Render.com (Free Web Service)

### Qué cambió
- **`src/health.py`.** Healthcheck HTTP en `$PORT`, que solo se activa si la variable existe. Es un `ThreadingHTTPServer` en un hilo daemon que responde `200 {"status": "ok"}` a cualquier `GET`. `main()` lo inicia **antes** de `build_agent()`, para que Render vea el puerto abierto desde el primer segundo.
- **`Dockerfile`.**
  - `RUN python -m src.rag ingest`: el índice se construye en el build.
  - `OMP_NUM_THREADS=1`, `TOKENIZERS_PARALLELISM=false` y `MALLOC_ARENA_MAX=2`.
- **`render.yaml`.** Infraestructura como código sin secretos (`sync: false`), con `numInstances: 1`.

### Pregunta probable: "¿por qué construir el índice en la imagen?"
Por una **medición**, no por intuición:
- la ingesta de 391 fragmentos (el corpus de ese momento) llega a **664 MB** de RAM y Render Free da **512 MB**;
- un proceso que solo carga el índice ya construido y responde usa **444 MB**;
- con el corpus actual (**1557 fragmentos**, tras añadir el libro de Reynoso) la ingesta es todavía más pesada, así que indexar en el build es aún más necesario.

Con el índice dentro de la imagen, el arranque en Render nunca indexa: la huella SHA-256 del corpus coincide y `is_stale()` devuelve `False`. Es un trade-off: la imagen pesa un poco más y el build tarda más, a cambio de un arranque viable en 512 MB.

### Pregunta probable: "¿es realmente 24/7?"
- **El problema.** Render suspende los servicios gratuitos sin tráfico HTTP entrante, y el long polling es tráfico **saliente**, así que no cuenta.
- **La mitigación.** Un monitor externo gratuito consulta `/health` cada 5 minutos. Para eso sirve también el healthcheck.
- **Lo que no puede pasar.** No debe haber dos instancias del bot a la vez: Telegram responde `409 Conflict`. Por eso `numInstances: 1` y no se ejecuta el bot en local mientras corre en Render.

Es un buen ejemplo de **disponibilidad frente a costo** (`disponibilidad_y_slas.md` §6): el plan gratuito cambia disponibilidad garantizada por costo cero.
