# Evaluación del RAG — Hit Rate @ k=4

- Fecha: 2026-11-30 02:17 UTC
- Recuperador: ChromaDB (coseno) + all-MiniLM-L6-v2, chunks de 800/150 por sección
- Preguntas: 18 (`eval/eval_rag_dataset.json`)
- Criterio de acierto: el documento **y** la sección esperados aparecen en el top-k

**Hit Rate @ 4: 13/18 = 72.2%** · **MRR @ 4: 0.597**

| ID | Pregunta | Sección esperada | Top-1 recuperado (score) | Posición | Hit |
|----|----------|------------------|--------------------------|----------|-----|
| RAG-01 | ¿Cuáles son las seis partes de un escenario de atributo de calidad? | atributos_calidad_y_tacticas — Sección 2: Escenarios de atributos de calidad | calidad_iso25010_utility_tree — Sección 3.1: Escenarios de calidad › Las seis partes de un escenario (0.73) | 4 | ✅ |
| RAG-02 | ¿Qué diferencia hay entre redundancia activa y redundancia pasiva? | atributos_calidad_y_tacticas — Sección 4: Tácticas de disponibilidad | disponibilidad_y_slas — Sección 6: Disponibilidad frente a costo (0.61) | — | ❌ |
| RAG-03 | ¿Qué tácticas sirven para gestionar recursos y mejorar el rendimiento? | atributos_calidad_y_tacticas — Sección 5: Rendimiento y sus tácticas | atributos_calidad_y_tacticas — Sección 5: Rendimiento y sus tácticas (0.78) | 1 | ✅ |
| RAG-04 | ¿Qué significa diferir el enlace como táctica de modificabilidad? | atributos_calidad_y_tacticas — Sección 6: Modificabilidad y sus tácticas | atributos_calidad_y_tacticas — Sección 6: Modificabilidad y sus tácticas (0.73) | 1 | ✅ |
| RAG-05 | ¿Cómo se calcula la disponibilidad a partir del MTBF y el MTTR? | disponibilidad_y_slas — Sección 2: MTBF, MTTR y disponibilidad en estado estacionario o atributos_calidad_y_tacticas — Sección 3: Disponibilidad | atributos_calidad_y_tacticas — Sección 3: Disponibilidad (0.78) | 1 | ✅ |
| RAG-06 | ¿Qué pasa cuando un equipo agota su presupuesto de errores? | disponibilidad_y_slas — Sección 5: Presupuesto de errores (error budget) | disponibilidad_y_slas — Sección 5: Presupuesto de errores (error budget) (0.64) | 1 | ✅ |
| RAG-07 | ¿Por qué el SLA suele ser menos estricto que el SLO? | disponibilidad_y_slas — Sección 4: SLI, SLO y SLA | 04_compendio_estandares_diseno_arquitectonico — Sección 7: Glosario: disponibilidad y operación (0.54) | — | ❌ |
| RAG-08 | ¿Qué describe la vista física del modelo 4+1 y a quién va dirigida? | vistas_4mas1_y_c4 — Sección 5: Vista física (modelo 4+1) | vistas_4mas1_y_c4 — Sección 2: Vista lógica (modelo 4+1) (0.63) | 2 | ✅ |
| RAG-09 | En el modelo C4, ¿qué es un contenedor? | vistas_4mas1_y_c4 — Sección 7: Modelo C4: cuatro niveles de abstracción | vistas_4mas1_y_c4 — Sección 7: Modelo C4: cuatro niveles de abstracción (0.69) | 1 | ✅ |
| RAG-10 | ¿Qué establece el principio de inversión de dependencias? | principios_solid_y_ddd — Sección 5: Principio de inversión de dependencias (DIP) | principios_solid_y_ddd — Sección 5: Principio de inversión de dependencias (DIP) (0.72) | 1 | ✅ |
| RAG-11 | ¿Para qué sirve una capa anticorrupción en DDD? | principios_solid_y_ddd — Sección 8: Mapa de contextos | principios_solid_y_ddd — Sección 9: DDD táctico: entidades, objetos de valor y agregados (0.53) | — | ❌ |
| RAG-12 | ¿Qué reglas recomienda Vernon para diseñar agregados? | principios_solid_y_ddd — Sección 9: DDD táctico: entidades, objetos de valor y agregados | ADR-D03-circuit-breaker-pasarela-pagos — Sección 4: Alternativas consideradas (0.60) | — | ❌ |
| RAG-13 | ¿Qué son los adaptadores primarios y secundarios en la arquitectura hexagonal? | estilos_arquitectonicos — Sección 2: Arquitectura hexagonal (Puertos y Adaptadores) | estilos_patrones_arquitectonicos — Sección 7.1: Arquitectura Hexagonal (Puertos y Adaptadores) › Estructura (0.79) | 2 | ✅ |
| RAG-14 | ¿En qué se diferencia la topología broker de la topología mediator en event-driven? | estilos_arquitectonicos — Sección 6: Arquitectura orientada a eventos (Event-Driven) | estilos_patrones_arquitectonicos — Sección 5.2: Arquitectura orientada a eventos (EDA) › Topologías broker y mediator (0.83) | 2 | ✅ |
| RAG-15 | ¿Por qué una saga no tiene aislamiento y cómo se mitiga? | patrones_sistemas_distribuidos — Sección 2: Saga: transacciones distribuidas con compensaciones | monolitos_microservicios_ddd — Sección 8.3: Patrón Saga: orquestación frente a coreografía › Saga por orquestación (0.48) | — | ❌ |
| RAG-16 | ¿Qué ocurre en el estado semiabierto de un circuit breaker? | patrones_sistemas_distribuidos — Sección 4: Circuit Breaker (cortocircuito) o ADR-D03-circuit-breaker-pasarela-pagos — Sección 3: Decisión | patrones_sistemas_distribuidos — Sección 4: Circuit Breaker (cortocircuito) (0.77) | 1 | ✅ |
| RAG-17 | ¿Qué es un punto de compromiso (tradeoff point) en el ATAM? | tradeoffs_y_atam — Sección 3: Puntos de sensibilidad y puntos de compromiso | tradeoffs_y_atam — Sección 3: Puntos de sensibilidad y puntos de compromiso (0.63) | 1 | ✅ |
| RAG-18 | ¿Por qué PedidosUni descartó el commit en dos fases para el flujo de pedidos? | ADR-D02-saga-orquestada-flujo-pedido — Sección 4: Alternativas consideradas o ADR-D02-saga-orquestada-flujo-pedido — Sección 2: Contexto | ADR-D02-saga-orquestada-flujo-pedido — Sección 2: Contexto (0.58) | 1 | ✅ |

