# Trazas de evidencia

Este documento reúne **conversaciones reales** del agente, tomadas sin editar de `logs/traces.jsonl`.

- **Origen.** DeepSeek `deepseek-chat` en vivo, el 2026-11-29, a través de `Agent.answer()`: el mismo pipeline que usa el bot de Telegram.
- **Copia versionada.** `logs/traces_evidencia.jsonl` (17 líneas). El `.gitignore` excluye `logs/` excepto este archivo.
- **Formato de cada traza.** Cada línea es una traza con los 10 campos exigidos (`timestamp`, `user_id`, `query`, `category`, `route_taken`, `tool_input_output`, `fewshot_example_ids`, `rag_sources`, `response`, `latency_seconds`), más `classifier` y `error`.
- **Líneas 1–4.** Son la prueba de la Fase 4, antes de existir el banco few-shot, por eso no inyectan ejemplos.
- **Líneas 5–17.** Son la corrida de evidencia de la Fase 6, con el sistema completo.

## 1. Resumen de las conversaciones documentadas

| # | Línea | Categoría | Ruta | Ejemplos few-shot | Latencia (s) | Pregunta |
|---|-------|-----------|------|-------------------|--------------|----------|
| 1 | 5 | `conceptual` | RAG | CON-002, CON-001, CON-003 | 27.064 | ¿Qué es un escenario de atributo de calidad y para qué sirve? |
| 2 | 6 | `conceptual` | RAG | CON-018, CON-010, CON-001 | 3.116 | ¿Qué diferencia hay entre una entidad y un objeto de valor en DDD? |
| 3 | 7 | `patron` | RAG | PAT-003, PAT-004, PAT-001 | 2.723 | ¿Cuándo conviene usar arquitectura hexagonal? |
| 4 | 8 | `patron` | RAG | PAT-014, PAT-001, PAT-006 | 4.445 | Una app de streaming tiene un catálogo con unas 50 lecturas por cada escritura y búsquedas por muchos filtros. ¿Tiene sentido aplicar CQRS solo en ese módulo? |
| 5 | 9 | `calculo` | HERRAMIENTA | CAL-002, CAL-020, CAL-001 | 2.492 | Mi API depende de Redis de 99.9 % y de PostgreSQL de 99.95 %, ¿qué disponibilidad tengo y cuánto downtime al año? |
| 6 | 10 | `calculo` | HERRAMIENTA | CAL-014, CAL-016, CAL-017 | 3.066 | Tengo 5 nodos de 99 % y el sistema necesita al menos 3 activos, ¿qué disponibilidad logro? |
| 7 | 11 | `calculo` | HERRAMIENTA | CAL-015, CAL-017, CAL-001 | 2.545 | ¿Cuál es la disponibilidad de mi sistema en serie? |
| 8 | 12 | `tradeoff` | RAG | TRA-011, TRA-010, TRA-001 | 3.751 | ¿Qué gano y qué pierdo si uso consistencia eventual en el inventario de una tienda online? |
| 9 | 13 | `conceptual` | RAG | CON-003, CON-001, CON-002 | 3.906 | En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso? |
| 10 | 17 | `tradeoff` | RAG | TRA-003, TRA-004, TRA-002 | 24.031 | En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso? |
| 11 | 14 | `directo` | DIRECTO | — | 2.247 | Hola, ¿qué puedes hacer? |
| 12 | 15 | `directo` | DIRECTO | — | 1.959 | ¿Me recomiendas una receta de arepas? |
| 13 | 16 | `conceptual` | RAG | CON-004, CON-015, CON-001 | 2.618 | ¿Qué es la disponibilidad en serie? |

Cobertura por categoría: `calculo` × 3, `conceptual` × 4, `directo` × 2, `patron` × 2, `tradeoff` × 2.

Las latencias van de 2 a 5 s en caliente. El primer mensaje tarda unos 27 s porque carga el modelo de embeddings (arranque en frío).

## 2. Conversaciones

### Conceptual: escenario de atributo de calidad

*Traza real: línea 5 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:02.020+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Qué es un escenario de atributo de calidad y para qué sirve? |
| category | `conceptual` (razón del clasificador: Pide la definición y utilidad de un escenario de atributo de calidad.) |
| route_taken | `RAG` |
| fewshot_example_ids | CON-002, CON-001, CON-003 |
| rag_sources (archivo · sección · score) | atributos_calidad_y_tacticas.md · Sección 1: Qué es un atributo de calidad · 0.6816<br>atributos_calidad_y_tacticas.md · Sección 1: Qué es un atributo de calidad · 0.6503<br>atributos_calidad_y_tacticas.md · Sección 2: Escenarios de atributos de calidad · 0.6359<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.6029 |
| tool_input_output | — |
| latency_seconds | 27.064 |
| error | — |

