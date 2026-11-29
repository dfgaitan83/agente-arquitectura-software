# ADR-D01: Adoptar un monolito modular en lugar de microservicios para la plataforma de pedidos

> ADR de ejemplo del dominio, elaborado para este proyecto sobre un sistema ficticio ("PedidosUni", plataforma de pedidos de una cafetería universitaria). Formato de Nygard, M. (2011). "Documenting Architecture Decisions". Ver `FUENTES.md` [24].

## 1. Estado

Aceptado.

## 2. Contexto

PedidosUni es una plataforma web y móvil para que estudiantes y docentes hagan pedidos anticipados a las cafeterías del campus. El equipo de desarrollo tiene cinco personas, ninguna con experiencia operando sistemas distribuidos en producción. El producto está en fase de validación (MVP) y se espera que el modelo de negocio y los límites entre funcionalidades cambien durante los primeros seis meses. La carga esperada es de unos 3000 pedidos diarios con picos de 300 pedidos por minuto en las horas de almuerzo. El presupuesto de infraestructura es limitado: una sola máquina virtual con una base de datos gestionada.

Los atributos de calidad prioritarios son la modificabilidad (el dominio cambiará), la facilidad de despliegue para un equipo pequeño y el costo operativo bajo. La disponibilidad objetivo es 99,5 % en horario académico.

## 3. Decisión

Se adopta un monolito modular: una sola aplicación desplegable organizada en módulos alineados con contextos delimitados del dominio (Catálogo, Pedidos, Pagos, Notificaciones). Cada módulo expone una interfaz pública y es dueño de su propio esquema en la base de datos compartida; ningún módulo accede directamente a las tablas de otro. La comunicación entre módulos se hace mediante llamadas en proceso a esas interfaces y, para efectos secundarios no críticos (como enviar notificaciones), mediante eventos de dominio internos.

## 4. Alternativas consideradas

Microservicios desde el inicio: permitirían escalar y desplegar Pedidos y Pagos de forma independiente, pero exigirían orquestación de contenedores, trazas distribuidas, consistencia eventual con sagas y experiencia DevOps que el equipo no tiene. Con límites de dominio aún inestables, el riesgo de definir mal los servicios es alto y corregirlo es costoso ("prima de microservicios").

Monolito en capas sin módulos: es más simple al inicio, pero su partición técnica (controladores, servicios, repositorios) mezcla los dominios y dificulta una futura extracción de servicios.

## 5. Consecuencias

Positivas: un único despliegue y pipeline; transacciones ACID locales para crear un pedido y reservar inventario; depuración y observabilidad simples; costo de infraestructura bajo; límites de módulo que permiten extraer un microservicio más adelante si aparece una razón concreta (por ejemplo, escalar Pagos de forma independiente).

Negativas: todo el sistema escala junto (se mitiga con escalado vertical y caché del catálogo); una falla grave de memoria en un módulo puede detener todo el proceso; se requiere disciplina y revisión de código o reglas automáticas de dependencias para que los módulos no se acoplen entre sí.

Compromiso explícito: se sacrifica escalabilidad independiente y aislamiento de fallos a cambio de simplicidad operativa, menor costo y mayor velocidad de cambio, coherente con la fase de validación del producto.
