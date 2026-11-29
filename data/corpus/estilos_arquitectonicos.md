# Estilos arquitectónicos: capas, hexagonal, monolito modular, microservicios y eventos

> Documento de síntesis elaborado para este proyecto. Fuentes base: Richards, M. y Ford, N. (2020). *Fundamentals of Software Architecture*. O'Reilly, capítulos 10 a 17; Cockburn, A. (2005). "Hexagonal Architecture"; Lewis, J. y Fowler, M. (2014). "Microservices"; Fowler, M. (2015). "MonolithFirst" y "Microservice Premium"; Fowler, M. (2017). "What do you mean by Event-Driven?". Ver `FUENTES.md` [9] a [13].

## 1. Arquitectura en capas (Layered)

La arquitectura en capas organiza los componentes en capas horizontales, cada una con un rol: presentación, lógica de negocio, persistencia y base de datos. En la variante cerrada, una petición solo puede pasar a la capa inmediatamente inferior, lo que aporta aislamiento: un cambio en la capa de persistencia no afecta a la de presentación.

Ventajas: simplicidad, bajo costo, familiaridad para la mayoría de los equipos y buena opción para aplicaciones pequeñas o como punto de partida. Desventajas: tiende a convertirse en un monolito difícil de desplegar y escalar por partes, y puede caer en el antipatrón sumidero (architecture sinkhole), donde las peticiones atraviesan capas sin que estas añadan lógica. Su partición es técnica, no por dominio, por lo que un cambio de negocio suele tocar todas las capas.

## 2. Arquitectura hexagonal (Puertos y Adaptadores)

La arquitectura hexagonal, propuesta por Alistair Cockburn, busca que la aplicación pueda ser usada igualmente por usuarios, programas, pruebas automatizadas o scripts, y desarrollarse y probarse aislada de sus dispositivos y bases de datos.

El núcleo de la aplicación contiene la lógica de negocio y se comunica con el exterior solo a través de puertos, que son interfaces definidas por la propia aplicación. Los adaptadores implementan esos puertos para una tecnología concreta. Los adaptadores primarios o de entrada (driving) invocan a la aplicación, por ejemplo un controlador REST, una interfaz de línea de comandos o un bot de mensajería. Los adaptadores secundarios o de salida (driven) son invocados por la aplicación, por ejemplo un repositorio de base de datos, un cliente de correo o un cliente de una API externa.

Beneficios: la lógica de negocio no depende de frameworks ni de infraestructura (aplica el principio de inversión de dependencias), se puede probar con adaptadores falsos y se puede cambiar una tecnología sustituyendo solo su adaptador. Costo: más interfaces e indirección, lo que puede ser excesivo para aplicaciones CRUD simples.

## 3. Monolito modular

Un monolito modular es una aplicación que se despliega como una sola unidad pero cuyo código está organizado en módulos alineados con el dominio (por ejemplo, Pedidos, Catálogo, Pagos), con límites explícitos, interfaces públicas entre módulos y sin acceso directo a los datos internos de otro módulo.

Ofrece muchas de las ventajas de diseño de los microservicios (alta cohesión, bajo acoplamiento, equipos que trabajan por dominio) sin sus costos operativos: un solo despliegue, llamadas en proceso sin latencia de red, transacciones locales ACID y una observabilidad más simple. Su limitación es que todo el sistema escala y se despliega junto, y que una falla grave en un módulo puede afectar a todo el proceso. Si los límites están bien definidos, un módulo puede extraerse después como microservicio cuando exista una razón concreta.

## 4. Microservicios

La arquitectura de microservicios, descrita por James Lewis y Martin Fowler, construye una aplicación como un conjunto de servicios pequeños, cada uno ejecutándose en su propio proceso y comunicándose con mecanismos ligeros (normalmente HTTP o mensajería). Sus características: componentización mediante servicios, organización alrededor de capacidades de negocio, productos en lugar de proyectos, endpoints inteligentes y tuberías tontas (smart endpoints and dumb pipes), gobierno y gestión de datos descentralizados (cada servicio es dueño de su base de datos), automatización de la infraestructura, diseño para la falla y diseño evolutivo.

Ventajas: despliegue independiente, escalado independiente por servicio, aislamiento de fallos, libertad tecnológica y equipos autónomos. Costos (la "prima de microservicios"): sistema distribuido con latencia de red y fallos parciales, consistencia eventual entre servicios, transacciones distribuidas (sagas), necesidad de observabilidad (trazas distribuidas, logs centralizados), automatización de despliegues y madurez organizacional DevOps.

## 5. Monolito o microservicios: cuándo elegir cada uno

Martin Fowler recomienda en "MonolithFirst" empezar casi siempre con un monolito, porque al inicio los límites del dominio no se conocen bien y equivocarse en los límites entre microservicios es muy costoso. En "Microservice Premium" argumenta que los microservicios solo compensan su costo cuando la complejidad del sistema es alta; para sistemas de complejidad baja o media, un monolito bien modularizado es más productivo.

Señales a favor de microservicios: necesidad real de escalar partes del sistema de forma independiente, varios equipos que necesitan desplegar sin coordinarse, requisitos de aislamiento de fallos o tecnológicos distintos por dominio, y una organización con automatización y operación maduras. Señales a favor del monolito modular: equipo pequeño, dominio aún cambiante, producto en fase de validación y presupuesto operativo limitado.

## 6. Arquitectura orientada a eventos (Event-Driven)

En la arquitectura orientada a eventos, los componentes se comunican produciendo y consumiendo eventos de forma asíncrona, lo que desacopla a productores y consumidores en el tiempo y en el conocimiento mutuo. Richards y Ford distinguen dos topologías: la topología broker, sin coordinador central, donde los eventos se difunden por un intermediario de mensajes y cada procesador reacciona y publica nuevos eventos (alta escalabilidad y desacoplamiento, pero difícil manejo de errores y del flujo global); y la topología mediator, donde un mediador orquesta los pasos de un evento complejo (mejor control del flujo y del manejo de errores, a cambio de más acoplamiento y un posible cuello de botella).

Fowler distingue varios patrones que suelen confundirse bajo el nombre "event-driven": notificación de eventos (el evento solo avisa que algo cambió y el consumidor consulta los detalles), transferencia de estado transportada por el evento (event-carried state transfer, el evento lleva los datos para que el consumidor no tenga que consultar), event sourcing (el estado se reconstruye a partir del registro completo de eventos) y CQRS.

Ventajas: escalabilidad, desacoplamiento, capacidad de reaccionar en tiempo real y extensibilidad (nuevos consumidores sin cambiar productores). Desventajas: consistencia eventual, mayor dificultad para depurar y probar flujos, necesidad de manejar mensajes duplicados (consumidores idempotentes) y el orden de los eventos.
