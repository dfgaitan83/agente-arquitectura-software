# ADR-D03: Proteger la integración con la pasarela de pagos con Circuit Breaker, timeouts y reintentos

> ADR de ejemplo del dominio, elaborado para este proyecto sobre el sistema ficticio "PedidosUni". Formato de Nygard (2011). Patrones según Nygard (2018), capítulo 5, y Microsoft *Cloud Design Patterns*. Ver `FUENTES.md` [17], [19] y [24].

## 1. Estado

Aceptado. Complementa a ADR-D02.

## 2. Contexto

Durante una prueba de carga en hora pico, la pasarela de pagos externa empezó a responder en más de 20 segundos. Las peticiones de pago de PedidosUni no tenían un tiempo límite, por lo que los hilos del servidor quedaron bloqueados esperando respuesta y el pool de conexiones se agotó. Como consecuencia, también dejaron de responder funcionalidades que no dependen de los pagos, como la consulta del catálogo: una falla en una dependencia externa se propagó en cascada a todo el sistema.

La pasarela declara una disponibilidad de 99,5 %. El resto de la ruta crítica (balanceador 99,99 %, aplicación 99,9 % y base de datos gestionada 99,95 %) en serie con la pasarela da una disponibilidad aproximada de 99,34 % para el flujo de pago, unas 58 horas de inactividad al año. El objetivo es que una falla de la pasarela no afecte a la disponibilidad del resto de funcionalidades.

## 3. Decisión

Se aplican tres tácticas combinadas en el adaptador de la pasarela de pagos:

1. Timeout: toda llamada a la pasarela tiene un tiempo límite de 3 segundos.
2. Retry con espera exponencial y jitter: hasta 2 reintentos solo ante errores transitorios (timeouts, HTTP 502, 503 o 504) y siempre con clave de idempotencia para evitar cobros duplicados.
3. Circuit Breaker: si el 50 % de las llamadas falla en una ventana de 20 llamadas, el circuito se abre durante 30 segundos; mientras está abierto, los pagos fallan de inmediato y el pedido queda en estado PENDIENTE_PAGO con un mensaje al usuario para reintentar más tarde. Después pasa a semiabierto y deja pasar 3 llamadas de prueba.

Además, se aplica el patrón Bulkhead: la pasarela usa un pool de conexiones propio, separado del resto de la aplicación, para que su saturación no agote los recursos del catálogo. Los cambios de estado del circuito generan alertas en el monitoreo.

## 4. Alternativas consideradas

Solo reintentos: se descarta porque, ante una pasarela caída, los reintentos multiplican la carga y prolongan el bloqueo (tormenta de reintentos).

Segunda pasarela de pagos en paralelo (redundancia activa): elevaría la disponibilidad del pago de 99,5 % a aproximadamente 99,9975 % si ambas fueran independientes, pero duplica los costos de integración, la conciliación contable y los contratos. Se pospone hasta que el volumen de ventas lo justifique.

## 5. Consecuencias

Positivas: una falla de la pasarela queda aislada y el catálogo y el resto de funcionalidades siguen disponibles (degradación elegante); se liberan hilos y conexiones rápidamente (fail fast); la pasarela recibe menos carga mientras se recupera.

Negativas: durante la apertura del circuito no se pueden cobrar pedidos y algunos usuarios deberán reintentar; los umbrales (50 %, 30 segundos, 3 segundos de timeout) son puntos de sensibilidad que deben calibrarse con datos reales de producción; se añade complejidad de configuración y de pruebas de los estados del circuito.

Compromiso explícito: se acepta rechazar temporalmente algunos pagos para proteger la disponibilidad global del sistema y evitar fallas en cascada.
