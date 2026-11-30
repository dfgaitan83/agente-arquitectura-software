# Monolitos, microservicios, DDD, estilos de comunicación, ACID frente a BASE y patrón Saga

> Documento de síntesis elaborado para este proyecto. Fuentes base: Foote, B. y Yoder, J. (1997). "Big Ball of Mud"; Lewis y Fowler (2014); Fowler (2015); Evans (2003); Vernon (2013); Fielding, R. T. (2000). *Architectural Styles and the Design of Network-based Software Architectures* (tesis doctoral, UC Irvine); especificación de GraphQL; documentación oficial de gRPC; Pritchett, D. (2008). "BASE: An ACID Alternative". *ACM Queue*; Garcia-Molina y Salem (1987); Richardson (2018). Ver `FUENTES.md` [7], [8], [11], [15], [16] y [31] a [35].

## 1. Monolito tradicional

### Definición y ventajas
Un monolito es una aplicación que se construye y se despliega como una sola unidad, normalmente con una única base de datos compartida. Ventajas reales: desarrollo inicial rápido, un solo artefacto para probar y desplegar, llamadas en proceso sin latencia de red, transacciones ACID locales y una depuración y observabilidad sencillas.

### El riesgo de la gran bola de barro
Sin límites internos claros, un monolito tiende a convertirse en lo que Foote y Yoder llamaron "Big Ball of Mud" (gran bola de barro): código enmarañado y sin estructura, donde cualquier parte depende de cualquier otra. Consecuencias: cambios lentos y riesgosos, equipos que se bloquean entre sí, imposibilidad de escalar partes por separado y despliegues de todo o nada. El problema no es ser un monolito sino ser un monolito sin modularidad.

## 2. Monolito modular

### Definición
Es un monolito, una sola unidad desplegable, cuyo código se organiza en módulos alineados con el dominio, por ejemplo Pedidos, Catálogo o Pagos. Cada módulo tiene límites explícitos, una interfaz pública y es dueño de sus datos (su propio esquema), sin acceder directamente a las tablas de otro módulo.

### Por qué es un punto intermedio
Obtiene buena parte de los beneficios de diseño de los microservicios (alta cohesión, bajo acoplamiento, equipos por dominio) sin la complejidad operativa de un sistema distribuido. Si un módulo necesita más adelante escalar o desplegarse de forma independiente, sus límites bien definidos permiten extraerlo como microservicio. Fowler recomienda empezar así (MonolithFirst) cuando los límites del dominio aún no se conocen bien.

## 3. Microservicios

### Definición y características
Conjunto de servicios pequeños y autónomos, cada uno en su propio proceso, desplegable de forma independiente, organizado alrededor de una capacidad de negocio y dueño de sus datos; se comunican por mecanismos ligeros como HTTP o mensajería (Lewis y Fowler, 2014).

### Ventajas y costos
Ventajas: despliegue y escalado independientes por servicio, aislamiento de fallos, libertad tecnológica por servicio y equipos autónomos. Costos: latencia de red y fallos parciales, consistencia eventual entre servicios, transacciones distribuidas mediante sagas, necesidad de observabilidad distribuida (trazas, logs centralizados, métricas), automatización del despliegue (CI/CD, contenedores, orquestación) y madurez organizacional.

### Comparación de los tres enfoques
Despliegue: monolito y monolito modular tienen uno solo; los microservicios, uno por servicio. Datos: el monolito tradicional comparte todo; el modular separa esquemas por módulo; los microservicios tienen una base de datos por servicio. Transacciones: ACID local en ambos monolitos; sagas y consistencia eventual en microservicios. Complejidad operativa: baja, baja y alta. Escalado: todo junto, todo junto y por servicio. Mejor para: productos pequeños o prototipos; equipos pequeños o medianos con dominio en evolución; y organizaciones con varios equipos, necesidades de escala diferenciada y madurez DevOps.

