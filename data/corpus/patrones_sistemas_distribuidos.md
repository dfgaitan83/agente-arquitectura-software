# Patrones para sistemas distribuidos: CQRS, Saga, Circuit Breaker y resiliencia

> Documento de síntesis elaborado para este proyecto. Fuentes base: Fowler, M. (2011). "CQRS"; Garcia-Molina, H. y Salem, K. (1987). "Sagas". *ACM SIGMOD*; Richardson, C. (2018). *Microservices Patterns*. Manning, capítulos 4 y 7; Nygard, M. T. (2018). *Release It!* (2.ª ed.). Pragmatic Bookshelf, capítulo 5; Fowler, M. (2014). "CircuitBreaker"; Microsoft, *Cloud Design Patterns* (Azure Architecture Center). Ver `FUENTES.md` [14] a [19].

## 1. CQRS: separación de comandos y consultas

CQRS (Command Query Responsibility Segregation) consiste en usar un modelo para actualizar la información (comandos) distinto del modelo para leerla (consultas). Deriva del principio CQS de Bertrand Meyer, que separa los métodos que cambian el estado de los que lo consultan, pero lo lleva al nivel de los modelos y, opcionalmente, de los almacenes de datos.

El lado de escritura aplica las reglas de negocio y valida invariantes; el lado de lectura mantiene vistas o proyecciones optimizadas para las consultas (desnormalizadas, en otra base de datos o en un índice de búsqueda) que se actualizan a partir de eventos.

Cuándo conviene: cuando las cargas de lectura y escritura son muy asimétricas y deben escalar por separado, cuando las consultas requieren vistas muy distintas del modelo de escritura o cuando se combina con event sourcing. Costos: mayor complejidad, consistencia eventual entre el modelo de escritura y las proyecciones de lectura, y más infraestructura. Fowler advierte que para la mayoría de los sistemas CRUD, CQRS añade complejidad riesgosa sin beneficio suficiente, por lo que debe aplicarse solo en partes específicas del sistema.

## 2. Saga: transacciones distribuidas con compensaciones

Una saga es una secuencia de transacciones locales en la que cada transacción actualiza datos dentro de un solo servicio y publica un evento o mensaje que dispara la siguiente. Si un paso falla, la saga ejecuta transacciones compensatorias que deshacen semánticamente los pasos anteriores (por ejemplo, reembolsar un pago o liberar el inventario reservado). El concepto fue propuesto por Garcia-Molina y Salem en 1987 para transacciones de larga duración.

Se usa porque en microservicios cada servicio tiene su propia base de datos y no es viable una transacción distribuida con commit en dos fases (2PC), que reduce la disponibilidad y bloquea recursos. A diferencia de una transacción ACID, una saga carece de aislamiento: otros procesos pueden ver estados intermedios, por lo que se aplican contramedidas como bloqueos semánticos (estados como PENDIENTE), versionado o relecturas.

## 3. Saga: coreografía frente a orquestación

En la saga por coreografía no hay coordinador central: cada servicio escucha eventos y decide qué hacer y qué evento publicar. Es simple y con bajo acoplamiento para flujos de pocos pasos, pero el flujo global queda disperso, es difícil de entender y de depurar, y existe riesgo de dependencias cíclicas entre servicios.

En la saga por orquestación, un orquestador (un objeto o servicio de saga) indica a cada participante qué paso ejecutar mediante comandos y reacciona a sus respuestas, manteniendo el estado de la saga como una máquina de estados. Centraliza la lógica del flujo, facilita entender, probar y monitorear la saga y evita dependencias cíclicas, a cambio de concentrar lógica en el orquestador, que no debe convertirse en un servicio con demasiada lógica de negocio. Richardson recomienda la orquestación para sagas que no sean triviales.

## 4. Circuit Breaker (cortocircuito)

El patrón Circuit Breaker, popularizado por Michael Nygard en *Release It!*, protege a un sistema de seguir invocando a una dependencia que está fallando. Envuelve las llamadas remotas en un objeto que vigila las fallas y funciona como una máquina de tres estados:

Cerrado (closed): las llamadas pasan normalmente y se cuentan las fallas; si superan un umbral (por ejemplo, 5 fallas consecutivas o un porcentaje de error en una ventana), el circuito se abre.

Abierto (open): las llamadas fallan de inmediato sin invocar a la dependencia (fail fast), devolviendo un error o una respuesta alternativa (fallback). Tras un tiempo de espera, pasa a semiabierto.

Semiabierto (half-open): se permite un número limitado de llamadas de prueba; si tienen éxito, el circuito se cierra; si fallan, vuelve a abrirse.

Beneficios: evita fallas en cascada, libera hilos y conexiones que quedarían bloqueados esperando, da tiempo a la dependencia para recuperarse y permite degradación elegante. Debe combinarse con tiempos límite (timeouts), ya que una llamada sin timeout puede bloquearse indefinidamente, y con monitoreo de los cambios de estado del circuito.

## 5. Reintentos con espera exponencial (Retry)

El patrón Retry reintenta una operación que falló por una causa transitoria (un error de red momentáneo, un servicio temporalmente sobrecargado). Buenas prácticas: reintentar solo errores transitorios y operaciones idempotentes, limitar el número de reintentos, usar espera exponencial (exponential backoff) con variación aleatoria (jitter) para no sincronizar a todos los clientes y no reintentar cuando el circuit breaker está abierto. Los reintentos sin control pueden empeorar una sobrecarga y provocar una tormenta de reintentos (retry storm).

## 6. Bulkhead (mamparo)

El patrón Bulkhead aísla los recursos (pools de hilos, conexiones o instancias) usados para cada dependencia o tipo de cliente, como los compartimentos estancos de un barco, para que la falla o saturación de uno no agote los recursos de todo el sistema. Por ejemplo, asignar un pool de conexiones separado para el proveedor de pagos evita que su lentitud bloquee las consultas del catálogo.

## 7. API Gateway y Strangler Fig

Un API Gateway es un punto de entrada único para los clientes que enruta las peticiones a los servicios internos y puede encargarse de responsabilidades transversales: autenticación, limitación de tasa, terminación TLS, agregación de respuestas y traducción de protocolos. Su riesgo es convertirse en un cuello de botella o en un punto único de falla si no se escala y replica.

El patrón Strangler Fig (higuera estranguladora) permite migrar gradualmente un sistema heredado: una fachada intercepta las peticiones y las redirige poco a poco hacia la nueva implementación, funcionalidad por funcionalidad, hasta que el sistema antiguo puede retirarse. Reduce el riesgo frente a una reescritura completa de una sola vez.