Respuesta enviada:

```text
Un escenario de atributo de calidad es la forma en que se expresa un atributo de calidad para que sea verificable [Fuente: atributos_calidad_y_tacticas.md, Sección 2: Escenarios de atributos de calidad]. Consta de seis partes:

- Fuente del estímulo: la entidad que lo genera (un usuario, un atacante, un componente interno, un reloj).
- Estímulo: la condición que llega al sistema (una petición, un fallo, un ataque, una solicitud de cambio).
- Artefacto: la parte del sistema afectada (todo el sistema, un proceso, un módulo, la base de datos).
- Entorno: las condiciones en que ocurre (operación normal, sobrecarga, modo degradado, tiempo de desarrollo).
- Respuesta: la actividad que el sistema realiza ante el estímulo.
- Medida de la respuesta: el valor cuantificable que permite verificar si se cumple el requisito (tiempo de recuperación, latencia en el percentil 99, esfuerzo en horas, porcentaje).

Sirve para convertir un atributo de calidad en un requisito comprobable, gracias a esa medida cuantificable [Fuente: atributos_calidad_y_tacticas.md, Sección 2: Escenarios de atributos de calidad]. Además, en ATAM los escenarios concretos se generan y priorizan con los interesados, y se usan para analizar los enfoques arquitectónicos [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM].

Fuentes: atributos_calidad_y_tacticas.md, tradeoffs_y_atam.md
```

**Análisis:** Ruta RAG correcta. Los 3 ejemplos inyectados son conceptuales y el más parecido (CON-002, partes de un escenario) va primero. La latencia de 27 s corresponde al arranque en frío: carga del modelo de embeddings y del índice; las siguientes consultas tardan de 2 a 5 s.

### Conceptual: entidad vs objeto de valor (DDD)

*Traza real: línea 6 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:05.139+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Qué diferencia hay entre una entidad y un objeto de valor en DDD? |
| category | `conceptual` (razón del clasificador: Pide la definición y distinción de conceptos de DDD.) |
| route_taken | `RAG` |
| fewshot_example_ids | CON-018, CON-010, CON-001 |
| rag_sources (archivo · sección · score) | principios_solid_y_ddd.md · Sección 9: DDD táctico: entidades, objetos de valor y agregados · 0.7209<br>principios_solid_y_ddd.md · Sección 9: DDD táctico: entidades, objetos de valor y agregados · 0.6458<br>disponibilidad_y_slas.md · Sección 6: Disponibilidad frente a costo · 0.5378<br>ADR-D01-monolito-modular-vs-microservicios.md · Sección 5: Consecuencias · 0.5342 |
| tool_input_output | — |
| latency_seconds | 3.116 |
| error | — |

Respuesta enviada:

```text
La diferencia está en qué define la identidad del objeto [Fuente: principios_solid_y_ddd.md, Sección 9: DDD táctico: entidades, objetos de valor y agregados]:

- Entidad: objeto definido por su identidad y su continuidad en el tiempo, no por sus atributos. El ejemplo del corpus es un Pedido identificado por su número.
- Objeto de valor (value object): se define solo por sus atributos, es inmutable y se compara por valor. Los ejemplos del corpus son una cantidad de Dinero o una Dirección.

En ambos casos se trata de elementos tácticos de DDD que, junto con los agregados, los eventos de dominio, los repositorios y los servicios de dominio, forman el modelo [Fuente: principios_solid_y_ddd.md, Sección 9: DDD táctico: entidades, objetos de valor y agregados].

Un agregado agrupa entidades y objetos de valor como una unidad de consistencia, con una entidad raíz como único punto de acceso desde fuera [Fuente: principios_solid_y_ddd.md, Sección 9: DDD táctico: entidades, objetos de valor y agregados].

Fuentes: principios_solid_y_ddd.md
```

**Análisis:** Recupera la Sección 9 de `principios_solid_y_ddd.md` y cita solo lo recuperado.

### Patrón: cuándo usar arquitectura hexagonal