## Fallos

- **RAG-02** recuperó: disponibilidad_y_slas — Sección 6: Disponibilidad frente a costo (0.61), ADR-D03-circuit-breaker-pasarela-pagos — Sección 2: Contexto (0.58), ADR-D03-circuit-breaker-pasarela-pagos — Sección 4: Alternativas consideradas (0.56), tradeoffs_y_atam — Sección 7: Compromisos frecuentes entre atributos de calidad (0.56)
- **RAG-07** recuperó: 04_compendio_estandares_diseno_arquitectonico — Sección 7: Glosario: disponibilidad y operación (0.54), monolitos_microservicios_ddd — Sección 3.3: Microservicios › Comparación de los tres enfoques (0.53), tradeoffs_y_atam — Sección 3: Puntos de sensibilidad y puntos de compromiso (0.51), calidad_iso25010_utility_tree — Sección 6.2: Estructura estándar de un ADR › Secciones del ADR (0.50)
- **RAG-11** recuperó: principios_solid_y_ddd — Sección 9: DDD táctico: entidades, objetos de valor y agregados (0.53), tradeoffs_y_atam — Sección 5: Teorema CAP (0.49), principios_solid_y_ddd — Sección 9: DDD táctico: entidades, objetos de valor y agregados (0.49), calidad_iso25010_utility_tree — Sección 6.2: Estructura estándar de un ADR › Secciones del ADR (0.47)
- **RAG-12** recuperó: ADR-D03-circuit-breaker-pasarela-pagos — Sección 4: Alternativas consideradas (0.60), ADR-D01-monolito-modular-vs-microservicios — Sección 5: Consecuencias (0.55), fundamentos_arquitectura_ieee — Sección 6.3: Requerimientos Arquitectónicamente Significativos (ASR) › Matriz ASR (0.54), ADR-D01-monolito-modular-vs-microservicios — Sección 5: Consecuencias (0.53)
- **RAG-15** recuperó: monolitos_microservicios_ddd — Sección 8.3: Patrón Saga: orquestación frente a coreografía › Saga por orquestación (0.48), monolitos_microservicios_ddd — Sección 8.1: Patrón Saga: orquestación frente a coreografía › Qué resuelve una saga (0.46), patrones_sistemas_distribuidos — Sección 3: Saga: coreografía frente a orquestación (0.46), tradeoffs_y_atam — Sección 4: Los pasos del ATAM (0.46)
