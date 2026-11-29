# Atributos de calidad y tácticas arquitectónicas

> Documento de síntesis elaborado para este proyecto. Fuente base: Bass, L., Clements, P. y Kazman, R. (2021). *Software Architecture in Practice* (4.ª ed.). Addison-Wesley. Capítulos 3 (atributos de calidad), 4 (disponibilidad), 8 (modificabilidad), 9 (rendimiento) y 11 (seguridad). Ver `FUENTES.md` [1].

## 1. Qué es un atributo de calidad

Un atributo de calidad es una propiedad medible o comprobable de un sistema que indica qué tan bien satisface las necesidades de sus interesados (stakeholders), más allá de la funcionalidad básica. Ejemplos: disponibilidad, rendimiento, modificabilidad, seguridad, capacidad de prueba (testability), usabilidad, desplegabilidad e interoperabilidad.

La funcionalidad describe lo que el sistema hace; los atributos de calidad describen qué tan bien lo hace. La arquitectura es la principal responsable de los atributos de calidad: dos sistemas con la misma funcionalidad pueden tener arquitecturas muy diferentes según los atributos que prioricen. Los atributos de calidad no se pueden lograr de forma aislada: mejorar uno suele afectar a otros (por ejemplo, añadir cifrado mejora la seguridad pero aumenta la latencia).

## 2. Escenarios de atributos de calidad

Para que un atributo de calidad sea verificable se expresa como un escenario de atributo de calidad con seis partes:

1. Fuente del estímulo: entidad que genera el estímulo (un usuario, un atacante, un componente interno, un reloj).
2. Estímulo: condición que llega al sistema (una petición, un fallo, un ataque, una solicitud de cambio).
3. Artefacto: la parte del sistema afectada (todo el sistema, un proceso, un módulo, la base de datos).
4. Entorno: condiciones en las que ocurre (operación normal, sobrecarga, modo degradado, tiempo de desarrollo).
5. Respuesta: actividad que el sistema realiza ante el estímulo.
6. Medida de la respuesta: valor cuantificable que permite verificar si se cumple el requisito (tiempo de recuperación, latencia en el percentil 99, esfuerzo en horas, porcentaje de disponibilidad).

Ejemplo de disponibilidad: "Cuando el servidor primario de base de datos falla (estímulo) durante operación normal (entorno), el sistema conmuta a la réplica secundaria (respuesta) en menos de 30 segundos sin pérdida de transacciones confirmadas (medida)". Un requisito como "el sistema debe ser rápido" no es un escenario porque no es medible.

## 3. Disponibilidad

La disponibilidad es la capacidad del sistema de estar listo para cumplir su función cuando se necesita, enmascarando o reparando fallos de forma que el tiempo acumulado de interrupción no supere un valor requerido. Se relaciona con la confiabilidad (reliability), pero añade la noción de recuperación: un sistema puede fallar y seguir siendo altamente disponible si se recupera rápido.

Se distingue entre falla (failure), que es la desviación observable del comportamiento especificado, y defecto o falta (fault), que es la causa que puede producir la falla. Las tácticas de disponibilidad buscan evitar que una falta se convierta en una falla visible para el usuario.

La disponibilidad en estado estacionario se calcula como A = MTBF / (MTBF + MTTR), donde MTBF es el tiempo medio entre fallas y MTTR el tiempo medio de reparación. Por eso la disponibilidad puede mejorarse aumentando el MTBF (prevenir fallos) o reduciendo el MTTR (recuperarse más rápido).

## 4. Tácticas de disponibilidad

Una táctica es una decisión de diseño que influye en la respuesta de un atributo de calidad. Las tácticas de disponibilidad se agrupan en tres categorías:

Detectar fallas: ping/echo (un componente envía un mensaje y espera respuesta en un tiempo límite), heartbeat o latido (un componente emite periódicamente una señal de vida y un monitor detecta su ausencia), monitor (componente que vigila la salud de otros), marca de tiempo (timestamp) para detectar secuencias incorrectas de eventos, verificación de cordura (sanity checking), votación (comparar resultados de réplicas, por ejemplo redundancia modular triple), detección de excepciones y autoprueba (self-test).

