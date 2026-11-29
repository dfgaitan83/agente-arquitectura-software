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
- **Pregunta probable: "¿por qué torch CPU?"** La VM `Standard_B2s` no tiene GPU. La variante CPU pesa unos 200 MB, frente a unos 2 GB de la versión con CUDA.
- **Pregunta probable: "¿por qué descargar el modelo en el build?"** El contenedor arranca sin depender de Hugging Face y el primer mensaje no espera la descarga.
- **`restart: unless-stopped`.** Si el proceso cae o la VM se reinicia, Docker lo vuelve a levantar.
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
