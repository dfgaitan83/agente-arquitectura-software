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