Recuperarse de fallas (preparación y reparación): redundancia activa o hot spare (todas las réplicas procesan en paralelo y una toma el control de inmediato), redundancia pasiva o warm spare (solo la primaria procesa y las secundarias reciben actualizaciones periódicas de estado), repuesto en frío o cold spare (la réplica se inicia solo cuando ocurre la falla, con mayor tiempo de recuperación), manejo de excepciones, rollback a un estado válido conocido, reintento (retry) ante fallas transitorias, degradación elegante (graceful degradation: mantener las funciones más críticas cuando falla una parte) y reconfiguración.

Recuperarse de fallas (reintroducción): operación en sombra (shadow), resincronización de estado, reinicio escalonado (escalating restart) y reenvío sin parada (non-stop forwarding).

Prevenir fallas: retirar de servicio (removal from service, por ejemplo reiniciar un componente para evitar fugas de memoria), transacciones (garantizar atomicidad para que un fallo no deje estados inconsistentes), modelo predictivo (anticipar fallos a partir de métricas) y prevención de excepciones.

## 5. Rendimiento y sus tácticas

El rendimiento (performance) es la capacidad del sistema de cumplir requisitos de tiempo: cuánto tarda en responder a eventos (latencia) y cuántos eventos procesa por unidad de tiempo (throughput o rendimiento). Las medidas típicas son latencia promedio y percentiles (p95, p99), throughput, jitter y tasa de eventos descartados.

Tácticas para controlar la demanda de recursos: gestionar la tasa de peticiones (muestreo, limitación de tasa o rate limiting), limitar la respuesta a eventos, priorizar eventos, reducir la sobrecarga computacional (por ejemplo eliminar intermediarios), acotar tiempos de ejecución y aumentar la eficiencia de los algoritmos.

Tácticas para gestionar recursos: aumentar recursos (escalar vertical u horizontalmente), introducir concurrencia, mantener múltiples copias de cómputo (por ejemplo, un pool de servidores detrás de un balanceador de carga), mantener múltiples copias de datos (caché y replicación), acotar el tamaño de colas y planificar el uso de recursos (scheduling).

## 6. Modificabilidad y sus tácticas

La modificabilidad trata sobre el costo y el riesgo de realizar cambios: qué puede cambiar, quién realiza el cambio, cuándo y con qué esfuerzo. Depende principalmente de la cohesión (qué tan relacionadas están las responsabilidades de un módulo) y del acoplamiento (qué tanto un cambio en un módulo obliga a cambiar otros).

Tácticas: aumentar la cohesión (dividir un módulo, redistribuir responsabilidades), reducir el acoplamiento (encapsular detrás de interfaces, usar un intermediario como un broker o un adaptador, abstraer servicios comunes, restringir dependencias mediante capas) y diferir el enlace (defer binding: decidir en tiempo de configuración o ejecución en vez de en tiempo de compilación, por ejemplo con archivos de configuración, plugins o inyección de dependencias).

Las tácticas de modificabilidad suelen introducir indirección, lo que puede perjudicar el rendimiento: es un compromiso clásico entre modificabilidad y rendimiento.

## 7. Seguridad y sus tácticas

La seguridad es la capacidad de proteger datos e información del acceso no autorizado mientras se sigue dando acceso a las personas y sistemas autorizados. Se caracteriza con la tríada CIA: confidencialidad, integridad y disponibilidad.

Tácticas: detectar ataques (detección de intrusos, detección de denegación de servicio, verificación de integridad de mensajes), resistir ataques (identificar, autenticar y autorizar actores, limitar el acceso, limitar la exposición, cifrar datos, separar entidades, validar entradas), reaccionar ante ataques (revocar acceso, bloquear cuentas tras intentos fallidos, informar a los actores) y recuperarse de ataques (mantener una pista de auditoría y restaurar el estado).

## 8. Escalabilidad

La escalabilidad es la capacidad del sistema de manejar un aumento de carga añadiendo recursos sin rediseñarlo. El escalado vertical (scale up) añade capacidad a una sola máquina (más CPU o memoria) y tiene un límite físico y de costo. El escalado horizontal (scale out) añade más instancias y requiere que los componentes sean preferiblemente sin estado (stateless) o que el estado se particione (sharding).

El escalado horizontal mejora la disponibilidad porque hay varias instancias, pero aumenta la complejidad operativa: balanceo de carga, consistencia de datos distribuidos, observabilidad y despliegue coordinado.