*Traza real: línea 7 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:07.863+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Cuándo conviene usar arquitectura hexagonal? |
| category | `patron` (razón del clasificador: Pregunta cuándo usar un estilo/patrón arquitectónico concreto.) |
| route_taken | `RAG` |
| fewshot_example_ids | PAT-003, PAT-004, PAT-001 |
| rag_sources (archivo · sección · score) | estilos_arquitectonicos.md · Sección 2: Arquitectura hexagonal (Puertos y Adaptadores) · 0.5931<br>estilos_arquitectonicos.md · Sección 2: Arquitectura hexagonal (Puertos y Adaptadores) · 0.5557<br>estilos_arquitectonicos.md · Sección 1: Arquitectura en capas (Layered) · 0.4215<br>vistas_4mas1_y_c4.md · Sección 6: Vista de escenarios: el "+1" · 0.4095 |
| tool_input_output | — |
| latency_seconds | 2.723 |
| error | — |

Respuesta enviada:

```text
La arquitectura hexagonal conviene cuando quieres que la lógica de negocio no dependa de frameworks ni de infraestructura, aplicando el principio de inversión de dependencias [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Esto permite probar el núcleo con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

También encaja cuando la aplicación debe poder usarse igual por usuarios, programas, pruebas automatizadas o scripts, y desarrollarse y probarse aislada de sus dispositivos y bases de datos [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

En cambio, no conviene para aplicaciones CRUD simples: el costo es más interfaces e indirección, lo que puede resultar excesivo en esos casos [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Fuentes: estilos_arquitectonicos.md
```

**Análisis:** Ruta RAG con ejemplos de la categoría `patron` (PAT-003/004, puertos y adaptadores).

### Patrón: CQRS en un catálogo de streaming (fallo de recuperación manejado)

*Traza real: línea 8 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:12.311+00:00*

| Campo | Valor |
|-------|-------|
| query | Una app de streaming tiene un catálogo con unas 50 lecturas por cada escritura y búsquedas por muchos filtros. ¿Tiene sentido aplicar CQRS solo en ese módulo? |
| category | `patron` (razón del clasificador: Pregunta por la aplicabilidad de CQRS en un módulo concreto.) |
| route_taken | `RAG` |
| fewshot_example_ids | PAT-014, PAT-001, PAT-006 |
| rag_sources (archivo · sección · score) | ADR-D01-monolito-modular-vs-microservicios.md · Sección 2: Contexto · 0.5307<br>ADR-D01-monolito-modular-vs-microservicios.md · Sección 3: Decisión · 0.5268<br>estilos_arquitectonicos.md · Sección 2: Arquitectura hexagonal (Puertos y Adaptadores) · 0.5127<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5063 |
| tool_input_output | — |
| latency_seconds | 4.445 |
| error | — |

Respuesta enviada:

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan el monolito modular en PedidosUni [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión], la arquitectura hexagonal [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)] y los pasos del ATAM [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM], pero ninguno describe CQRS ni criterios para aplicarlo a un módulo concreto.

Lo que sí aporta el contexto, de forma indirecta:
- La decisión de PedidosUni se justifica por el perfil del equipo, la fase de MVP y el presupuesto limitado, no por la carga [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto].
- Los módulos se alinean con contextos delimitados y exponen interfaces públicas, sin acceso directo a tablas ajenas [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión].
- Toda indirección añadida tiene un costo que puede no compensar en casos simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Para responder a tu pregunta haría falta documentación sobre CQRS y sobre el módulo de catálogo que no está en el corpus.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, estilos_arquitectonicos.md, tradeoffs_y_atam.md
```

**Análisis:** El RAG **no recuperó** la sección de CQRS (ver sección 3). El agente lo dice explícitamente y no inventa citas: es el comportamiento corregido tras la comparación v1.

### Cálculo: serie (Redis + PostgreSQL)

*Traza real: línea 9 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:14.805+00:00*

| Campo | Valor |
|-------|-------|
| query | Mi API depende de Redis de 99.9 % y de PostgreSQL de 99.95 %, ¿qué disponibilidad tengo y cuánto downtime al año? |
| category | `calculo` (razón del clasificador: Disponibilidad compuesta en serie de dos dependencias; el downtime se deriva de la disponibilidad resultante.) |
| route_taken | `HERRAMIENTA` |
| fewshot_example_ids | CAL-002, CAL-020, CAL-001 |
| rag_sources (archivo · sección · score) | — |
| tool_input_output | `serie` entrada `{"availabilities": [0.999, 0.9995]}` → `{"availability": 0.9985005, "availability_percent": 99.85005, "downtime_hours_per_year": 13.1356, "downtime_minutes_per_year": 788.14}` |
| latency_seconds | 2.492 |
| error | — |

Respuesta enviada:

```text
En serie el sistema funciona solo si todos los componentes funcionan, así que se multiplican las disponibilidades: A = 0.999 × 0.9995 = 0.9985005.

