# ADR-001: DeepSeek `deepseek-chat` como LLM y Few-Shot Dinámico por categoría como técnica de adaptación

- **Estado:** Aceptado (2026-11-29). Revisado tras la evaluación de la Fase 5.
- **Formato:** Nygard (2011): contexto, decisión, alternativas, consecuencias.
- **Relacionados:** [ADR-002](ADR-002-estrategia-chunking-e-indexacion-rag.md) (RAG), [ADR-003](ADR-003-criterio-logica-decision-y-enrutamiento.md) (enrutamiento).

## 1. Contexto

El agente responde preguntas de Arquitectura de Software por Telegram. Cumple dos funciones de lenguaje:
1. clasificar cada consulta en 5 categorías y extraer parámetros numéricos en JSON;
2. redactar la respuesta final citando estrictamente el contexto recuperado.

Restricciones del proyecto:

| Restricción | Implicación |
|-------------|-------------|
| Modalidad académica **Ruta 2: Few-Shot Dinámico** | La adaptación al dominio no puede cambiar los pesos del modelo: se hace cambiando el contexto del prompt. |
| Servidor sin GPU (plan original: VM Azure `Standard_B2s`, 2 vCPU y 4 GB; producción final: Render Free, 512 MB) | No es viable alojar un LLM local de calidad suficiente. El modelo debe consumirse por API. |
| Presupuesto personal y operación 24/7 | Costo por token bajo; dos llamadas por mensaje (clasificar + generar). |
| Sustentación línea por línea | SDK simple y conocido. Nada de frameworks de agentes. |
| Salida estructurada para el clasificador | El proveedor debe soportar un modo JSON. |

## 2. Decisión

### 2.1 Modelo: `deepseek-chat` mediante el SDK oficial `openai`
- `DeepSeekClient` (`src/router.py`) crea `OpenAI(base_url="https://api.deepseek.com")` con `timeout=60` y `max_retries=2`. La API de DeepSeek es compatible con la de OpenAI.
- **Clasificador:** `temperature=0` y `response_format={"type": "json_object"}`, con `max_tokens=300`.
- **Generador:** `temperature=0.3` y `max_tokens=900` (200 en la ruta DIRECTO).
- Los errores del SDK se convierten en `LLMError`, y el pipeline degrada con elegancia (ver ADR-003).

### 2.2 Few-shot dinámico (`src/fewshot.py`)
- **Banco.** `data/examples.json` tiene 100 ejemplos resueltos, **25 por cada categoría técnica** (`conceptual`, `patron`, `calculo`, `tradeoff`). Lo genera `data/build_examples.py`: citas exactas del corpus y números de `src/calculator.py`.
- **Selección (modo `categoria`, activo):**
  1. filtrar los ejemplos de la **misma categoría** que asignó el clasificador;
  2. ordenarlos por índice de Jaccard entre las palabras de la consulta y las de la pregunta del ejemplo;
  3. tomar `N = 3`, con desempate por id.
- **Inyección.** Los ejemplos entran como pares de turnos `user`/`assistant` antes del mensaje final. Cada pregunta de ejemplo lleva `FEWSHOT_USER_PREFIX`, que advierte que sus citas no se reutilizan (corrección de v1, ver §5).
- **Modos alternativos:** `coseno` (embeddings, para comparar) y `ninguno` (línea base de la evaluación).

## 3. Alternativas consideradas

| Alternativa | Por qué se descartó |
|-------------|---------------------|
| GPT-4o / GPT-4.1 (OpenAI) | Calidad comparable, pero un costo por token notablemente mayor para operar 24/7. El SDK sería el mismo, así que cambiar de proveedor solo implica cambiar `DEEPSEEK_BASE_URL` y `DEEPSEEK_MODEL`. |
| Claude (Anthropic) | Calidad alta, pero otro SDK y un costo mayor. El stack del proyecto fija un único SDK (`openai`). |
| LLM local (Llama/Mistral con Ollama) en la VM | 4 GB de RAM y sin GPU: solo cabrían modelos de 1–3B cuantizados, con latencias de decenas de segundos y una calidad insuficiente para citar con rigor. |
| Fine-tuning (Ruta 1) | Fuera de la modalidad elegida. Además exige un dataset grande, costo de entrenamiento, y cambiar los pesos dificulta trazar por qué el modelo respondió algo. |
| Zero-shot (solo system prompt) | Es la línea base. La evaluación mostró que, con un system prompt estricto, ya cumple el formato (ver §5). Se mantiene como modo `ninguno` para medir. |
| Few-shot estático (los mismos 3 ejemplos siempre) | Un ejemplo de cálculo no ayuda a una pregunta de trade-off. El filtrado por categoría es el núcleo de la Ruta 2. |
| Selección por similitud coseno como modo por defecto | Implementada (`FEWSHOT_MODE=coseno`), pero la especificación exige la coincidencia por categoría como criterio activo. Jaccard es determinista, no requiere otro modelo y se explica en una línea. |

