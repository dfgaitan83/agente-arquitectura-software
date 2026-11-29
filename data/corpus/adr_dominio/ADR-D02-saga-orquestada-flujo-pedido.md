# ADR-D02: Usar una saga orquestada para el flujo de pedido, pago y preparación

> ADR de ejemplo del dominio, elaborado para este proyecto sobre el sistema ficticio "PedidosUni". Formato de Nygard (2011). Patrón según Richardson (2018), capítulo 4. Ver `FUENTES.md` [16] y [24].

## 1. Estado

Aceptado. Complementa a ADR-D01.

## 2. Contexto

Confirmar un pedido en PedidosUni involucra a sistemas que no comparten una base de datos: el módulo de Pedidos (propio), una pasarela de pagos externa (proveedor de terceros con su propia API) y el sistema de gestión de cocina de cada cafetería (otro sistema existente, con su propia API). No es posible una transacción ACID que abarque los tres, y el proveedor de pagos no soporta el protocolo de commit en dos fases (2PC).

El flujo es: crear el pedido en estado PENDIENTE, cobrar el pago, enviar la orden a la cocina y confirmar el pedido. Si la cocina rechaza la orden (por ejemplo, un producto agotado), el pago debe reembolsarse. El equipo necesita ver con claridad en qué paso está cada pedido para dar soporte a los usuarios.

## 3. Decisión

Se implementa el flujo como una saga orquestada. Un orquestador de saga dentro del módulo de Pedidos mantiene el estado de cada pedido como una máquina de estados (PENDIENTE, PAGADO, EN_PREPARACION, CONFIRMADO, CANCELADO) y envía comandos a cada participante:

1. Crear pedido en estado PENDIENTE (transacción local).
2. Solicitar el cobro a la pasarela de pagos. Compensación: solicitar el reembolso.
3. Enviar la orden al sistema de cocina. Compensación: cancelar la orden en cocina.
4. Marcar el pedido como CONFIRMADO.

Si un paso falla, el orquestador ejecuta las compensaciones de los pasos ya completados en orden inverso y marca el pedido como CANCELADO. El estado PENDIENTE actúa como bloqueo semántico para que el usuario no vea un pedido como confirmado antes de tiempo. Cada comando lleva un identificador de idempotencia para que un reintento no genere cobros duplicados.

## 4. Alternativas consideradas

Saga por coreografía: cada sistema reaccionaría a eventos del anterior. Se descarta porque los sistemas externos (pasarela y cocina) no publican eventos en un bus común, y porque el flujo quedaría disperso y sería difícil de rastrear para soporte.

Commit en dos fases (2PC): se descarta porque los participantes externos no lo soportan y porque bloquea recursos y reduce la disponibilidad si un participante no responde.

## 5. Consecuencias

Positivas: el flujo completo está en un solo lugar y es fácil de entender, probar y monitorear; el estado de cada pedido es consultable para soporte; las fallas parciales se resuelven con compensaciones explícitas.

Negativas: no hay aislamiento como en ACID, así que se necesitan estados intermedios visibles (PENDIENTE) y comunicarlos al usuario; las compensaciones deben diseñarse y probarse para cada paso; el reembolso no es instantáneo y debe informarse al usuario; el orquestador debe persistir su estado para sobrevivir a reinicios.

Compromiso explícito: se acepta la consistencia eventual y la complejidad de diseñar compensaciones a cambio de no depender de transacciones distribuidas bloqueantes y de mantener la disponibilidad del flujo de pedidos.