- Disponibilidad: 0.9985005 (99.85005 %).
- Downtime anual esperado: 13.1356 horas (788.14 minutos).

La disponibilidad en serie siempre queda por debajo del componente más débil; para mejorarla conviene eliminar dependencias síncronas innecesarias o hacer redundante el componente más débil.

Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten infraestructura (misma zona, red o fuente de energía), la disponibilidad real será menor que la calculada.

Fuentes: herramienta de cálculo src/calculator.py
```

**Análisis:** El clasificador convirtió los porcentajes a fracción y eligió `serie`. La herramienta calcula y el generador reporta los números exactos.

### Cálculo: redundancia 3-de-5

*Traza real: línea 10 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:17.872+00:00*

| Campo | Valor |
|-------|-------|
| query | Tengo 5 nodos de 99 % y el sistema necesita al menos 3 activos, ¿qué disponibilidad logro? |
| category | `calculo` (razón del clasificador: Disponibilidad de un sistema k-de-n con 5 nodos y 3 requeridos.) |
| route_taken | `HERRAMIENTA` |
| fewshot_example_ids | CAL-014, CAL-016, CAL-017 |
| rag_sources (archivo · sección · score) | — |
| tool_input_output | `k_de_n` entrada `{"k": 3, "n": 5, "availability": 0.99}` → `{"availability": 0.9999901494, "availability_percent": 99.99901494, "downtime_hours_per_year": 0.0863, "downtime_minutes_per_year": 5.18}` |
| latency_seconds | 3.066 |
| error | — |

Respuesta enviada:

```text
Con redundancia 3-de-5 y componentes idénticos de 0.99, se usa la binomial: A = Σ de i=3 a 5 de C(5, i) · 0.99^i · (1 − 0.99)^(5 − i) = 0.9999901494.

- Disponibilidad: 0.9999901494 (99.99901494 %).
- Downtime anual esperado: 0.0863 horas (5.18 minutos).

El sistema tolera la caída de hasta 2 componente(s) sin dejar de operar, por eso la redundancia k-de-n es la base de los clústeres con quórum.

Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten infraestructura (misma zona, red o fuente de energía), la disponibilidad real será menor que la calculada.

Fuentes: herramienta de cálculo src/calculator.py
```

**Análisis:** El clasificador extrajo `k=3, n=5, availability=0.99` de una frase en lenguaje natural.

### Cálculo sin datos (validación de la herramienta)

*Traza real: línea 11 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:20.419+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Cuál es la disponibilidad de mi sistema en serie? |
| category | `calculo` (razón del clasificador: Pide disponibilidad en serie pero no proporciona las disponibilidades de los componentes.) |
| route_taken | `HERRAMIENTA` |
| fewshot_example_ids | CAL-015, CAL-017, CAL-001 |
| rag_sources (archivo · sección · score) | — |
| tool_input_output | `serie` entrada `{}` → error: Falta el parámetro obligatorio 'availabilities'. |
| latency_seconds | 2.545 |
| error | — |

Respuesta enviada:

```text
No puedo darte el resultado: la herramienta de cálculo devolvió un error y no hay cifras que reportar.

- Operación solicitada: serie.
- Error: "Falta el parámetro obligatorio 'availabilities'."
- Entradas recibidas: ninguna.
- Salida: vacía.

Para calcular la disponibilidad de un sistema en serie necesito la disponibilidad de cada componente que lo forma, por ejemplo 0.999 y 0.9995. Con esos valores la herramienta multiplica las disponibilidades y devuelve la disponibilidad conjunta y el downtime anual esperado.

Indícame las disponibilidades de cada componente (en porcentaje o en tanto por uno) y repito el cálculo.

