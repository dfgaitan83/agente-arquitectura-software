# Respuestas completas: con vs. sin few-shot

## CMP-01 — En la documentación de un sistema de reservas de vuelos, ¿qué vista del modelo 4+1 usarías para mostrar los hilos que procesan los pagos en paralelo y a qué interesados va dirigida?

Categoría: conceptual · Ruta: RAG · Ejemplos: CON-020, CON-021, CON-019

### Sin few-shot — 5/5 (201 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados describen la vista lógica, la de desarrollo, la física y el propósito general de documentar con vistas, pero ninguno define la vista de procesos ni menciona hilos, concurrencia o procesamiento de pagos en paralelo.

Lo que sí puede afirmarse del contexto:

- El principio de Views and Beyond exige que cada vista responda a preguntas concretas de un interesado; un analista de rendimiento necesita la vista de procesos y comunicación [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas].
- La vista lógica describe la funcionalidad y los conceptos del dominio, no la concurrencia [Fuente: vistas_4mas1_y_c4.md, Sección 2: Vista lógica (modelo 4+1)].
- La vista de desarrollo trata la organización estática del software y va dirigida a programadores y gestión del proyecto [Fuente: vistas_4mas1_y_c4.md, Sección 4: Vista de desarrollo (modelo 4+1)].
- La vista física asigna el software al hardware y se dirige a ingenieros de sistemas y operaciones [Fuente: vistas_4mas1_y_c4.md, Sección 5: Vista física (modelo 4+1)].

Para responder con precisión sobre los hilos de pago y sus interesados haría falta un fragmento que describa la vista de procesos del modelo 4+1, que no está en el contexto recuperado.

Fuentes: vistas_4mas1_y_c4.md
```

### Con few-shot — 5/5 (185 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados describen las vistas lógica, de desarrollo y física, pero no incluyen la vista de procesos del modelo 4+1, que es la que trataría la concurrencia y los hilos.

Lo que sí puedes apoyar en el contexto:
- La vista lógica describe la funcionalidad y los conceptos del dominio, con clases o paquetes UML [Fuente: vistas_4mas1_y_c4.md, Sección 2: Vista lógica (modelo 4+1)].
- La vista de desarrollo organiza el software en subsistemas, componentes y capas, dirigida a programadores y gestión del proyecto [Fuente: vistas_4mas1_y_c4.md, Sección 4: Vista de desarrollo (modelo 4+1)].
- La vista física asigna el software al hardware (nodos, contenedores, redes) y atiende disponibilidad, rendimiento y escalabilidad, dirigida a ingenieros de sistemas y operaciones [Fuente: vistas_4mas1_y_c4.md, Sección 5: Vista física (modelo 4+1)].

Para los hilos de pago en paralelo, el interesado típico sería un analista de rendimiento, que según el principio de Views and Beyond necesita la vista de procesos y comunicación [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas], pero el detalle de esa vista no aparece en el contexto.

Fuentes: vistas_4mas1_y_c4.md
```

## CMP-02 — Un equipo quiere que su lógica de facturación no dependa de Django ni de PostgreSQL. ¿Qué dice la regla de dependencia de la Arquitectura Limpia al respecto?

Categoría: conceptual · Ruta: RAG · Ejemplos: CON-023, CON-020, CON-003

### Sin few-shot — 5/5 (201 palabras)

```text
El corpus disponible no cubre la formulación explícita de la "regla de dependencia" de la Arquitectura Limpia como tal. Lo más cercano es el principio de inversión de dependencias (DIP), que es su base.

Según el DIP, los módulos de alto nivel no deben depender de los de bajo nivel; ambos deben depender de abstracciones, y los detalles deben depender de las abstracciones [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

En la práctica, la lógica de negocio define interfaces (por ejemplo, un repositorio de pedidos) y la infraestructura las implementa (por ejemplo, un repositorio PostgreSQL), de modo que la dirección de la dependencia del código fuente se invierte respecto al flujo de control [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

Aplicado a facturación: la lógica definiría una interfaz de persistencia y Django/PostgreSQL serían adaptadores que la implementan. Los adaptadores secundarios o de salida son invocados por la aplicación, como un repositorio de base de datos, y la lógica de negocio no depende de frameworks ni de infraestructura [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. El costo es más interfaces e indirección [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Fuentes: principios_solid_y_ddd.md, estilos_arquitectonicos.md
```

### Con few-shot — 5/5 (190 palabras)

