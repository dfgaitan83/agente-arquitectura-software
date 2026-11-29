# Respuestas completas: con vs. sin few-shot

## CMP-01 — En la documentación de un sistema de reservas de vuelos, ¿qué vista del modelo 4+1 usarías para mostrar los hilos que procesan los pagos en paralelo y a qué interesados va dirigida?

Categoría: conceptual · Ruta: RAG · Ejemplos: CON-020, CON-021, CON-019

### Sin few-shot — 5/5 (174 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados describen la vista lógica, la de desarrollo, la física y el principio general de documentar con vistas, pero ninguno detalla la vista de procesos ni los interesados a los que se dirige.

Lo que sí puede afirmarse del contexto:

- El modelo 4+1 de Kruchten organiza la descripción en cuatro vistas más una de escenarios que las integra [Fuente: vistas_4mas1_y_c4.md, Sección 2: Vista lógica (modelo 4+1)].
- Cada vista se elige para atender las preocupaciones de un grupo particular de interesados [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas].
- Un analista de rendimiento necesita la vista de procesos y comunicación [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas].

Este último fragmento sugiere que el procesamiento en paralelo de pagos encajaría en la vista de procesos y que uno de sus interesados es el analista de rendimiento, pero el contexto no desarrolla esa vista ni enumera el resto de sus destinatarios, así que no puedo confirmarlo con la documentación disponible.

Fuentes: vistas_4mas1_y_c4.md
```

### Con few-shot — 5/5 (204 palabras)

```text
El contexto disponible no cubre la vista de procesos del modelo 4+1 ni los interesados a los que va dirigida, así que no puedo responder a esa parte de la pregunta.

Lo que sí puedo aportar del contexto:

- La vista lógica describe la funcionalidad que el sistema ofrece a los usuarios finales, con abstracciones del dominio (clases, objetos, módulos o paquetes) y responde a "¿qué hace el sistema y con qué conceptos?" [Fuente: vistas_4mas1_y_c4.md, Sección 2: Vista lógica (modelo 4+1)]. No obstante, se representa con diagramas de clases o de paquetes UML, no con hilos de ejecución.
- La vista de desarrollo describe la organización estática del software en el entorno de desarrollo y está dirigida a los programadores y a la gestión del proyecto [Fuente: vistas_4mas1_y_c4.md, Sección 4: Vista de desarrollo (modelo 4+1)].
- La vista física describe la asignación del software al hardware (nodos, servidores, contenedores, redes) y está dirigida a los ingenieros de sistemas y operaciones [Fuente: vistas_4mas1_y_c4.md, Sección 5: Vista física (modelo 4+1)].

El contexto solo menciona de pasada que "un analista de rendimiento necesita la vista de procesos y comunicación" [Fuente: vistas_4mas1_y_c4.md, Sección 1: Por qué documentar con vistas], sin detallar su contenido ni sus interesados.