Fuentes: herramienta de cálculo src/calculator.py
```

**Análisis:** Faltan las disponibilidades. `execute()` devuelve `ok=false` sin lanzar excepción y el generador pide los datos al usuario en lugar de inventarlos.

### Trade-off: consistencia eventual en el inventario

*Traza real: línea 12 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:24.172+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Qué gano y qué pierdo si uso consistencia eventual en el inventario de una tienda online? |
| category | `tradeoff` (razón del clasificador: Evalúa compromisos entre consistencia y otros atributos de calidad.) |
| route_taken | `RAG` |
| fewshot_example_ids | TRA-011, TRA-010, TRA-001 |
| rag_sources (archivo · sección · score) | tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5534<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5468<br>ADR-D01-monolito-modular-vs-microservicios.md · Sección 5: Consecuencias · 0.5407<br>vistas_4mas1_y_c4.md · Sección 6: Vista de escenarios: el "+1" · 0.5242 |
| tool_input_output | — |
| latency_seconds | 3.751 |
| error | — |

Respuesta enviada:

```text
El corpus disponible no cubre este punto: los fragmentos recuperados no describen los beneficios ni los costos de la consistencia eventual aplicada al inventario de una tienda online.

Lo que sí aparece en el contexto, y puede servir de marco, es el registro de compromisos en una decisión arquitectónica concreta: en el ADR del dominio se documenta que se sacrifica escalabilidad independiente y aislamiento de fallos a cambio de simplicidad operativa, menor costo y mayor velocidad de cambio, coherente con la fase de validación del producto [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 5: Consecuencias]. Ese formato de "qué se gana / qué se pierde" es el que convendría usar para tu caso.

También puede ayudar a evaluar la decisión con escenarios priorizados por importancia para el negocio y dificultad o riesgo de lograrlo, marcando los de calificación (Alta, Alta) como los de mayor atención [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM]. Un escenario de sobreventa de stock sería candidato natural a ese análisis.

Para el fondo de la pregunta (ventajas y desventajas de la consistencia eventual en inventario) necesitaría fragmentos del corpus que no se han recuperado.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, tradeoffs_y_atam.md
```

**Análisis:** Ruta RAG con ejemplos `tradeoff` (TRA-011 contador de "me gusta", TRA-010 latencia entre regiones).

### Trade-off mal clasificado como conceptual (FALLO 2, antes)

*Traza real: línea 13 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:28.080+00:00*

| Campo | Valor |
|-------|-------|
| query | En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso? |
| category | `conceptual` (razón del clasificador: Pregunta sobre el concepto de punto de compromiso (tradeoff point) en ATAM.) |
| route_taken | `RAG` |
| fewshot_example_ids | CON-003, CON-001, CON-002 |
| rag_sources (archivo · sección · score) | ADR-D03-circuit-breaker-pasarela-pagos.md · Sección 2: Contexto · 0.5931<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5831<br>tradeoffs_y_atam.md · Sección 3: Puntos de sensibilidad y puntos de compromiso · 0.569<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5639 |
| tool_input_output | — |
| latency_seconds | 3.906 |
| error | — |

Respuesta enviada:

```text
Un punto de compromiso es una propiedad que afecta a más de un atributo de calidad y es punto de sensibilidad para más de uno, en direcciones opuestas [Fuente: tradeoffs_y_atam.md, Sección 3: Puntos de sensibilidad y puntos de compromiso].

El tamaño del pool de conexiones encaja en esa definición: es una propiedad crítica para la respuesta de un atributo (por ejemplo, el rendimiento o la disponibilidad ante dependencias lentas) y, a la vez, su ajuste mueve otros atributos en sentido contrario. El contexto documenta el caso concreto: durante la prueba de carga, la pasarela de pagos respondió en más de 20 segundos, las peticiones no tenían tiempo límite, los hilos quedaron bloqueados y el pool de conexiones se agotó, propagando la falla a funcionalidades que no dependen de pagos [Fuente: adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md, Sección 2: Contexto].

Así, un pool mayor absorbe más concurrencia pero consume más recursos y puede retrasar la detección de fallos; uno menor protege los recursos pero degrada la capacidad bajo carga. El ATAM analiza estos puntos al examinar los enfoques arquitectónicos y priorizar escenarios por importancia de negocio y dificultad de lograrlos [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM].