```text
El contexto disponible no menciona explícitamente la "regla de dependencia" de la Arquitectura Limpia, pero sí el principio que la sustenta.

El principio de inversión de dependencias (DIP) establece que los módulos de alto nivel no deben depender de los de bajo nivel; ambos deben depender de abstracciones, y los detalles deben depender de las abstracciones [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)]. En la práctica, la lógica de negocio define interfaces (por ejemplo, un repositorio de pedidos) y la infraestructura las implementa (por ejemplo, un repositorio PostgreSQL), invirtiendo la dirección de la dependencia del código fuente respecto al flujo de control [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)]. El DIP es la base de la Arquitectura Limpia y de la Hexagonal [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

Aplicado a la facturación: la lógica define la interfaz y Django/PostgreSQL quedan como adaptadores de salida que la implementan, de modo que la lógica no depende de frameworks ni infraestructura y se puede cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Fuentes: principios_solid_y_ddd.md, estilos_arquitectonicos.md
```

## CMP-03 — Una app de streaming tiene un catálogo con unas 50 lecturas por cada escritura y búsquedas por muchos filtros. ¿Tiene sentido aplicar CQRS solo en ese módulo?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-014, PAT-001, PAT-006

### Sin few-shot — 5/5 (199 palabras)

```text
El corpus disponible no cubre este punto: no hay fragmentos que traten CQRS, separación de lecturas y escrituras ni el patrón de proyecciones de lectura, así que no puedo confirmar con el contexto si conviene aplicarlo solo al módulo de catálogo.

Lo que sí aporta el contexto, como criterio general de diseño:

- El monolito modular propuesto para PedidosUni organiza la aplicación en módulos alineados con contextos delimitados, cada uno dueño de su esquema y con interfaz pública, sin acceso directo a tablas de otros [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión]. Es decir, el aislamiento por módulo es un patrón admitido en el corpus.
- La arquitectura hexagonal permite sustituir una tecnología cambiando solo su adaptador, a costa de más interfaces e indirección, que puede ser excesiva en aplicaciones CRUD simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].
- El ATAM prioriza escenarios por importancia para el negocio y dificultad o riesgo de lograrlo, atendiendo más a los de calificación (Alta, Alta) [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM].

Para decidir, el corpus solo permite sugerir formular la asimetría lectura/escritura y las búsquedas multicriterio como escenarios de calidad priorizados, no resolver la pregunta.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, estilos_arquitectonicos.md, tradeoffs_y_atam.md
```

### Con few-shot — 3/5 (155 palabras)

```text
Sí, tiene sentido aplicar CQRS solo en el módulo de catálogo, porque CQRS separa el modelo de escritura del de lectura y permite mantener proyecciones optimizadas para las consultas [Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas]. Una proporción de unas 50 lecturas por escritura y búsquedas con muchos filtros es justamente el caso donde el lado de lectura se beneficia de proyecciones adaptadas a esas consultas [Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas].

Aplicarlo solo en ese módulo es coherente con la idea de que CQRS puede adoptarse de forma acotada, al nivel de un modelo o de un almacén de datos concreto, sin imponerlo a todo el sistema [Fuente: patrones_sistemas_distribuidos.md, Sección 1: CQRS: separación de comandos y consultas].

Eso sí, el contexto recuperado no detalla los costos operativos ni la consistencia eventual que introduce CQRS, así que el corpus disponible no cubre ese punto en detalle.

Fuentes: patrones_sistemas_distribuidos.md
```

## CMP-04 — Estoy reemplazando un ERP heredado de 15 años y no puedo apagarlo de golpe. ¿Qué patrón me permite migrar funcionalidad por funcionalidad?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-021, PAT-001, PAT-002

### Sin few-shot — 5/5 (164 palabras)

```text
El corpus disponible no cubre este punto. Los fragmentos recuperados tratan sobre la decisión de monolito modular frente a microservicios en PedidosUni y sobre el patrón saga orquestada para el flujo de pedido, pero ninguno describe patrones de migración incremental desde un sistema heredado (por ejemplo, strangler fig u otros).

Lo único relacionado indirectamente: en PedidosUni se optó por monolito modular sacrificando escalabilidad independiente y aislamiento de fallos a cambio de simplicidad operativa, menor costo y mayor velocidad de cambio, coherente con la fase de validación del producto [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 5: Consecuencias]. Y el contexto indica un equipo de cinco personas sin experiencia operando sistemas distribuidos en producción, con presupuesto de una sola máquina virtual y una base de datos gestionada [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto].

Para el reemplazo gradual de un ERP heredado, el corpus no ofrece un patrón específico. Si quieres, puedo buscar en el corpus términos como "strangler", "migración" o "legacy" para confirmar si existe material al respecto.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md
```