## 4. Domain-Driven Design (DDD)

### Lenguaje ubicuo (Ubiquitous Language)
Vocabulario riguroso y compartido entre expertos del negocio y desarrolladores, usado en conversaciones, documentación y código: si el negocio dice "reserva confirmada", el código tiene una clase o un estado con ese nombre. Reduce errores de traducción entre el negocio y el software.

### Contextos delimitados (Bounded Contexts)
Un contexto delimitado es el límite explícito dentro del cual un modelo del dominio y su lenguaje ubicuo son consistentes. El mismo término puede significar cosas distintas en contextos distintos: "Producto" en Catálogo (descripción, fotos) no es lo mismo que en Inventario (existencias, bodega). Cada contexto tiene su propio modelo, y los contextos delimitados son el criterio más usado para definir los límites de los microservicios o de los módulos de un monolito modular.

### Entidades y objetos de valor (Value Objects)
Una entidad se define por su identidad, que persiste en el tiempo aunque cambien sus atributos: un Pedido número 1024 sigue siendo el mismo pedido aunque cambie su estado. Un objeto de valor se define solo por sus atributos, no tiene identidad propia, es inmutable y se compara por valor: una cantidad de Dinero (100, COP) o una Dirección. Preferir objetos de valor simplifica el modelo y evita efectos secundarios.

### Agregados
Un agregado es un grupo de entidades y objetos de valor tratado como una unidad de consistencia, con una entidad raíz que es el único punto de acceso externo; por ejemplo, el agregado Pedido con sus líneas de pedido. Reglas recomendadas por Vernon: proteger los invariantes dentro del agregado, diseñar agregados pequeños, referenciar otros agregados solo por su identificador y modificar un solo agregado por transacción, usando consistencia eventual entre agregados.

## 5. Comunicación síncrona y asíncrona

### Comunicación síncrona
El cliente envía una petición y espera la respuesta para continuar (petición-respuesta), por ejemplo REST, GraphQL o gRPC. Es simple de razonar y da una respuesta inmediata, pero acopla temporalmente a los servicios: si el servicio llamado está lento o caído, el que llama también se ve afectado, y en cadenas largas la disponibilidad compuesta en serie se reduce. Requiere timeouts, reintentos y circuit breakers.

### Comunicación asíncrona
El emisor publica un mensaje o evento en un broker (colas o publicación-suscripción, como RabbitMQ o Kafka) y continúa sin esperar. Desacopla en el tiempo, absorbe picos de carga y tolera que el receptor esté temporalmente caído, a cambio de consistencia eventual, mayor complejidad de depuración y la necesidad de manejar duplicados (idempotencia) y el orden de los mensajes.

## 6. REST frente a GraphQL frente a gRPC

### REST
Estilo arquitectónico definido por Roy Fielding en su tesis doctoral de 2000. Sus restricciones son cliente-servidor, sin estado (stateless), cacheable, interfaz uniforme (recursos identificados por URI, manipulados con representaciones como JSON y verbos HTTP como GET, POST, PUT y DELETE), sistema en capas y, opcionalmente, código bajo demanda. Ventajas: simple, universal, aprovecha la caché HTTP y es fácil de depurar. Desventajas: sobre-obtención (over-fetching) o sub-obtención (under-fetching) de datos y varias llamadas para componer una vista.

### GraphQL
Lenguaje de consulta para APIs creado por Facebook y publicado en 2015. Expone un único endpoint y un esquema tipado; el cliente especifica exactamente qué campos necesita y puede obtener datos relacionados en una sola consulta. Ventajas: evita el over-fetching y el under-fetching, ideal para clientes diversos (web, móvil) y con esquema autodocumentado. Desventajas: la caché HTTP es más difícil, consultas complejas pueden sobrecargar el servidor (requiere limitar profundidad y costo), riesgo de problemas N+1 en los resolvers y mayor complejidad en el servidor.