Fuentes: tradeoffs_y_atam.md, adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md
```

**Análisis:** El clasificador eligió `conceptual`. La ruta (RAG) era correcta, pero los ejemplos inyectados fueron conceptuales (CON-003/001/002) en lugar de ejemplos de ATAM. Ver sección 4.

### Trade-off corregido (FALLO 2, después)

*Traza real: línea 17 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:29:54.264+00:00*

| Campo | Valor |
|-------|-------|
| query | En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso? |
| category | `tradeoff` (razón del clasificador: Pregunta por un punto de compromiso en ATAM aplicado a una decisión concreta.) |
| route_taken | `RAG` |
| fewshot_example_ids | TRA-003, TRA-004, TRA-002 |
| rag_sources (archivo · sección · score) | ADR-D03-circuit-breaker-pasarela-pagos.md · Sección 2: Contexto · 0.5931<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5831<br>tradeoffs_y_atam.md · Sección 3: Puntos de sensibilidad y puntos de compromiso · 0.569<br>tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · 0.5639 |
| tool_input_output | — |
| latency_seconds | 24.031 |
| error | — |

Respuesta enviada:

```text
Un punto de compromiso es una propiedad que afecta a más de un atributo de calidad y es punto de sensibilidad para más de uno, en direcciones opuestas [Fuente: tradeoffs_y_atam.md, Sección 3: Puntos de sensibilidad y puntos de compromiso].

El tamaño del pool de conexiones encaja en esa definición: en el incidente de la pasarela de pagos, las peticiones sin tiempo límite bloquearon los hilos del servidor y el pool de conexiones se agotó, de modo que dejaron de responder también funcionalidades que no dependen de los pagos, como la consulta del catálogo [Fuente: adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md, Sección 2: Contexto].

Es decir, el dimensionamiento del pool es sensible a la vez a la disponibilidad y al rendimiento: un pool mayor absorbe mejor las esperas de una dependencia lenta, mientras que uno menor o agotado propaga la falla en cascada al resto del sistema [Fuente: adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md, Sección 2: Contexto]. El fragmento no detalla otros atributos afectados ni cifras de compromiso, por lo que el corpus disponible no cubre ese punto.

En ATAM, este tipo de propiedad se identificaría al analizar los enfoques arquitectónicos dentro de los nueve pasos del método [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM].

Fuentes: tradeoffs_y_atam.md, adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md
```

**Análisis:** Misma pregunta después de corregir el prompt del clasificador: ahora es `tradeoff` y se inyectan TRA-003 (punto de sensibilidad), TRA-004 y TRA-002 (ATAM).

### Directo: saludo

*Traza real: línea 14 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:30.329+00:00*

| Campo | Valor |
|-------|-------|
| query | Hola, ¿qué puedes hacer? |
| category | `directo` (razón del clasificador: Pregunta sobre las capacidades del propio bot.) |
| route_taken | `DIRECTO` |
| fewshot_example_ids | — |
| rag_sources (archivo · sección · score) | — |
| tool_input_output | — |
| latency_seconds | 2.247 |
| error | — |

Respuesta enviada:

```text
¡Hola! Soy tu asistente de arquitectura de software. Puedo ayudarte con patrones, atributos de calidad, trade-offs y cálculos de disponibilidad. Por ejemplo: "¿Cuándo usar microservicios vs monolito?" o "¿Cómo calculo la disponibilidad de un sistema?". ¿En qué te ayudo?
```

**Análisis:** Ruta DIRECTO: no se consulta el RAG ni la herramienta y no se inyectan ejemplos.

### Directo: fuera del dominio

*Traza real: línea 15 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:32.290+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Me recomiendas una receta de arepas? |
| category | `directo` (razón del clasificador: Tema fuera de la arquitectura de software.) |
| route_taken | `DIRECTO` |
| fewshot_example_ids | — |
| rag_sources (archivo · sección · score) | — |
| tool_input_output | — |
| latency_seconds | 1.959 |
| error | — |

Respuesta enviada:

```text
¡Hola! Con gusto te ayudo, pero solo respondo sobre arquitectura de software, así que no puedo darte recetas. Sí puedo ayudarte con temas como patrones de diseño, atributos de calidad, trade-offs o cálculo de disponibilidad. ¿Te interesa alguno?
```

**Análisis:** Aclara el alcance y sugiere preguntas válidas.

### Frontera conceptual / cálculo

*Traza real: línea 16 de `logs/traces_evidencia.jsonl` · 2026-11-29T22:28:34.911+00:00*

| Campo | Valor |
|-------|-------|
| query | ¿Qué es la disponibilidad en serie? |
| category | `conceptual` (razón del clasificador: Pide la definición de un concepto de disponibilidad.) |
| route_taken | `RAG` |
| fewshot_example_ids | CON-004, CON-015, CON-001 |
| rag_sources (archivo · sección · score) | ADR-D01-monolito-modular-vs-microservicios.md · Sección 5: Consecuencias · 0.5484<br>disponibilidad_y_slas.md · Sección 3: Disponibilidad compuesta: serie, paralelo y k-de-n · 0.5413<br>ADR-D03-circuit-breaker-pasarela-pagos.md · Sección 2: Contexto · 0.5294<br>ADR-D01-monolito-modular-vs-microservicios.md · Sección 2: Contexto · 0.5289 |
| tool_input_output | — |
| latency_seconds | 2.618 |
| error | — |

Respuesta enviada:

```text
La disponibilidad en serie describe el caso en que un sistema depende de varios componentes y funciona solo si todos ellos funcionan, suponiendo fallos independientes [Fuente: disponibilidad_y_slas.md, Sección 3: Disponibilidad compuesta: serie, paralelo y k-de-n].

