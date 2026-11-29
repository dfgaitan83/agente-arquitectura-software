# Comparación Few-Shot dinámico: con vs. sin ejemplos

- Fecha: 2026-11-29 21:24 UTC · Modelo: deepseek-chat (temperature 0.3)
- Preguntas: 10 nuevas (`eval/eval_compare_dataset.json`), sin fuga respecto a `data/examples.json`
- Control: misma clasificación, mismo system prompt, mismos fragmentos RAG / mismo resultado de herramienta; la única variable es la inyección de 3 ejemplos de la misma categoría.

## Criterio de evaluación (rúbrica, 1 punto por criterio, máximo 5)

| Criterio | Ruta RAG | Ruta HERRAMIENTA |
|----------|----------|------------------|
| C1 anclaje | ≥ 1 cita `[Fuente: archivo, sección]` que coincide con un fragmento recuperado | Incluye la disponibilidad exacta de la herramienta |
| C2 fidelidad | 0 citas a archivos/secciones no recuperados | Incluye el downtime exacto (horas o minutos) |
| C3 fuentes | Termina con línea `Fuentes:` | Ídem |
| C4 extensión | Entre 80 y 250 palabras | Ídem |
| C5 formato | Sin `#`, `**` ni tablas (texto plano para Telegram) | Ídem |

**Puntaje promedio: sin few-shot 5.00/5 · con few-shot 4.60/5**

| ID | Categoría (esperada → obtenida) | Ruta | Ejemplos inyectados | Sin few-shot | Con few-shot | Δ | Fallos sin → con |
|----|-------------------------------|------|---------------------|--------------|--------------|---|------------------|
| CMP-01 | conceptual | RAG | CON-020, CON-021, CON-019 | 5/5 | 5/5 | +0 | — → — |
| CMP-02 | conceptual | RAG | CON-023, CON-020, CON-003 | 5/5 | 5/5 | +0 | — → — |
| CMP-03 | patron | RAG | PAT-014, PAT-001, PAT-006 | 5/5 | 3/5 | -2 | — → C1_anclaje, C2_fidelidad |
| CMP-04 | patron | RAG | PAT-021, PAT-001, PAT-002 | 5/5 | 5/5 | +0 | — → — |
| CMP-05 | patron | RAG | PAT-021, PAT-009, PAT-001 | 5/5 | 5/5 | +0 | — → — |
| CMP-06 | tradeoff | RAG | TRA-010, TRA-011, TRA-015 | 5/5 | 5/5 | +0 | — → — |
| CMP-07 | tradeoff | RAG | TRA-014, TRA-004, TRA-016 | 5/5 | 5/5 | +0 | — → — |
| CMP-08 | tradeoff | RAG | TRA-017, TRA-014, TRA-004 | 5/5 | 5/5 | +0 | — → — |
| CMP-09 | calculo | HERRAMIENTA | CAL-002, CAL-020, CAL-001 | 5/5 | 4/5 | -1 | — → C4_extension |
| CMP-10 | calculo | HERRAMIENTA | CAL-014, CAL-016, CAL-006 | 5/5 | 4/5 | -1 | — → C4_extension |

## Cumplimiento por criterio

| Criterio | Sin few-shot | Con few-shot |
|----------|--------------|--------------|
| C1_anclaje | 10/10 | 9/10 |
| C2_fidelidad | 10/10 | 9/10 |
| C3_fuentes | 10/10 | 10/10 |
| C4_extension | 10/10 | 8/10 |
| C5_formato | 10/10 | 10/10 |
| Palabras promedio | 175 | 136 |
| Citas válidas promedio | 2.9 | 2.5 |

## Chequeo de fuga de datos (antes de ejecutar)

Umbrales: literal = fuga; Jaccard ≥ 0.5; coseno ≥ 0.9.

| ID | Literal | Jaccard máx. (ejemplo) | Coseno máx. (ejemplo) | ¿Fuga? |
|----|---------|------------------------|-----------------------|--------|
| CMP-01 | no | 0.167 (CON-020) | 0.804 (CON-021) | ✅ no |
| CMP-02 | no | 0.111 (TRA-001) | 0.448 (TRA-015) | ✅ no |
| CMP-03 | no | 0.077 (CAL-006) | 0.548 (CAL-006) | ✅ no |
| CMP-04 | no | 0.062 (TRA-005) | 0.501 (TRA-021) | ✅ no |
| CMP-05 | no | 0.062 (PAT-021) | 0.614 (PAT-021) | ✅ no |
| CMP-06 | no | 0.111 (CAL-001) | 0.557 (PAT-009) | ✅ no |
| CMP-07 | no | 0.077 (TRA-014) | 0.540 (CON-011) | ✅ no |
| CMP-08 | no | 0.095 (TRA-017) | 0.570 (PAT-007) | ✅ no |
| CMP-09 | no | 0.263 (CAL-002) | 0.660 (CAL-002) | ✅ no |
| CMP-10 | no | 0.357 (CAL-014) | 0.665 (CAL-014) | ✅ no |

Las respuestas completas están en `compare_fewshot_respuestas.md`.