### Con few-shot — 5/5 (89 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan sobre la decisión monolito modular vs microservicios en PedidosUni [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto] y sobre la saga orquestada para confirmar pedidos [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 2: Contexto], pero ninguno describe patrones de migración incremental de un sistema heredado.

Lo más cercano en el contexto es la justificación de simplicidad operativa y velocidad de cambio en una fase de validación [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 5: Consecuencias], pero no responde a tu pregunta sobre migrar funcionalidad por funcionalidad.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md
```

## CMP-05 — En una plataforma de reservas de hotel, el servicio de recomendaciones es lento y está agotando los hilos del servicio de reservas. ¿Qué patrón aísla esos recursos?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-021, PAT-009, PAT-001

### Sin few-shot — 5/5 (171 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan sobre PedidosUni (monolito modular frente a microservicios, saga orquestada del flujo de pedido) y sobre compromisos generales entre atributos de calidad, pero ninguno describe patrones de aislamiento de recursos entre servicios, como bulkhead, circuit breaker o pools de hilos separados, ni menciona un servicio de recomendaciones.

Lo más cercano en el contexto es la discusión de alternativas de despliegue: los microservicios permitirían escalar y desplegar Pedidos y Pagos de forma independiente, pero exigirían orquestación de contenedores, trazas distribuidas y consistencia eventual con sagas [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 4: Alternativas consideradas]. También se señala que los microservicios y el escalado horizontal permiten escalar partes de forma independiente, a cambio de mayor complejidad operativa [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad]. Nada de esto responde qué patrón concreto aísla los recursos de un servicio lento.

Si necesitas una respuesta fundamentada, habría que incorporar al corpus material sobre patrones de resiliencia (por ejemplo, bulkhead o aislamiento de pools).

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, tradeoffs_y_atam.md
```

### Con few-shot — 5/5 (135 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan sobre la decisión monolito modular frente a microservicios en PedidosUni [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 4: Alternativas consideradas], la saga orquestada del flujo de pedido [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 3: Decisión] y compromisos entre atributos de calidad como latencia frente a consistencia [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

Ninguno describe un patrón de aislamiento de recursos entre servicios, como bulkhead o compartimento estanco, ni el uso de pools de hilos separados o timeouts para contener un servicio lento. Tampoco hay información sobre el servicio de recomendaciones ni sobre reservas de hotel.

Si necesitas una respuesta fundamentada, habría que incorporar al corpus material sobre patrones de resiliencia (por ejemplo, bulkhead, circuit breaker o limitación de concurrencia) y volver a consultar.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, tradeoffs_y_atam.md
```

## CMP-06 — Para el saldo de las billeteras de una fintech, ¿debo priorizar disponibilidad o consistencia cuando hay una partición de red entre centros de datos?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-010, TRA-011, TRA-015

### Sin few-shot — 5/5 (180 palabras)

```text
Durante una partición de red, el teorema CAP establece que un sistema de datos distribuido no puede garantizar simultáneamente consistencia, disponibilidad y tolerancia a particiones; como las particiones no se pueden descartar, la decisión práctica es qué sacrificar durante la partición [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].

Las dos opciones son:
- Sistema CP: rechaza o bloquea peticiones para no devolver datos inconsistentes [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].
- Sistema AP: sigue respondiendo aunque algunos nodos devuelvan datos desactualizados, y reconcilia después con consistencia eventual [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].