- Fórmula: A = A1 × A2 × … × An [Fuente: disponibilidad_y_slas.md, Sección 3: Disponibilidad compuesta: serie, paralelo y k-de-n].
- Propiedad clave: la disponibilidad en serie siempre es menor que la del componente más débil [Fuente: disponibilidad_y_slas.md, Sección 3: Disponibilidad compuesta: serie, paralelo y k-de-n].
- Ejemplo: balanceador (99,99 %), servidor de aplicaciones (99,9 %) y base de datos (99,9 %) en serie dan A ≈ 0,9979, unas 18,4 horas de downtime anual [Fuente: disponibilidad_y_slas.md, Sección 3: Disponibilidad compuesta: serie, paralelo y k-de-n].

Un caso aplicado del corpus: una pasarela en serie con el resto del flujo de pago da una disponibilidad aproximada de 99,34 %, unas 58 horas de inactividad al año [Fuente: adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md, Sección 2: Contexto].

Fuentes: disponibilidad_y_slas.md, adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md
```

**Análisis:** "¿Qué es la disponibilidad en serie?" no trae números: el clasificador la trata como `conceptual` (definición) y no como `calculo`. Es la decisión correcta: la responde el RAG con la fórmula del corpus.

## 3. FALLO 1: alucinación de una cita copiada de un ejemplo few-shot (CMP-03)

**Fuente:** `eval/results/v1_compare_fewshot.json` (antes) y `eval/results/compare_fewshot.json` (después), ambas corridas reales de `python -m eval.compare_fewshot`.

**Pregunta:** Una app de streaming tiene un catálogo con unas 50 lecturas por cada escritura y búsquedas por muchos filtros. ¿Tiene sentido aplicar CQRS solo en ese módulo?

### Qué pasó

1. El clasificador eligió `patron` y se inyectaron los ejemplos PAT-014, PAT-001, PAT-006. **PAT-014** es "¿Qué es CQRS y de qué principio deriva?" y cita `patrones_sistemas_distribuidos.md, Sección 1`.
2. El RAG **no recuperó** la sección de CQRS. Los 4 fragmentos fueron:
   - adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md · Sección 2: Contexto · score 0.5307
   - adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md · Sección 3: Decisión · score 0.5268
   - estilos_arquitectonicos.md · Sección 2: Arquitectura hexagonal (Puertos y Adaptadores) · score 0.5127
   - tradeoffs_y_atam.md · Sección 4: Los pasos del ATAM · score 0.5063
3. **Sin few-shot**, el modelo citó solo lo recuperado y obtuvo 5/5.
4. **Con few-shot**, el modelo copió la cita del ejemplo PAT-014, que no estaba en su contexto: 3 citas inválidas, puntaje 3/5 (fallan C1 anclaje y C2 fidelidad). Las citas inventadas fueron:

   - `[Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas]`

Respuesta v1 con few-shot (fragmento):

```text
Sí, tiene sentido aplicar CQRS solo en el módulo de catálogo, porque CQRS separa el modelo de escritura del de lectura y permite mantener proyecciones optimizadas para las consultas [Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas]. Una proporción de unas 50 lecturas por escritura y búsquedas con muchos filtros es justamente el caso donde el lado de lectura se beneficia de proyecciones adaptadas a esas consultas [Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas].

Aplicarlo solo en ese módulo es coherente con la idea de que CQRS puede adoptarse de forma acotada, al nivel de un modelo o de un almacén de datos concreto, sin imponerlo a todo el sistema [Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas].