### gRPC
Framework de llamadas a procedimientos remotos creado por Google. Usa HTTP/2 como transporte y Protocol Buffers como formato binario, con contratos definidos en archivos .proto a partir de los cuales se genera código cliente y servidor. Soporta llamadas unarias y streaming en ambos sentidos. Ventajas: alto rendimiento, mensajes compactos, contratos fuertemente tipados y streaming bidireccional, ideal para comunicación interna entre microservicios. Desventajas: formato binario no legible por humanos, soporte limitado en navegadores (requiere gRPC-Web o un proxy) y mayor acoplamiento al contrato.

### Criterios de elección
REST para APIs públicas y CRUD sencillos, donde importan la interoperabilidad y la caché. GraphQL cuando muchos clientes con necesidades de datos distintas consumen un mismo backend (backend para frontends). gRPC para comunicación interna servicio a servicio de baja latencia y alto volumen, o cuando se necesita streaming.

## 7. Transacciones ACID frente a consistencia eventual (BASE)

### Propiedades ACID
Atomicidad: la transacción se ejecuta completa o no se ejecuta. Consistencia: lleva la base de datos de un estado válido a otro, respetando las reglas e invariantes. Aislamiento (isolation): las transacciones concurrentes no ven los estados intermedios de las otras. Durabilidad: una vez confirmada, la transacción sobrevive a fallos. Son naturales en una base de datos única, como la de un monolito.

### Modelo BASE
Dan Pritchett describió BASE en 2008 como alternativa para sistemas distribuidos de gran escala: Basically Available (el sistema prioriza seguir respondiendo), Soft state (el estado puede cambiar con el tiempo aunque no haya entradas nuevas, mientras se propagan las actualizaciones) y Eventual consistency (si no hay nuevas escrituras, todas las réplicas convergen al mismo valor). Es la consecuencia práctica de elegir disponibilidad durante particiones según el teorema CAP.

### Cuándo usar cada modelo
ACID cuando un dato incorrecto, aunque sea por poco tiempo, tiene alto costo de negocio: saldos, pagos o inventario crítico, idealmente dentro de un mismo servicio o agregado. BASE cuando la disponibilidad y la escala importan más que la consistencia inmediata: contadores, catálogos, recomendaciones o feeds. En microservicios se combinan: ACID dentro de cada servicio y consistencia eventual entre servicios mediante eventos y sagas.

## 8. Patrón Saga: orquestación frente a coreografía

### Qué resuelve una saga
Una saga implementa una transacción de negocio que abarca varios servicios como una secuencia de transacciones locales; cada paso publica un evento o mensaje que dispara el siguiente. Si un paso falla, se ejecutan transacciones compensatorias que deshacen semánticamente los pasos ya completados, como reembolsar un pago o liberar una reserva. Evita el commit en dos fases (2PC), que bloquea recursos y reduce la disponibilidad.

### Saga por coreografía
No hay coordinador central: cada servicio escucha eventos, hace su transacción local y publica el siguiente evento. Ejemplo: Pedidos publica PedidoCreado, Pagos lo escucha, cobra y publica PagoRealizado, e Inventario lo escucha y reserva stock. Ventajas: bajo acoplamiento y simplicidad en flujos cortos. Desventajas: el flujo completo no está en ningún lugar, es difícil de depurar y monitorear y aparecen dependencias cíclicas al crecer.

### Saga por orquestación
Un orquestador central, a menudo implementado como una máquina de estados persistida, envía comandos a cada participante y decide el siguiente paso o las compensaciones según las respuestas. Ventajas: el flujo es explícito, fácil de entender, probar y monitorear, y no hay dependencias cíclicas. Desventajas: el orquestador es un componente más que mantener y existe el riesgo de concentrar en él demasiada lógica de negocio. Richardson recomienda la orquestación para sagas no triviales; el ADR-D02 del corpus aplica este patrón.
