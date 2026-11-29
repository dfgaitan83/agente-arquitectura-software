# Compromisos arquitectónicos (trade-offs) y el método ATAM

> Documento de síntesis elaborado para este proyecto. Fuentes base: Kazman, R., Klein, M. y Clements, P. (2000). *ATAM: Method for Architecture Evaluation*. CMU/SEI-2000-TR-004, Software Engineering Institute; Brewer, E. (2000). "Towards Robust Distributed Systems" (PODC); Gilbert, S. y Lynch, N. (2002). *ACM SIGACT News*, 33(2); Abadi, D. (2012). "Consistency Tradeoffs in Modern Distributed Database System Design". *IEEE Computer*, 45(2); Richards y Ford (2020), capítulo 1. Ver `FUENTES.md` [9] y [20] a [23].

## 1. Todo en arquitectura es un compromiso

Richards y Ford formulan la primera ley de la arquitectura de software: todo en arquitectura de software es un compromiso (trade-off). Si un arquitecto cree haber encontrado algo que no implica un compromiso, probablemente aún no lo ha identificado. Por eso la pregunta "¿cuál es la mejor arquitectura?" no tiene respuesta absoluta: depende de qué atributos de calidad se prioricen en el contexto del negocio.

Un compromiso existe cuando una decisión mejora un atributo de calidad a costa de otro. La tarea del arquitecto no es eliminar los compromisos sino hacerlos explícitos, justificarlos frente a los objetivos del negocio y documentarlos (por ejemplo, en ADRs).

## 2. ATAM: propósito y resultados

El ATAM (Architecture Tradeoff Analysis Method), desarrollado por el Software Engineering Institute (SEI) de Carnegie Mellon, es un método para evaluar una arquitectura respecto a sus objetivos de atributos de calidad, descubriendo riesgos y compromisos antes de que sea costoso cambiarla. No busca dar una calificación a la arquitectura, sino revelar cómo las decisiones arquitectónicas afectan a los atributos de calidad.

Sus resultados principales son: los enfoques arquitectónicos identificados, un árbol de utilidad con los escenarios priorizados, y la clasificación de las decisiones en riesgos, no riesgos, puntos de sensibilidad y puntos de compromiso (tradeoff points), además de temas de riesgo (risk themes) que agrupan riesgos sistémicos.

## 3. Puntos de sensibilidad y puntos de compromiso

Un punto de sensibilidad es una propiedad de uno o más componentes (o de sus relaciones) que es crítica para lograr una respuesta particular de un atributo de calidad. Ejemplo: la latencia de un servicio es sensible al número de saltos de red entre componentes; la confidencialidad es sensible al nivel de cifrado.

Un punto de compromiso (tradeoff point) es una propiedad que afecta a más de un atributo de calidad y es un punto de sensibilidad para más de uno de ellos, en direcciones opuestas. Ejemplo: aumentar el nivel de cifrado mejora la seguridad pero empeora el rendimiento; aumentar el número de réplicas mejora la disponibilidad pero aumenta el costo y la complejidad de mantener la consistencia.

Un riesgo es una decisión arquitectónica potencialmente problemática a la luz de los atributos de calidad; un no riesgo es una buena decisión que se apoya en supuestos que deben hacerse explícitos.

## 4. Los pasos del ATAM

El ATAM se organiza en nueve pasos: 1) presentar el método ATAM a los participantes; 2) presentar los impulsores de negocio (business drivers); 3) presentar la arquitectura; 4) identificar los enfoques arquitectónicos; 5) generar el árbol de utilidad de atributos de calidad; 6) analizar los enfoques arquitectónicos; 7) generar y priorizar escenarios mediante una lluvia de ideas con todos los interesados; 8) volver a analizar los enfoques arquitectónicos con los nuevos escenarios; y 9) presentar los resultados.

El árbol de utilidad descompone la "utilidad" del sistema en atributos de calidad, luego en refinamientos y finalmente en escenarios concretos, cada uno priorizado con dos calificaciones (Alta, Media, Baja): su importancia para el negocio y la dificultad o riesgo de lograrlo. Los escenarios (A, A) son los que reciben mayor atención en el análisis.

## 5. Teorema CAP

El teorema CAP, planteado por Eric Brewer en 2000 y demostrado formalmente por Gilbert y Lynch en 2002, establece que un sistema de datos distribuido no puede garantizar simultáneamente consistencia (C, todas las lecturas ven la escritura más reciente), disponibilidad (A, toda petición a un nodo que no ha fallado recibe respuesta) y tolerancia a particiones (P, el sistema sigue operando aunque se pierdan mensajes entre nodos).

Como las particiones de red no se pueden descartar en un sistema distribuido real, la decisión práctica es qué sacrificar durante una partición: un sistema CP rechaza o bloquea peticiones para no devolver datos inconsistentes; un sistema AP sigue respondiendo aunque algunos nodos devuelvan datos desactualizados, y reconcilia después (consistencia eventual).

## 6. PACELC: latencia frente a consistencia

Daniel Abadi propuso PACELC para completar CAP: si hay una partición (P), el sistema elige entre disponibilidad (A) y consistencia (C); en caso contrario (E, else), en operación normal, elige entre latencia (L) y consistencia (C). La observación clave es que el compromiso entre latencia y consistencia existe siempre, no solo durante fallos: garantizar consistencia fuerte exige replicación síncrona o lecturas y escrituras por quórum, lo que añade viajes de red y aumenta la latencia, sobre todo entre regiones geográficas.

Ejemplos: sistemas como Cassandra o DynamoDB en su configuración por defecto se clasifican como PA/EL (priorizan disponibilidad y baja latencia, con consistencia eventual configurable); bases de datos relacionales distribuidas con consistencia fuerte se clasifican como PC/EC.

## 7. Compromisos frecuentes entre atributos de calidad

Latencia frente a consistencia fuerte: la replicación síncrona y los quórums garantizan que todos lean el último valor, pero cada escritura espera confirmaciones remotas. Alternativa: consistencia eventual con resolución de conflictos, aceptable cuando leer datos ligeramente desactualizados no causa daño de negocio (por ejemplo, contadores de "me gusta" frente a saldos bancarios).

Escalabilidad frente a complejidad operativa: los microservicios y el escalado horizontal permiten escalar partes de forma independiente, pero exigen orquestación de contenedores, trazas distribuidas, gestión de fallos parciales y equipos con experiencia DevOps.

Disponibilidad frente a costo: cada nueve adicional requiere más redundancia (zonas o regiones), monitoreo y personal de guardia; el costo crece de forma aproximadamente exponencial.

Rendimiento frente a modificabilidad: las capas de indirección, interfaces y adaptadores facilitan los cambios pero añaden llamadas y transformaciones que aumentan la latencia.

Seguridad frente a usabilidad: la autenticación multifactor, las sesiones cortas y las validaciones estrictas reducen riesgos pero añaden fricción para el usuario.

Consistencia frente a disponibilidad durante particiones: ver CAP. La decisión depende del costo de negocio de devolver un dato incorrecto frente al costo de no responder.