Fuentes: vistas_4mas1_y_c4.md
```

## CMP-02 — Un equipo quiere que su lógica de facturación no dependa de Django ni de PostgreSQL. ¿Qué dice la regla de dependencia de la Arquitectura Limpia al respecto?

Categoría: conceptual · Ruta: RAG · Ejemplos: CON-023, CON-020, CON-003

### Sin few-shot — 5/5 (214 palabras)

```text
La regla que buscas se apoya en el principio de inversión de dependencias (DIP): los módulos de alto nivel no deben depender de los de bajo nivel, sino que ambos deben depender de abstracciones, y los detalles deben depender de las abstracciones [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

En la práctica, la lógica de negocio define interfaces (por ejemplo, un repositorio de pedidos) y la infraestructura las implementa (por ejemplo, un repositorio PostgreSQL), de modo que la dirección de la dependencia del código fuente se invierte respecto al flujo de control [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)]. El DIP es la base de la Arquitectura Limpia y de la Arquitectura Hexagonal [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

Aplicado a tu caso: la lógica de facturación definiría las interfaces y los adaptadores de salida (repositorio de base de datos, cliente de API) serían invocados por la aplicación, de forma que la lógica de negocio no dependa de frameworks ni de infraestructura [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Así podrías probar con adaptadores falsos y cambiar de tecnología sustituyendo solo su adaptador, a costa de más interfaces e indirección [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Fuentes: principios_solid_y_ddd.md, estilos_arquitectonicos.md
```

### Con few-shot — 5/5 (201 palabras)

```text
El contexto disponible no menciona explícitamente la "regla de dependencia" de la Arquitectura Limpia ni sus capas. Lo más cercano es el principio de inversión de dependencias (DIP), que sí aparece y es la base conceptual de esa arquitectura.

Según el DIP, los módulos de alto nivel no deben depender de los de bajo nivel; ambos deben depender de abstracciones, y los detalles deben depender de las abstracciones [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

Aplicado a la facturación: la lógica de negocio define interfaces (por ejemplo, un repositorio de pedidos) y la infraestructura las implementa (por ejemplo, un repositorio PostgreSQL), de modo que la dirección de la dependencia del código fuente se invierte respecto al flujo de control [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)]. El DIP es la base de la Arquitectura Limpia y de la Arquitectura Hexagonal [Fuente: principios_solid_y_ddd.md, Sección 5: Principio de inversión de dependencias (DIP)].

En la práctica, la lógica no dependería de frameworks ni de infraestructura, se podría probar con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador, a costa de más interfaces e indirección [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

Fuentes: principios_solid_y_ddd.md, estilos_arquitectonicos.md
```

## CMP-03 — Una app de streaming tiene un catálogo con unas 50 lecturas por cada escritura y búsquedas por muchos filtros. ¿Tiene sentido aplicar CQRS solo en ese módulo?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-014, PAT-001, PAT-006

### Sin few-shot — 5/5 (169 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan del monolito modular de PedidosUni, la arquitectura hexagonal y los pasos del ATAM, pero ninguno aborda CQRS ni la separación de modelos de lectura y escritura.

Lo único que puedo aportar del contexto, y solo como referencia metodológica, es que el ATAM prioriza escenarios con dos calificaciones (importancia para el negocio y dificultad o riesgo de lograrlo), y que los escenarios (A, A) reciben mayor atención [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM]. Ese criterio podría servirte para valorar si la asimetría lectura/escritura y las búsquedas con muchos filtros justifican una decisión arquitectónica acotada a un módulo, pero el corpus no contiene la definición de CQRS ni criterios para aplicarlo selectivamente.

Tampoco hay en el contexto información sobre streaming, catálogos o patrones de lectura/escritura que permita responder a la pregunta con base documental.

Si quieres, reformula la consulta hacia los temas sí cubiertos (monolito modular, límites entre módulos, puertos y adaptadores) y responderé con citas.

Fuentes: tradeoffs_y_atam.md
```

### Con few-shot — 5/5 (164 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan el contexto y la decisión de PedidosUni sobre monolito modular frente a microservicios [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto], la arquitectura hexagonal [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)] y los pasos del método ATAM [Fuente: tradeoffs_y_atam.md, Sección 4: Los pasos del ATAM]. Ninguno describe CQRS, sus criterios de aplicación ni cómo acotarlo a un módulo concreto de un catálogo de streaming.

Lo que sí aporta el contexto, de forma indirecta, es que el monolito modular de PedidosUni organiza la aplicación en módulos alineados con contextos delimitados, cada uno dueño de su esquema y con interfaz pública [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 3: Decisión]. Ese patrón de módulos con límites claros sería el mecanismo para acotar un patrón a una sola parte del sistema, pero el contexto no lo menciona en relación con CQRS.

Para responder con fundamento haría falta un fragmento que describa CQRS y sus criterios de aplicación.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, estilos_arquitectonicos.md, tradeoffs_y_atam.md
```

## CMP-04 — Estoy reemplazando un ERP heredado de 15 años y no puedo apagarlo de golpe. ¿Qué patrón me permite migrar funcionalidad por funcionalidad?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-021, PAT-001, PAT-002

### Sin few-shot — 5/5 (167 palabras)

```text
El corpus disponible no cubre este punto. Los fragmentos recuperados tratan sobre la decisión de monolito modular frente a microservicios en PedidosUni [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto] y sobre el patrón saga orquestada para confirmar pedidos entre sistemas sin base de datos compartida [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 2: Contexto], pero ninguno describe patrones de migración incremental desde un ERP heredado.

Lo más cercano en el contexto es la idea de que el monolito modular sacrifica escalabilidad independiente y aislamiento de fallos a cambio de simplicidad operativa y velocidad de cambio, coherente con una fase de validación del producto [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 5: Consecuencias], y la mención de que la saga orquestada se eligió frente a coreografía y 2PC porque los sistemas externos no publican eventos ni soportan commit en dos fases [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 4: Alternativas consideradas]. Nada de esto responde a tu pregunta sobre migración funcionalidad por funcionalidad.

Si me indicas el patrón concreto que quieres evaluar, puedo comprobar si el corpus lo menciona.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md
```

### Con few-shot — 5/5 (163 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan sobre la decisión monolito modular vs microservicios en PedidosUni [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 2: Contexto] y sobre la saga orquestada para confirmar pedidos [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 2: Contexto], pero ninguno describe un patrón de migración incremental desde un sistema heredado.

Lo más cercano en el contexto es la lógica de la decisión de PedidosUni: se prioriza la simplicidad operativa y la velocidad de cambio sobre la escalabilidad independiente y el aislamiento de fallos, dado que el equipo es pequeño y el producto está en validación [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 5: Consecuencias]. También se documenta que las alternativas de coordinación distribuidas se descartaron por falta de soporte en los sistemas externos [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 4: Alternativas consideradas], lo que ilustra el tipo de restricciones que conviene evaluar al integrar sistemas existentes.

Para responder a tu caso concreto necesitaría fragmentos del corpus sobre patrones de migración (por ejemplo, estrangulamiento progresivo del sistema legado).

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md
```

## CMP-05 — En una plataforma de reservas de hotel, el servicio de recomendaciones es lento y está agotando los hilos del servicio de reservas. ¿Qué patrón aísla esos recursos?

Categoría: patron · Ruta: RAG · Ejemplos: PAT-021, PAT-009, PAT-001

### Sin few-shot — 5/5 (201 palabras)

```text
El corpus disponible no cubre este punto: los fragmentos recuperados tratan de decisiones de PedidosUni (monolito modular frente a microservicios, saga orquestada del flujo de pedido) y de compromisos generales entre atributos de calidad, pero ninguno describe patrones de aislamiento de recursos entre servicios, como bulkhead, circuit breaker o pool de hilos separado, ni menciona un servicio de recomendaciones.

Lo más cercano en el contexto es la mención de que los microservicios y el escalado horizontal permiten escalar partes de forma independiente, pero exigen orquestación de contenedores, trazas distribuidas, gestión de fallos parciales y equipos con experiencia DevOps [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad]. También se señala que la replicación síncrona y los quórums garantizan lecturas del último valor a costa de esperar confirmaciones remotas, con la consistencia eventual como alternativa [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad]. Nada de esto responde qué patrón aísla los hilos del servicio de reservas frente a un recomendador lento.

Para responder con rigor necesitaría fragmentos del corpus que describan patrones de resiliencia y aislamiento (por ejemplo, bulkhead o separación de pools de conexiones e hilos). Si me indicas el documento donde se tratan, puedo citarlo.

Fuentes: tradeoffs_y_atam.md
```

### Con few-shot — 5/5 (131 palabras)

```text
El contexto disponible no cubre este punto: los fragmentos recuperados tratan sobre la decisión monolito modular frente a microservicios en PedidosUni [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 4: Alternativas consideradas], la saga orquestada del flujo de pedido [Fuente: adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, Sección 3: Decisión] y compromisos entre atributos de calidad como latencia frente a consistencia o escalabilidad frente a complejidad operativa [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

Ninguno de ellos describe un patrón de aislamiento de recursos (por ejemplo, bulkhead o compartimentos separados) para evitar que un servicio lento consuma los hilos de otro. Tampoco aparece el caso de un servicio de recomendaciones ni de reservas de hotel.

Para responder con citas verificables necesitaría fragmentos del corpus que describan ese patrón de aislamiento y su aplicación entre servicios.

Fuentes: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md, tradeoffs_y_atam.md
```

## CMP-06 — Para el saldo de las billeteras de una fintech, ¿debo priorizar disponibilidad o consistencia cuando hay una partición de red entre centros de datos?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-010, TRA-011, TRA-015

### Sin few-shot — 5/5 (182 palabras)

```text
Para el saldo de billeteras, el contexto plantea la decisión como un compromiso explícito entre consistencia y disponibilidad durante particiones.

- El teorema CAP establece que un sistema distribuido no puede garantizar a la vez consistencia, disponibilidad y tolerancia a particiones; como las particiones no se pueden descartar, la decisión práctica es qué sacrificar durante una partición [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].
- Un sistema CP rechaza o bloquea peticiones para no devolver datos inconsistentes; un sistema AP sigue respondiendo aunque algunos nodos devuelvan datos desactualizados, y reconcilia después con consistencia eventual [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].
- La elección depende del costo de negocio de devolver un dato incorrecto frente al costo de no responder [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

En el caso de saldos de billeteras, devolver un saldo incorrecto tiene un costo de negocio alto, por lo que el criterio anterior apunta a priorizar consistencia (CP) durante la partición. El contexto no fija una respuesta única ni menciona requisitos regulatorios específicos de fintech: el corpus disponible no cubre ese punto.

Fuentes: tradeoffs_y_atam.md
```

### Con few-shot — 5/5 (175 palabras)

```text
En una partición de red, el teorema CAP obliga a elegir qué sacrificar: un sistema CP rechaza o bloquea peticiones para no devolver datos inconsistentes, mientras que un sistema AP sigue respondiendo aunque algunos nodos devuelvan datos desactualizados y reconcilia después con consistencia eventual [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP]. Como las particiones no se pueden descartar en un sistema distribuido real, la decisión práctica es justamente esa: qué sacrificar durante la partición [Fuente: tradeoffs_y_atam.md, Sección 5: Teorema CAP].

Para un saldo de billetera, el criterio es el costo de negocio de devolver un dato incorrecto frente al costo de no responder [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad]. Un saldo desactualizado puede llevar a decisiones de negocio erróneas, así que ese costo pesa; a la vez, priorizar consistencia implica más latencia y rechazos durante la partición [Fuente: tradeoffs_y_atam.md, Sección 7: Compromisos frecuentes entre atributos de calidad].

El corpus no fija una respuesta única para fintech: la elección depende de ese balance de costos, que debe evaluarse con los interesados.

Fuentes: tradeoffs_y_atam.md
```

## CMP-07 — Si añado una capa de adaptadores e interfaces a un motor de cotizaciones en tiempo real, ¿qué compromiso estoy asumiendo?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-014, TRA-004, TRA-016

### Sin few-shot — 5/5 (201 palabras)

```text
Añadir adaptadores e interfaces en el motor de cotizaciones asume el compromiso clásico entre modificabilidad y rendimiento.

Por el lado positivo, ganas modificabilidad: encapsular detrás de interfaces y usar un intermediario como un adaptador reduce el acoplamiento, y con defer binding puedes decidir en tiempo de configuración o ejecución en vez de compilación, por ejemplo con archivos de configuración, plugins o inyección de dependencias [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

En una arquitectura hexagonal, el núcleo de negocio se comunica con el exterior solo a través de puertos (interfaces definidas por la aplicación) que los adaptadores implementan para una tecnología concreta [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Esto permite probar con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

El costo: las tácticas de modificabilidad introducen indirección, lo que puede perjudicar el rendimiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas]. Además, implica más interfaces e indirección, lo que puede ser excesivo para aplicaciones CRUD simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)].

En un motor en tiempo real, esa indirección es el precio a evaluar frente a la latencia.

Fuentes: atributos_calidad_y_tacticas.md, estilos_arquitectonicos.md
```

### Con few-shot — 5/5 (180 palabras)

```text
Añadir adaptadores e interfaces te da modificabilidad a cambio de rendimiento e indirección.

Por el lado positivo, la lógica de negocio deja de depender de frameworks e infraestructura, puedes probarla con adaptadores falsos y cambiar una tecnología sustituyendo solo su adaptador [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Además, encapsular detrás de interfaces y usar intermediarios como un broker o un adaptador son tácticas para reducir el acoplamiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

El costo es doble. Primero, más interfaces e indirección, que puede ser excesivo para aplicaciones simples [Fuente: estilos_arquitectonicos.md, Sección 2: Arquitectura hexagonal (Puertos y Adaptadores)]. Segundo, las tácticas de modificabilidad suelen introducir indirección, lo que puede perjudicar el rendimiento: es un compromiso clásico entre modificabilidad y rendimiento [Fuente: atributos_calidad_y_tacticas.md, Sección 6: Modificabilidad y sus tácticas].

En un motor de cotizaciones en tiempo real ese costo pesa más, porque la latencia es parte del requisito. Conviene reservar la indirección para los puntos que realmente cambian (fuentes de precios, motores de cálculo) y no para el camino crítico de cada cotización.

Fuentes: estilos_arquitectonicos.md, atributos_calidad_y_tacticas.md
```

## CMP-08 — Una startup de 3 desarrolladores quiere usar Kubernetes con 12 microservicios desde el primer día. ¿Qué compromiso hay entre escalabilidad y complejidad operativa?

Categoría: tradeoff · Ruta: RAG · Ejemplos: TRA-017, TRA-014, TRA-004

### Sin few-shot — 5/5 (204 palabras)

```text
El corpus disponible cubre este punto directamente.

Los microservicios ofrecen ventajas claras: despliegue independiente, escalado independiente por servicio, aislamiento de fallos, libertad tecnológica y equipos autónomos [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios]. Pero traen una "prima de microservicios": sistema distribuido con latencia de red y fallos parciales, consistencia eventual, transacciones distribuidas (sagas), observabilidad con trazas distribuidas y logs centralizados, y automatización de despliegues con madurez DevOps [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

Martin Fowler recomienda en "MonolithFirst" empezar casi siempre con un monolito, porque al inicio los límites del dominio no se conocen bien y equivocarse en los límites entre microservicios es muy costoso; en "Microservice Premium" sostiene que los microservicios solo compensan su costo cuando la complejidad del sistema es alta [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Para una startup de 3 desarrolladores, las señales a favor del monolito modular son: equipo pequeño y dominio aún cambiante [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno]. El ADR del dominio señala que microservicios desde el inicio exigirían orquestación de contenedores, trazas distribuidas, sagas y experiencia DevOps que el equipo no tiene, con alto riesgo de definir mal los servicios [Fuente: adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md, Sección 4: Alternativas consideradas].

Fuentes: estilos_arquitectonicos.md; adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md
```

### Con few-shot — 5/5 (191 palabras)

```text
El compromiso es claro: los microservicios dan escalado independiente por servicio y aislamiento de fallos, pero exigen pagar la "prima de microservicios": latencia de red y fallos parciales, consistencia eventual, transacciones distribuidas con sagas, observabilidad (trazas distribuidas, logs centralizados), automatización de despliegues y madurez organizacional DevOps [Fuente: estilos_arquitectonicos.md, Sección 4: Microservicios].

Para una startup de 3 desarrolladores, ese costo rara vez compensa. Fowler sostiene que los microservicios solo compensan su costo cuando la complejidad del sistema es alta; para complejidad baja o media, un monolito bien modularizado es más productivo [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno]. Además, recomienda empezar casi siempre con un monolito porque al inicio los límites del dominio no se conocen bien y equivocarse en los límites entre microservicios es muy costoso [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno].

Las señales a favor de microservicios incluyen varios equipos que despliegan sin coordinarse y una organización con automatización y operación maduras [Fuente: estilos_arquitectonicos.md, Sección 5: Monolito o microservicios: cuándo elegir cada uno]; con 3 personas y 12 servicios desde el día uno, ninguna de las dos se cumple.

Fuentes: estilos_arquitectonicos.md
```

## CMP-09 — Un pipeline de CI depende de un repositorio Git de 99,95 %, un runner de 99,8 % y un registro de imágenes de 99,9 % en serie. ¿Cuál es su disponibilidad y su downtime anual?

Categoría: calculo · Ruta: HERRAMIENTA · Ejemplos: CAL-002, CAL-020, CAL-001

### Sin few-shot — 5/5 (123 palabras)

```text
La disponibilidad del pipeline en serie es 99,6503499 % y su downtime anual es 30,6293 horas, equivalentes a 1837,76 minutos al año.

Fórmula usada: en una cadena en serie las disponibilidades se multiplican, A = 0,9995 × 0,998 × 0,999 = 0,996503499. El downtime se obtiene del tiempo no disponible: (1 − A) × 8760 horas/año = 0,003496501 × 8760 = 30,6293 horas/año, que en minutos son 1837,76.

Qué significa: aunque cada componente parece muy fiable por separado, el pipeline completo queda inoperativo unas 30,6 horas al año (algo más de un día completo), porque cualquier fallo de un solo eslabón detiene toda la cadena. El runner, con 99,8 %, es el componente que más degrada el conjunto.

Fuentes: herramienta de cálculo src/calculator.py
```

### Con few-shot — 5/5 (100 palabras)

```text
En serie el pipeline solo funciona si todos los componentes funcionan, así que se multiplican las disponibilidades: A = 0.9995 × 0.998 × 0.999 = 0.996503499.

- Disponibilidad: 0.996503499 (99.6503499 %).
- Downtime anual esperado: 30.6293 horas (1837.76 minutos).

La disponibilidad en serie siempre queda por debajo del componente más débil, aquí el runner de 99,8 %; para mejorarla conviene eliminar dependencias síncronas innecesarias o hacer redundante ese componente.

Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten infraestructura (misma zona, red o proveedor), la disponibilidad real será menor que la calculada.

Fuentes: herramienta de cálculo src/calculator.py
```

## CMP-10 — Un clúster de etcd de 5 nodos necesita mayoría (3 de 5) y cada nodo tiene 98 % de disponibilidad. ¿Qué disponibilidad tiene el clúster?

Categoría: calculo · Ruta: HERRAMIENTA · Ejemplos: CAL-014, CAL-016, CAL-006

### Sin few-shot — 5/5 (140 palabras)

```text
Con 3 de 5 nodos necesarios y una disponibilidad por nodo del 98 %, la herramienta calcula la disponibilidad de un sistema k-de-n (aquí k=3, n=5, disponibilidad=0.98).

Fórmula aplicada: se suman las probabilidades de que estén disponibles al menos 3 de los 5 nodos, es decir, los casos de exactamente 3, 4 y 5 nodos operativos, cada uno ponderado por la probabilidad binomial correspondiente.

Resultado exacto de la herramienta:
- Disponibilidad del clúster: 0.9999223808, es decir, 99.99223808 %.
- Downtime equivalente: 0.6799 horas al año, unos 40.8 minutos al año.

Interpretación: aunque cada nodo individual solo está disponible el 98 % del tiempo, el hecho de tolerar la caída de hasta 2 nodos eleva la disponibilidad del conjunto casi al 99.99 %, reduciendo el tiempo de indisponibilidad a menos de tres cuartos de hora anuales.

Fuentes: herramienta de cálculo src/calculator.py
```

### Con few-shot — 5/5 (106 palabras)

```text
Con redundancia 3-de-5 y componentes idénticos de 0.98, se usa la binomial: A = Σ de i=3 a 5 de C(5, i) · 0.98^i · (1 − 0.98)^(5 − i) = 0.9999223808.

- Disponibilidad: 0.9999223808 (99.99223808 %).
- Downtime anual esperado: 0.6799 horas (40.8 minutos).

El sistema tolera la caída de hasta 2 componente(s) sin dejar de operar, por eso la redundancia k-de-n es la base de los clústeres con quórum como etcd.

Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten infraestructura (misma zona, red o fuente de energía), la disponibilidad real será menor que la calculada.

Fuentes: herramienta de cálculo src/calculator.py
```
