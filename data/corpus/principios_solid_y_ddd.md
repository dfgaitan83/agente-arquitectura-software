# Principios SOLID y Diseño Guiado por el Dominio (DDD)

> Documento de síntesis elaborado para este proyecto. Fuentes base: Martin, R. C. (2017). *Clean Architecture*. Prentice Hall, capítulos 7 a 11 y 22; Evans, E. (2003). *Domain-Driven Design: Tackling Complexity in the Heart of Software*. Addison-Wesley; Vernon, V. (2013). *Implementing Domain-Driven Design*. Addison-Wesley. Ver `FUENTES.md` [6], [7] y [8].

## 1. Principio de responsabilidad única (SRP)

El principio de responsabilidad única (Single Responsibility Principle) establece que un módulo debe ser responsable ante uno, y solo un, actor. Un actor es un grupo de interesados que solicita cambios por la misma razón. No significa que un módulo deba "hacer una sola cosa", sino que debe tener una sola razón para cambiar.

Ejemplo: si una clase Empleado calcula el pago (requerido por finanzas) y también genera reportes de horas (requeridos por recursos humanos), un cambio pedido por un actor puede romper la funcionalidad del otro. La solución es separar esas responsabilidades en módulos distintos.

## 2. Principio abierto/cerrado (OCP)

El principio abierto/cerrado, formulado por Bertrand Meyer en 1988, establece que un artefacto de software debe estar abierto a la extensión pero cerrado a la modificación. El comportamiento debe poder ampliarse añadiendo código nuevo en lugar de cambiar el existente.

A nivel arquitectónico se logra separando las cosas que cambian por razones distintas y organizando las dependencias para que los componentes de alto nivel (reglas de negocio) queden protegidos de los cambios en los de bajo nivel (interfaz de usuario, base de datos).

## 3. Principio de sustitución de Liskov (LSP)

El principio de sustitución de Liskov, propuesto por Barbara Liskov en 1987, establece que los objetos de un subtipo deben poder sustituir a los objetos de su tipo base sin alterar la corrección del programa. Un subtipo debe respetar el contrato del tipo base: no reforzar las precondiciones, no debilitar las poscondiciones y preservar los invariantes.

El ejemplo clásico de violación es el cuadrado que hereda de rectángulo: cambiar el ancho de un cuadrado también cambia su alto, lo que rompe el comportamiento esperado por quien usa un rectángulo. A nivel arquitectónico, el LSP aplica a interfaces y servicios: todas las implementaciones de una interfaz REST deben comportarse según el mismo contrato.

## 4. Principio de segregación de interfaces (ISP)

El principio de segregación de interfaces establece que los clientes no deben verse obligados a depender de interfaces que no usan. Es preferible tener varias interfaces pequeñas y específicas que una interfaz grande y general. Depender de algo que contiene más de lo necesario expone al cliente a cambios y recompilaciones que no le afectan, y a nivel arquitectónico puede arrastrar dependencias innecesarias.

## 5. Principio de inversión de dependencias (DIP)

El principio de inversión de dependencias establece que los módulos de alto nivel no deben depender de los módulos de bajo nivel; ambos deben depender de abstracciones. Las abstracciones no deben depender de los detalles; los detalles deben depender de las abstracciones.

En la práctica, la lógica de negocio define interfaces (por ejemplo, un repositorio de pedidos) y la infraestructura las implementa (por ejemplo, un repositorio PostgreSQL). Así la dirección de la dependencia del código fuente se invierte respecto al flujo de control. El DIP es la base de la Arquitectura Limpia (Clean Architecture) y de la Arquitectura Hexagonal.

## 6. La regla de dependencia de la Arquitectura Limpia

La Arquitectura Limpia organiza el sistema en círculos concéntricos: entidades (reglas de negocio de la empresa) en el centro, luego casos de uso (reglas de negocio de la aplicación), luego adaptadores de interfaz (controladores, presentadores, gateways) y en el exterior frameworks y drivers (web, base de datos, dispositivos).

La regla de dependencia dice que las dependencias del código fuente solo pueden apuntar hacia adentro: nada en un círculo interno puede conocer algo de un círculo externo. Esto hace que las reglas de negocio sean independientes de frameworks, de la interfaz de usuario y de la base de datos, y fáciles de probar.

## 7. DDD estratégico: lenguaje ubicuo y contextos delimitados

El Diseño Guiado por el Dominio (Domain-Driven Design) propone que el diseño del software refleje un modelo del dominio construido en colaboración entre desarrolladores y expertos del negocio.

El lenguaje ubicuo es un vocabulario común y riguroso que comparten expertos y desarrolladores, y que se usa en conversaciones, documentación y código. El contexto delimitado (bounded context) es el límite explícito dentro del cual un modelo y su lenguaje ubicuo son válidos y consistentes. Un mismo término (por ejemplo "Cliente") puede significar cosas distintas en el contexto de Ventas y en el de Soporte; cada contexto tiene su propio modelo. Los contextos delimitados son un criterio muy usado para definir los límites de los microservicios.

## 8. Mapa de contextos

El mapa de contextos (context map) documenta las relaciones entre contextos delimitados. Patrones de relación principales: kernel compartido (shared kernel, dos equipos comparten una parte del modelo), cliente/proveedor (customer/supplier, el equipo aguas abajo influye en las prioridades del de aguas arriba), conformista (el equipo aguas abajo adopta el modelo del de aguas arriba sin traducirlo), capa anticorrupción (anticorruption layer, una capa de traducción que protege el modelo propio de un modelo externo o heredado), servicio de host abierto (open host service) con lenguaje publicado (published language), y caminos separados (separate ways, sin integración).

## 9. DDD táctico: entidades, objetos de valor y agregados

Una entidad es un objeto definido por su identidad y continuidad en el tiempo, no por sus atributos (por ejemplo, un Pedido con su número). Un objeto de valor (value object) se define solo por sus atributos, es inmutable y se compara por valor (por ejemplo, una cantidad de Dinero o una Dirección).

Un agregado es un grupo de entidades y objetos de valor que se trata como una unidad de consistencia, con una entidad raíz que es el único punto de acceso desde fuera. Las reglas de diseño de agregados de Vernon recomiendan: modelar invariantes verdaderos dentro de los límites de consistencia, diseñar agregados pequeños, referenciar otros agregados solo por su identidad y usar consistencia eventual fuera del límite del agregado. Una transacción debería modificar un solo agregado.

Otros elementos tácticos: los eventos de dominio registran algo relevante que ocurrió en el dominio (por ejemplo, PedidoConfirmado), los repositorios dan acceso a agregados como si fueran una colección en memoria y los servicios de dominio contienen operaciones que no pertenecen naturalmente a una entidad.