La elección depende del costo de negocio de devolver un dato incorrecto frente al costo de no responder [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

El corpus no indica explícitamente qué opción conviene para saldos de billeteras de una fintech; ese juicio depende de valorar ambos costos en el caso concreto. Como criterio general, conviene formular el requisito como escenario medible, por ejemplo con tiempos de conmutación y sin pérdida de transacciones confirmadas [Fuente: atributos_calidad_y_tacticas.md, Sección 2: Escenarios de atributos de calidad].

Fuentes: tradeoffs_y_atam.md, atributos_calidad_y_tacticas.md
```

### Con few-shot — 5/5 (156 palabras)

```text
Para el saldo de una billetera, el criterio es el costo de negocio de devolver un dato incorrecto frente al costo de no responder [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad]. En un saldo, devolver un valor desactualizado puede tener consecuencias graves, así que la balanza se inclina hacia la consistencia.

Durante una partición, un sistema CP rechaza o bloquea peticiones para no devolver datos inconsistentes, mientras que un sistema AP sigue respondiendo aunque algunos nodos devuelvan datos desactualizados y reconcilia después con consistencia eventual [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP]. Como las particiones de red no se pueden descartar en un sistema distribuido real, la decisión práctica es qué sacrificar durante la partición [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].

Conviene además definir el requisito como escenario medible, con estímulo, entorno, respuesta y medida cuantificable, en lugar de una afirmación vaga [Fuente: atributos_calidad_y_tacticas.md, Sección 2: Escenarios de atributos de calidad].

Fuentes: tradeoffs_y_atam.md, atributos_calidad_y_tacticas.md
```

## CMP-07 — Si añado una capa de adaptadores e interfaces a un motor de cotizaciones en tiempo real, ¿qué compromiso estoy asumiendo?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-014, TRA-004, TRA-016

### Sin few-shot — 5/5 (178 palabras)

```text
Añadir adaptadores e interfaces en el motor de cotizaciones asume el compromiso clásico entre modificabilidad y rendimiento.

Por el lado de la modificabilidad, ganas: la lógica de negocio no depende de frameworks ni de infraestructura, aplicando el principio de inversión de dependencias; puedes probar con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Además, encapsular detrás de interfaces y usar intermediarios como adaptadores reduce el acoplamiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

El costo: más interfaces e indirección, que puede ser excesivo para aplicaciones simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Y de forma más relevante para un motor en tiempo real, las tácticas de modificabilidad suelen introducir indirección, lo que puede perjudicar el rendimiento: es un compromiso clásico entre modificabilidad y rendimiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

En resumen: ganas capacidad de sustituir tecnologías y probar aisladamente, pero pagas con latencia adicional por la indirección, algo crítico en un sistema de cotizaciones en tiempo real.

Fuentes: estilos_arquitectonicos.md, atributos_calidad_y_tacticas.md
```

### Con few-shot — 5/5 (151 palabras)

```text
Al introducir puertos y adaptadores en el motor de cotizaciones asumes un compromiso entre modificabilidad y rendimiento.

Por el lado de la modificabilidad, ganas: la lógica de negocio no depende de frameworks ni de infraestructura, puedes probar con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Además, encapsular detrás de interfaces reduce el acoplamiento y facilita los cambios [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

El costo es la indirección: más interfaces y capas intermedias, lo que puede perjudicar el rendimiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas] y resultar excesivo para aplicaciones simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. En un motor en tiempo real, donde la latencia importa, ese sobrecosto debe medirse: conviene aplicar la indirección solo donde el cambio es probable y dejar rutas directas en los caminos críticos.

Fuentes: atributos_calidad_y_tacticas.md, estilos_arquitectonicos.md
```

## CMP-08 — Una startup de 3 desarrolladores quiere usar Kubernetes con 12 microservicios desde el primer día. ¿Qué compromiso hay entre escalabilidad y complejidad operativa?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-017, TRA-014, TRA-004

### Sin few-shot — 5/5 (190 palabras)

```text
El corpus disponible no cubre Kubernetes en sí, pero sí el compromiso general entre escalabilidad y complejidad operativa en microservicios.

Ventajas que buscan: despliegue independiente, escalado independiente por servicio, aislamiento de fallos, libertad tecnológica y equipos autónomos [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

El costo es la "prima de microservicios": sistema distribuido con latencia de red y fallos parciales, consistencia eventual, transacciones distribuidas (sagas), observabilidad con trazas distribuidas y logs centralizados, automatización de despliegues y madurez organizacional DevOps [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

Fowler recomienda empezar casi siempre con un monolito ("MonolithFirst"), porque al inicio los límites del dominio no se conocen bien y equivocarse en los límites entre microservicios es muy costoso; los microservicios solo compensan su costo cuando la complejidad del sistema es alta [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Señales a favor del monolito modular: equipo pequeño y dominio aún cambiante [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno]. Y microservicios desde el inicio exigirían orquestación de contenedores, trazas distribuidas, sagas y experiencia DevOps que un equipo así probablemente no tiene [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 4: Alternativas consideradas].

Fuentes: estilos_arquitectonicos.md, adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md
```

### Con few-shot — 5/5 (168 palabras)

```text
El corpus describe ese compromiso directamente. Los microservicios aportan escalado independiente por servicio y aislamiento de fallos, pero traen la "prima de microservicios": sistema distribuido con latencia de red y fallos parciales, consistencia eventual, transacciones distribuidas con sagas, observabilidad (trazas distribuidas, logs centralizados), automatización de despliegues y madurez organizacional DevOps [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

Fowler sostiene que los microservicios solo compensan su costo cuando la complejidad del sistema es alta; para complejidad baja o media, un monolito bien modularizado es más productivo, y recomienda empezar con monolito porque al inicio los límites del dominio no se conocen bien y equivocarse en los límites entre servicios es muy costoso [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Las señales a favor de microservicios incluyen varios equipos que despliegan sin coordinarse y una organización con automatización y operación maduras; las señales a favor del monolito modular incluyen equipo pequeño y dominio aún cambiante [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Fuentes: estilos_arquitectonicos.md
```

## CMP-09 — Un pipeline de CI depende de un repositorio Git de 99,95 %, un runner de 99,8 % y un registro de imágenes de 99,9 % en serie. ¿Cuál es su disponibilidad y su downtime anual?

Categoría: calculo · Ruta: HERRAMIENTA · Ejemplos: CAL-002, CAL-020, CAL-001

### Sin few-shot — 5/5 (115 palabras)

```text
La disponibilidad del pipeline en serie se calcula multiplicando las disponibilidades de sus tres dependencias:

- 0,9995 × 0,998 × 0,999 = 0,996503499

Es decir, una disponibilidad del 99,6503499 %.

El downtime anual asociado a esa disponibilidad es de 30,6293 horas al año, lo que equivale a 1837,76 minutos al año (unos 30,6 horas o aproximadamente 1.837 minutos de indisponibilidad acumulada en un año).

En términos prácticos: aunque cada componente por separado parece muy fiable, al encadenarse en serie las indisponibilidades se acumulan y el conjunto pierde aproximadamente 0,35 puntos porcentuales de disponibilidad respecto al componente más fiable, traduciéndose en algo más de 30 horas anuales de caída del pipeline.

Fuentes: herramienta de cálculo src/calculator.py
```

### Con few-shot — 4/5 (64 palabras)

```text
En serie el pipeline funciona solo si todos los componentes funcionan, así que se multiplican las disponibilidades: A = 0.9995 × 0.998 × 0.999 = 0.996503499.

- Disponibilidad: 0.996503499 (99.6503499 %).
- Downtime anual esperado: 30.6293 horas (1837.76 minutos).

La disponibilidad en serie siempre queda por debajo del componente más débil, que aquí es el runner de 99,8 %.

Fuentes: herramienta de cálculo src/calculator.py
```

## CMP-10 — Un clúster de etcd de 5 nodos necesita mayoría (3 de 5) y cada nodo tiene 98 % de disponibilidad. ¿Qué disponibilidad tiene el clúster?

Categoría: calculo · Ruta: HERRAMIENTA · Ejemplos: CAL-014, CAL-016, CAL-006

### Sin few-shot — 5/5 (154 palabras)

```text
La herramienta calculó la disponibilidad de un sistema k-de-n con k=3, n=5 y disponibilidad por nodo de 0.98.

Fórmula usada: se suman las probabilidades de que al menos 3 de los 5 nodos estén disponibles, es decir, P = Σ desde i=3 hasta 5 de C(5,i) · 0.98^i · 0.02^(5-i). El resultado es la probabilidad de mantener la mayoría requerida.

Resultado exacto de la herramienta:
- Disponibilidad del clúster: 0.9999223808, es decir, 99.99223808 %.
- Downtime equivalente: 0.6799 horas al año, unos 40.8 minutos al año.

Interpretación: aunque cada nodo solo está disponible el 98 % del tiempo, el clúster mantiene la mayoría (3 de 5) el 99.9922 % del tiempo, por lo que solo se queda sin quórum aproximadamente 40.8 minutos al año. Es decir, tolerar la caída de hasta 2 nodos reduce el downtime anual de cada nodo individual (unas 175 horas) a menos de una hora.

Fuentes: herramienta de cálculo src/calculator.py
```

### Con few-shot — 4/5 (65 palabras)

```text
Con redundancia 3-de-5 y componentes idénticos de 0.98, se usa la binomial: A = Σ de i=3 a 5 de C(5, i) · 0.98^i · (1 − 0.98)^(5 − i) = 0.9999223808.

- Disponibilidad: 0.9999223808 (99.99223808 %).
- Downtime anual esperado: 0.6799 horas (40.8 minutos).

El clúster tolera la caída de hasta 2 nodos y sigue teniendo mayoría para operar.

Fuentes: herramienta de cálculo src/calculator.py
```