Eso sí, el contexto recuperado no detalla los cost […]
```

### Causa raíz

Los ejemplos few-shot entran como turnos previos de la conversación. El modelo vio en el ejemplo una cita de CQRS y, ante una pregunta sobre CQRS sin contexto de CQRS, la reutilizó.

Es el riesgo característico del few-shot: el contenido del ejemplo se filtra a la respuesta. Lo agravó un fallo previo de la recuperación (ver ADR-002).

### Corrección

1. `src/router.py`: cada pregunta de ejemplo lleva `FEWSHOT_USER_PREFIX` = "(Ejemplo resuelto: imita su estructura y estilo; sus citas corresponden a otro contexto y NO deben reutilizarse)".
2. `src/prompts.py`: `RAG_USER_TEMPLATE` termina con "Recuerda: cita únicamente archivos y secciones que aparezcan en el CONTEXTO de arriba."
3. Además, se corrigió el banco: los ejemplos de cálculo tenían de 37 a 63 palabras, por debajo del mínimo de 80. `tests/test_examples_bank.py` impide la regresión.

### Verificación (v2)

Con la misma pregunta y los mismos fragmentos, **con few-shot** se obtuvo 5/5, con 0 citas inválidas y 4 válidas. El modelo reconoce que el corpus no cubre CQRS y cita solo lo recuperado:

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan el contexto y la decisión de PedidosUni sobre monolito modular frente a microservicios [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto], la arquitectura hexagonal [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)] y los pasos del método ATAM [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM]. Ninguno describe CQRS, sus criterios de aplicación ni cómo acotarlo a un módulo concreto de un catálogo de streaming.

Lo que sí aporta el contexto, de forma indirecta, es que el monolito modular de PedidosUni organiza la aplicación en módulos alineados con contextos delimitados, cada uno dueño de su esquema y con interfaz pública [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión]. Ese patrón d […]
```

El mismo comportamiento se repite en producción. Lo muestra la conversación 4 de este documento, línea 8 de la traza, ejecutada después de la corrección.

| Corrida | Puntaje promedio sin few-shot | Puntaje promedio con few-shot | CMP-03 con few-shot |
|---------|-------------------------------|-------------------------------|---------------------|
| v1 | 5,00 | 4,60 | 3/5 (3 citas inválidas) |
| v2 | 5,00 | 5,00 | 5/5 (0 citas inválidas) |

**Pendiente honesto.** La causa de fondo de CMP-03, que el RAG no encuentre CQRS para esa pregunta, sigue abierta. La respuesta ya no inventa nada, pero tampoco responde la pregunta. Las mejoras posibles se discuten en el ADR-002.

## 4. FALLO 2: decisión de clasificación inconsistente con el banco (ATAM)

**Antes (línea 13).** "En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso?" se clasificó como `conceptual`.

**Causa raíz.** El prompt del clasificador listaba "ATAM como método" dentro de `conceptual`, mientras que el banco etiqueta todos los ejemplos de ATAM (TRA-002 a TRA-007) como `tradeoff`. Con dos fuentes de verdad contradictorias, el clasificador siguió al prompt y el selector inyectó ejemplos conceptuales.

**Impacto.** Bajo: la ruta fue la misma (RAG) y la respuesta fue correcta. Pero la Etapa 3 trabajó con la categoría equivocada.

**Corrección** en `src/prompts.py`:
- Se movió todo lo relativo a ATAM (pasos, árbol de utilidad, riesgos, puntos de sensibilidad y de compromiso) a la definición de `tradeoff`.
- Se añadió el ejemplo "¿Qué es un punto de sensibilidad en ATAM?" → `tradeoff`. **No** es la pregunta que falló.

**Verificación.** Clasificación real tras el cambio:

| Pregunta | Antes | Después |
|----------|-------|---------|
| En ATAM, ¿por qué el tamaño del pool de conexiones podría ser un punto de compromiso? | `conceptual` | `tradeoff` |
| ¿Cuáles son los pasos del ATAM? (control) | — | `tradeoff` |
| ¿Qué es la modificabilidad? (control) | — | `conceptual` |
| ¿Qué es la disponibilidad en serie? (control) | `conceptual` | `conceptual` |
| Dos servidores de 99 % en paralelo, ¿qué disponibilidad dan? (control) | — | `calculo` |

La traza corregida, que pasa por el agente completo, es la conversación 10 (línea 17).