## 4. Consecuencias

**Positivas**
- **Costo y latencia.** Las latencias medidas en caliente van de 2 a 5 s por mensaje completo (mediana de 3,1 s en las 17 trazas de `logs/traces_evidencia.jsonl`). El primer mensaje tarda unos 27 s por el arranque en frío del modelo de embeddings.
- **Proveedor intercambiable** por configuración, sin cambiar código.
- **El modo JSON hace confiable la Etapa 1.** En las trazas no hubo ningún `is_fallback=true` por JSON inválido.
- **Adaptación auditable.** Cada traza registra `fewshot_example_ids`, así que se sabe exactamente qué ejemplos vio el modelo.

**Negativas / riesgos**
- **Dependencia de un proveedor externo**: disponibilidad, cambios de precio y privacidad. Mitigación: timeouts, reintentos del SDK y mensajes de respaldo.
- **Cada token de ejemplo se paga en cada mensaje.** 3 ejemplos de 80–115 palabras añaden cerca de 1 000 tokens de entrada por consulta.
- **Contaminación few-shot.** El contenido del ejemplo puede filtrarse a la respuesta (§5, fallo 1).
- Las credenciales de DeepSeek viven en `.env`, que está fuera de git y fuera de la imagen Docker.

## 5. Hallazgos de la evaluación (v1 frente a v2)

`python -m eval.compare_fewshot` compara 10 preguntas nuevas, **sin fuga respecto al banco**. Se verificó: ningún literal, Jaccard máximo de 0,357 y coseno máximo de 0,804.
- **Control de variables.** Misma clasificación, mismo system prompt, mismos fragmentos RAG o mismo resultado de la herramienta. La única variable es la presencia de los ejemplos.
- **Rúbrica.** Cinco criterios binarios (C1 a C5), derivados de las reglas del generador.

| Corrida | Sin few-shot | Con few-shot | Observación |
|---------|--------------|--------------|-------------|
| v1 | 5,00/5 | **4,60/5** | El few-shot empeoró el resultado. |
| v2 | 5,00/5 | **5,00/5** | Con few-shot: más citas válidas por respuesta (3,1 frente a 2,8) y respuestas más concisas (162 frente a 178 palabras). |

Fallos de v1 y correcciones:
1. **Alucinación de una cita copiada de un ejemplo (CMP-03).** El RAG no recuperó CQRS y el modelo copió la cita de CQRS del ejemplo PAT-014 (3 citas inválidas).
   - Corrección: `FEWSHOT_USER_PREFIX` y el recordatorio en `RAG_USER_TEMPLATE`.
   - Verificación v2: 0 citas inválidas. El detalle está en [`TRAZAS_EVIDENCIA.md`](../TRAZAS_EVIDENCIA.md#3-fallo-1-alucinación-de-una-cita-copiada-de-un-ejemplo-few-shot-cmp-03).
2. **El banco contradecía al system prompt.** Los ejemplos de cálculo tenían 37–63 palabras, frente al mínimo de 80, y el modelo los imitó (C4 falló 2 de 10).
   - Corrección: se completaron los ejemplos.
   - `tests/test_examples_bank.py` exige ahora que los 100 ejemplos cumplan las reglas del generador.
3. **Fuga detectada antes de ejecutar.** CMP-10 (etcd 3-de-5 por mayoría) y CAL-018 (consenso 4-de-7 por mayoría) tenían Jaccard 0,50. Se corrigió el banco, no la prueba.

**Lectura de los resultados (decisión revisada).**
- El few-shot **se mantiene**, porque es la modalidad del proyecto y aporta densidad de citas y concisión.
- Se documenta que, con un system prompt estricto, **no mejora el cumplimiento de formato**, que ya está en el techo.
- Su beneficio depende de la **calidad del banco**: un banco que contradice las reglas o que muestra citas sin advertencia degrada las respuestas.
- Por eso la calidad del banco se trata como código: generado por script y validado por pytest.

**Limitación de la evidencia.** Son 10 preguntas y una rúbrica de formato. No se midió la calidad del contenido, que requeriría un juez humano o un LLM juez sobre `eval/results/compare_fewshot_respuestas.md`.
