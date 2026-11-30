# Respuestas completas: con vs. sin few-shot

## CMP-01 — En la documentación de un sistema de reservas de vuelos, ¿qué vista del modelo 4+1 usarías para mostrar los hilos que procesan los pagos en paralelo y a qué interesados va dirigida?

Categoría: conceptual · Ruta: RAG · Ejemplos: CON-020, CON-021, CON-019

### Sin few-shot — 5/5 (218 palabras)

```text
Vista para concurrencia en el modelo 4+1:

El contexto recuperado no incluye la sección que describe la vista de procesos (la que trata la concurrencia, los hilos y la comunicación entre procesos). Los fragmentos disponibles solo cubren la vista lógica, la de desarrollo y la física, así que no puedo indicarte con rigor qué vista del modelo 4+1 mostraría los hilos que procesan pagos en paralelo ni a qué interesados iría dirigida.

Lo que sí aporta el contexto:
- La vista lógica describe la funcionalidad y los conceptos del dominio (clases, módulos, paquetes) y responde a "¿qué hace el sistema y con qué conceptos?", no al paralelismo de hilos [Fuente: vistas_4mas1_y_c4.md, Sección 2: Vista lógica (modelo 4+1)].
- La vista de desarrollo organiza el software estáticamente (subsistemas, componentes, capas) y está dirigida a programadores y gestión del proyecto [Fuente: vistas_4mas1_y_c4.md, Sección 4: Vista de desarrollo (modelo 4+1)].
- La vista física asigna el software al hardware (nodos, contenedores, redes) y atiende disponibilidad, rendimiento y escalabilidad, dirigida a ingenieros de sistemas y operaciones [Fuente: vistas_4mas1_y_c4.md, Sección 5: Vista física (modelo 4+1)].
- Como principio general, cada vista debe responder a preguntas concretas de un interesado; por ejemplo, un analista de rendimiento necesita la vista de procesos y comunicación [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas].

Fuentes: vistas_4mas1_y_c4.md
```

### Con few-shot — 5/5 (191 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados describen las vistas lógica, de desarrollo y física, pero no incluyen la vista de procesos ni los interesados a los que se dirige, que es la que trataría la concurrencia y los hilos de ejecución [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas].

Como referencia de lo que sí está documentado:
- La vista lógica describe la funcionalidad y las abstracciones del dominio, no la concurrencia [Fuente: vistas_4mas1_y_c4.md, Sección 2: Vista lógica (modelo 4+1)].
- La vista de desarrollo organiza el software estáticamente para los programadores y la gestión del proyecto [Fuente: vistas_4mas1_y_c4.md, Sección 4: Vista de desarrollo (modelo 4+1)].
- La vista física asigna el software al hardware y atiende rendimiento y escalabilidad desde la infraestructura, dirigida a ingenieros de sistemas y operaciones [Fuente: vistas_4mas1_y_c4.md, Sección 5: Vista física (modelo 4+1)].

El principio general es que cada vista debe responder a preguntas concretas de un interesado, y el analista de rendimiento necesita la vista de procesos y comunicación, pero el contexto no detalla su contenido ni sus destinatarios [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas].

Fuentes: vistas_4mas1_y_c4.md
```

## CMP-02 — Un equipo quiere que su lógica de facturación no dependa de Django ni de PostgreSQL. ¿Qué dice la regla de dependencia de la Arquitectura Limpia al respecto?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-001, PAT-002, PAT-003

### Sin few-shot — 5/5 (197 palabras)

```text
Inversión de dependencias en la lógica de facturación:

El principio de inversión de dependencias (DIP) establece que los módulos de alto nivel no deben depender de los de bajo nivel; ambos deben depender de abstracciones, y los detalles deben depender de las abstracciones, no al revés. En la práctica, la lógica de negocio define interfaces (por ejemplo, un repositorio de pedidos) y la infraestructura las implementa (por ejemplo, un repositorio PostgreSQL), invirtiendo la dirección de la dependencia del código fuente respecto al flujo de control. El DIP es la base de la Arquitectura Limpia y de la Arquitectura Hexagonal [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

Aplicado a la facturación, la lógica de negocio no debe depender de frameworks ni de infraestructura; los adaptadores de salida (repositorio de base de datos, cliente de correo, cliente de API externa) son invocados por la aplicación. Así se puede probar con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador, a costa de más interfaces e indirección [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

En resumen: la lógica de facturación define las abstracciones y Django/PostgreSQL quedan como detalles que las implementan.

Fuentes: principios_solid_y_ddd.md, estilos_arquitectonicos.md
```

### Con few-shot — 5/5 (227 palabras)

```text
El corpus disponible no cubre este punto: no hay fragmentos que describan la regla de dependencia de la Arquitectura Limpia (Clean Architecture) ni sus capas.

Lo que sí aporta el contexto es el principio que la sustenta, la inversión de dependencias: los módulos de alto nivel no deben depender de los de bajo nivel, sino que ambos deben depender de abstracciones, y los detalles deben depender de las abstracciones [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

Aplicado a la facturación, la lógica de negocio definiría interfaces (por ejemplo, un repositorio de facturas) y la infraestructura las implementaría (por ejemplo, un repositorio PostgreSQL), invirtiendo la dirección de la dependencia del código fuente respecto al flujo de control [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)]. El DIP es la base de la Arquitectura Limpia y de la Hexagonal [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

En hexagonal, los adaptadores de salida (repositorio de base de datos, cliente de API externa) son invocados por la aplicación, de modo que la lógica no depende de frameworks ni de infraestructura y se puede cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. El costo es más interfaces e indirección, quizá excesivo para CRUD simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Fuentes: principios_solid_y_ddd.md, estilos_arquitectonicos.md
```

## CMP-03 — Una app de streaming tiene un catálogo con unas 50 lecturas por cada escritura y búsquedas por muchos filtros. ¿Tiene sentido aplicar CQRS solo en ese módulo?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-014, PAT-001, PAT-006

### Sin few-shot — 5/5 (192 palabras)

```text
CQRS en el módulo de catálogo:

El contexto disponible no define CQRS ni sus criterios de aplicación, así que no puedo confirmar con el corpus si conviene aplicarlo solo en ese módulo. El corpus disponible no cubre este punto.

Lo que sí aporta el contexto sobre el catálogo y la comunicación:

- En el diseño adoptado, el Catálogo es un contexto delimitado con su propio módulo, interfaz pública y esquema propio, sin acceso directo a tablas de otros módulos [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión].
- La comunicación síncrona (REST, GraphQL, gRPC) acopla temporalmente a los servicios, mientras que la asíncrona desacopla pero introduce consistencia eventual [Fuente: 04_compendio_estandares_diseno_arquitectonico.md, Sección 6: Glosario: comunicación, datos y transacciones].
- GraphQL permite un único endpoint donde el cliente pide exactamente los campos que necesita, útil para búsquedas con muchos filtros [Fuente: 04_compendio_estandares_diseno_arquitectonico.md, Sección 6: Glosario: comunicación, datos y transacciones].
- gRPC ofrece alto rendimiento, contratos .proto y streaming bidireccional, ideal para comunicación interna entre microservicios [Fuente: monolitos_microservicios_ddd.md, Sección 6.3: REST frente a GraphQL frente a gRPC › gRPC].

Para decidir sobre CQRS necesitaría fragmentos que lo describan, y no están en el contexto.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md; 04_compendio_estandares_diseno_arquitectonico.md; monolitos_microservicios_ddd.md
```

### Con few-shot — 5/5 (175 palabras)

```text
CQRS en el módulo de catálogo:

El contexto disponible no contiene la definición de CQRS ni criterios para decidir cuándo aplicarlo, así que el corpus no cubre este punto. No puedo confirmar con las fuentes si conviene aplicarlo solo en ese módulo.

Lo que sí aporta el contexto sobre el catálogo:
- En la decisión adoptada, el catálogo es un contexto delimitado con interfaz pública y esquema propio, y ningún módulo accede directamente a las tablas de otro [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión].
- La comunicación entre módulos se hace por llamadas en proceso a esas interfaces y, para efectos secundarios no críticos, por eventos de dominio internos [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión].

Sobre las búsquedas por muchos filtros, el contexto solo describe GraphQL como lenguaje de consulta con un único endpoint donde el cliente pide exactamente los campos que necesita, y gRPC para comunicación interna de baja latencia [Fuente: 04_compendio_estandares_diseno_arquitectonico.md, Sección 6: Glosario: comunicación, datos y transacciones]. No hay en el contexto datos sobre proporciones lectura/escritura ni sobre proyecciones de lectura.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, 04_compendio_estandares_diseno_arquitectonico.md
```

## CMP-04 — Estoy reemplazando un ERP heredado de 15 años y no puedo apagarlo de golpe. ¿Qué patrón me permite migrar funcionalidad por funcionalidad?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-021, PAT-001, PAT-002

### Sin few-shot — 5/5 (214 palabras)

```text
Patrón recomendado: Strangler Fig

El corpus identifica Strangler Fig como el patrón de migración gradual de un sistema heredado, lo que encaja con tu caso de reemplazo por partes sin apagar el ERP de golpe. Aparece listado junto a otros patrones de sistemas distribuidos (retry con backoff exponencial y jitter, Bulkhead, API Gateway), con detalle ampliado en `patrones_sistemas_distribuidos.md` [Fuente: 04_compendio_estandares_diseno_arquitectonico.md, Sección 4: Glosario: estilos y patrones arquitectónicos].

Puntos a tener en cuenta:
- El fragmento solo describe Strangler Fig como "migración gradual de un sistema heredado"; no detalla el mecanismo de intercepción ni la secuencia de sustitución, así que el corpus disponible no cubre ese nivel de detalle.
- Si la funcionalidad migrada abarca varios servicios, el corpus documenta el patrón Saga para transacciones de negocio distribuidas, con transacciones compensatorias ante fallos, y recomienda la variante por orquestación para sagas no triviales [Fuente: monolitos_microservicios_ddd.md, Sección 8.1: Patrón Saga: orquestación frente a coreografía › Qué resuelve una saga] [Fuente: monolitos_microservicios_ddd.md, Sección 8.3: Patrón Saga: orquestación frente a coreografía › Saga por orquestación].
- Conviene separar qué funciones migras (requerimientos funcionales) de los atributos de calidad que guían la arquitectura; los funcionales por sí solos rara vez determinan la estructura [Fuente: fundamentos_arquitectura_ieee.md, Sección 5.1: Requerimientos funcionales y no funcionales › Requerimientos funcionales].

Fuentes: 04_compendio_estandares_diseno_arquitectonico.md, monolitos_microservicios_ddd.md, fundamentos_arquitectura_ieee.md
```

### Con few-shot — 5/5 (157 palabras)

```text
El patrón que buscas es Strangler Fig: permite la migración gradual de un sistema heredado, sustituyendo funcionalidad por funcionalidad en lugar de reemplazar todo de golpe [Fuente: 04_compendio_estandares_diseno_arquitectonico.md, Sección 4: Glosario: estilos y patrones arquitectónicos].

En el glosario aparece junto a otros patrones de sistemas distribuidos, como Retry con espera exponencial y jitter, Bulkhead para aislar recursos y API Gateway como punto de entrada único [Fuente: 04_compendio_estandares_diseno_arquitectonico.md, Sección 4: Glosario: estilos y patrones arquitectónicos]. El contexto remite al detalle en patrones_sistemas_distribuidos.md, pero ese documento no forma parte de los fragmentos disponibles, así que el corpus entregado no cubre los pasos concretos de implementación del patrón.

Un punto de apoyo útil para tu caso: si la funcionalidad migrada abarca varios servicios, una saga implementa la transacción de negocio como secuencia de transacciones locales con compensaciones ante fallos, evitando el 2PC [Fuente: monolitos_microservicios_ddd.md, Sección 8.1: Patrón Saga: orquestación frente a coreografía › Qué resuelve una saga].

Fuentes: 04_compendio_estandares_diseno_arquitectonico.md, monolitos_microservicios_ddd.md
```

## CMP-05 — En una plataforma de reservas de hotel, el servicio de recomendaciones es lento y está agotando los hilos del servicio de reservas. ¿Qué patrón aísla esos recursos?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-021, PAT-009, PAT-001

### Sin few-shot — 5/5 (202 palabras)

```text
Patrones de aislamiento en llamadas síncronas:

El problema descrito es el acoplamiento temporal típico de la comunicación síncrona: el cliente envía una petición y espera la respuesta, de modo que si el servicio llamado está lento o caído, el que llama también se ve afectado y la disponibilidad compuesta en serie se reduce. Para contenerlo, el corpus indica que se requieren timeouts, reintentos y circuit breakers [Fuente: monolitos_microservicios_ddd.md, Sección 5.1: Comunicación síncrona y asíncrona › Comunicación síncrona].

- Circuit breaker: corta las llamadas hacia el servicio de recomendaciones cuando falla o va lento, evitando que el servicio de reservas siga consumiendo hilos esperando respuestas.
- Timeouts y reintentos: acotan el tiempo de espera de cada petición y controlan las repeticiones.

El corpus no detalla la implementación concreta de estos patrones (por ejemplo, bulkhead o pool de hilos separado) ni configuración específica; ese nivel de detalle no está cubierto.

Como alternativa de diseño, si la recomendación no necesita respuesta inmediata, conviene valorar la comunicación asíncrona mediante eventos, aunque el contexto solo menciona las sagas como mecanismo de transacciones distribuidas, no como sustituto directo de esta llamada [Fuente: monolitos_microservicios_ddd.md, Sección 8.1: Patrón Saga: orquestación frente a coreografía › Qué resuelve una saga].

Fuentes: monolitos_microservicios_ddd.md
```

### Con few-shot — 5/5 (138 palabras)

```text
El patrón que aísla esos recursos es el circuit breaker, que junto con timeouts y reintentos se exige en las llamadas síncronas. En una comunicación síncrona el cliente espera la respuesta para continuar, y si el servicio llamado está lento o caído, el que llama también se ve afectado; en cadenas largas la disponibilidad compuesta en serie se reduce [Fuente: monolitos_microservicios_ddd.md, Sección 5.1: Comunicación síncrona y asíncrona › Comunicación síncrona].

Por eso, cuando el servicio de recomendaciones se degrada, el servicio de reservas debe cortar esas llamadas con timeouts y un circuit breaker en lugar de retener hilos esperando [Fuente: monolitos_microservicios_ddd.md, Sección 5.1: Comunicación síncrona y asíncrona › Comunicación síncrona].

El corpus disponible no cubre otros patrones de aislamiento de recursos (por ejemplo, bulkhead o pool de hilos separado) ni detalles de configuración del circuit breaker.

Fuentes: monolitos_microservicios_ddd.md
```

## CMP-06 — Para el saldo de las billeteras de una fintech, ¿debo priorizar disponibilidad o consistencia cuando hay una partición de red entre centros de datos?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-010, TRA-011, TRA-015

### Sin few-shot — 5/5 (187 palabras)

```text
Disponibilidad frente a consistencia en particiones:

El corpus no ofrece una recomendación específica para saldos de billeteras en una fintech, pero sí el criterio general de decisión: en consistencia frente a disponibilidad durante particiones, la elección depende del costo de negocio de devolver un dato incorrecto frente al costo de no responder [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

- Si el costo de mostrar o aceptar un saldo incorrecto supera el de no responder, el criterio apunta a priorizar consistencia durante la partición.
- Si el costo de dejar de atender operaciones supera el de un dato potencialmente desactualizado, el criterio apunta a priorizar disponibilidad.

Además, conviene tener presente que la disponibilidad tiene un costo: cada nueve adicional requiere más redundancia (zonas o regiones), monitoreo y personal de guardia, y el costo crece de forma aproximadamente exponencial [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad]. Es decir, la decisión no es solo técnica sino de compromiso entre atributos.

El corpus disponible no cubre patrones concretos de diseño para saldos financieros (por ejemplo, compensaciones o reconciliación posterior a la partición).

Fuentes: tradeoffs_y_atam.md
```

### Con few-shot — 5/5 (158 palabras)

```text
En una partición de red, la elección entre consistencia y disponibilidad depende del costo de negocio de devolver un dato incorrecto frente al costo de no responder [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

Para el saldo de una billetera, un dato incorrecto tiene consecuencias directas (saldos erróneos, operaciones indebidas), por lo que el criterio apunta a priorizar la consistencia y aceptar que algunas operaciones no respondan durante la partición. El fragmento no detalla un patrón concreto para billeteras, pero sí establece ese marco de decisión.

Conviene además tener presente el costo de la otra opción: la disponibilidad no es gratuita, ya que cada nueve adicional exige más redundancia entre zonas o regiones, monitoreo y personal de guardia, con un costo que crece de forma aproximadamente exponencial [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

El corpus disponible no cubre patrones específicos de diseño para saldos financieros ni requisitos regulatorios aplicables.

Fuentes: tradeoffs_y_atam.md
```

## CMP-07 — Si añado una capa de adaptadores e interfaces a un motor de cotizaciones en tiempo real, ¿qué compromiso estoy asumiendo?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-014, TRA-004, TRA-016

### Sin few-shot — 5/5 (183 palabras)

```text
Compromiso modificabilidad-rendimiento:

Al añadir adaptadores e interfaces estás aplicando tácticas de modificabilidad: encapsular detrás de interfaces, usar un intermediario como un adaptador y diferir el enlace (defer binding). Esto reduce el acoplamiento y facilita cambiar qué puede cambiar, quién y con qué esfuerzo.

- El costo: "Las tácticas de modificabilidad suelen introducir indirección, lo que puede perjudicar el rendimiento: es un compromiso clásico entre modificabilidad y rendimiento" [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

- En un motor de cotizaciones en tiempo real, esa indirección se paga en la ruta crítica de cada cotización, así que conviene aislarla donde el cambio es probable y no en el camino de menor latencia.

- Los adaptadores pueden ser primarios (controlador REST, CLI, bot de mensajería) o secundarios (repositorio, cliente de API externa, cola de mensajes), lo que te permite sustituir fuentes de precios o canales sin tocar el núcleo [Fuente: estilos_patrones_arquitectonicos.md, Sección 7.2: Arquitectura Hexagonal (Puertos y Adaptadores) › Adaptadores primarios y secundarios].

En resumen: ganas capacidad de evolución y pruebas, y asumes una penalización de rendimiento por la indirección introducida.

Fuentes: atributos_calidad_y_tacticas.md; estilos_patrones_arquitectonicos.md
```

### Con few-shot — 5/5 (168 palabras)

```text
Compromiso modificabilidad-rendimiento:

Al añadir adaptadores e interfaces estás aplicando tácticas de modificabilidad: encapsular detrás de interfaces, usar un intermediario como un adaptador y reducir el acoplamiento entre módulos. Esto facilita y abarata los cambios, porque un cambio en un módulo deja de obligar a cambiar otros [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

El costo es que esas tácticas introducen indirección, y la indirección puede perjudicar el rendimiento: es un compromiso clásico entre modificabilidad y rendimiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas]. En un motor de cotizaciones en tiempo real, esa indirección se paga en la ruta crítica de cada cotización.

Un matiz útil: los adaptadores separan entradas y salidas. Los primarios (controlador REST, CLI, bot) invocan a la aplicación; los secundarios (repositorio, cliente de API externa, cola) son invocados por ella [Fuente: estilos_patrones_arquitectonicos.md, Sección 7.2: Arquitectura Hexagonal (Puertos y Adaptadores) › Adaptadores primarios y secundarios]. Puedes mantener el núcleo de cálculo libre de indirección y dejar los adaptadores en los bordes.

Fuentes: atributos_calidad_y_tacticas.md, estilos_patrones_arquitectonicos.md
```

## CMP-08 — Una startup de 3 desarrolladores quiere usar Kubernetes con 12 microservicios desde el primer día. ¿Qué compromiso hay entre escalabilidad y complejidad operativa?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-017, TRA-014, TRA-004

### Sin few-shot — 5/5 (194 palabras)

```text
Compromiso escalabilidad vs. complejidad operativa:

- Los microservicios permiten escalado independiente por servicio y despliegue independiente, pero traen la "prima de microservicios": latencia de red y fallos parciales, consistencia eventual, transacciones distribuidas (sagas), observabilidad (trazas distribuidas, logs centralizados), automatización de despliegues y madurez organizacional DevOps [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

- Fowler ("Microservice Premium") sostiene que los microservicios solo compensan su costo cuando la complejidad del sistema es alta; para complejidad baja o media, un monolito bien modularizado es más productivo. Además, en "MonolithFirst" recomienda empezar casi siempre con un monolito porque al inicio los límites del dominio no se conocen bien y equivocarse en los límites entre microservicios es muy costoso [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

- Las señales a favor de microservicios incluyen varios equipos que despliegan sin coordinarse y una organización con automatización y operación maduras; las señales a favor del monolito modular incluyen equipo pequeño y dominio aún cambiante [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Con 3 desarrolladores y 12 servicios desde el día uno, se asume toda la prima operativa sin la complejidad que la justifica.

Fuentes: estilos_arquitectonicos.md
```

### Con few-shot — 5/5 (173 palabras)

```text
Compromiso entre escalabilidad y complejidad operativa:

Los microservicios permiten escalado independiente por servicio y aislamiento de fallos, pero traen la "prima de microservicios": latencia de red y fallos parciales, consistencia eventual, transacciones distribuidas mediante sagas, observabilidad con trazas y logs centralizados, automatización de despliegues y madurez DevOps [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

Esa prima solo compensa cuando la complejidad del sistema es alta; para complejidad baja o media, un monolito bien modularizado es más productivo. Fowler recomienda empezar con monolito porque al inicio los límites del dominio no se conocen y equivocarse en los límites entre microservicios es muy costoso [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Señales a favor del monolito modular: equipo pequeño, dominio aún cambiante. Señales a favor de microservicios: varios equipos que despliegan sin coordinarse y una organización con automatización y operación maduras [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Con 3 desarrolladores y 12 servicios desde el día uno, el costo operativo probablemente supera el beneficio de escalabilidad.

Fuentes: estilos_arquitectonicos.md
```

## CMP-09 — Un pipeline de CI depende de un repositorio Git de 99,95 %, un runner de 99,8 % y un registro de imágenes de 99,9 % en serie. ¿Cuál es su disponibilidad y su downtime anual?

Categoría: calculo · Ruta: HERRAMIENTA · Ejemplos: CAL-002, CAL-020, CAL-001

### Sin few-shot — 5/5 (88 palabras)

```text
Disponibilidad del pipeline en serie:

- La herramienta calcula la disponibilidad de una serie multiplicando las disponibilidades de cada componente: 0,9995 × 0,998 × 0,999 = 0,996503499, es decir, 99,6503499 %.
- El downtime anual resultante es de 30,6293 horas al año, equivalente a 1837,76 minutos al año.

Interpretación: al encadenar los tres dependencias en serie, la disponibilidad del pipeline queda por debajo de la de cualquiera de sus componentes individuales, y acumula aproximadamente 30,6 horas de indisponibilidad al año (unos 1838 minutos).

Fuentes: herramienta de cálculo src/calculator.py
```

### Con few-shot — 5/5 (98 palabras)

```text
En serie el pipeline funciona solo si los tres componentes funcionan, así que se multiplican las disponibilidades: A = 0.9995 × 0.998 × 0.999 = 0.996503499.

- Disponibilidad: 0.996503499 (99.6503499 %).
- Downtime anual esperado: 30.6293 horas (1837.76 minutos).

La disponibilidad en serie siempre queda por debajo del componente más débil; para mejorarla conviene eliminar dependencias síncronas innecesarias o hacer redundante el componente más débil.

Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten infraestructura (misma zona, red o fuente de energía), la disponibilidad real será menor que la calculada.

Fuentes: herramienta de cálculo src/calculator.py
```

## CMP-10 — Un clúster de etcd de 5 nodos necesita mayoría (3 de 5) y cada nodo tiene 98 % de disponibilidad. ¿Qué disponibilidad tiene el clúster?

Categoría: calculo · Ruta: HERRAMIENTA · Ejemplos: CAL-014, CAL-016, CAL-006

### Sin few-shot — 5/5 (89 palabras)

```text
Disponibilidad de un clúster etcd 3 de 5:

La fórmula k-de-n calcula la probabilidad de que al menos k=3 de los n=5 nodos estén disponibles, con disponibilidad por nodo del 98 %. El resultado es una disponibilidad del 99,99223808 % (0,9999223808).

En términos de downtime, eso equivale a 0,6799 horas al año, es decir, unos 40,8 minutos al año.

- Nodos: 5, mayoría requerida: 3
- Disponibilidad por nodo: 98 %
- Disponibilidad del clúster: 99,99223808 %
- Downtime anual: 0,6799 h (40,8 min)

Fuentes: herramienta de cálculo src/calculator.py
```

### Con few-shot — 5/5 (106 palabras)

```text
Con redundancia 3-de-5 y componentes idénticos de 0.98, se usa la binomial: A = Σ de i=3 a 5 de C(5, i) · 0.98^i · (1 − 0.98)^(5 − i) = 0.9999223808.

- Disponibilidad: 0.9999223808 (99.99223808 %).
- Downtime anual esperado: 0.6799 horas (40.8 minutos).

El sistema tolera la caída de hasta 2 componente(s) sin perder el quórum, por eso la redundancia k-de-n es la base de los clústeres con mayoría como etcd.

Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten infraestructura (misma zona, red o fuente de energía), la disponibilidad real será menor que la calculada.

Fuentes: herramienta de cálculo src/calculator.py
```
