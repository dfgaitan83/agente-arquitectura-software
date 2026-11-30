"""
Generador reproducible de ``data/examples.json`` (banco few-shot, 100 ejemplos).

Por qué un script y no escribir el JSON a mano:
    - Las citas se escriben con marcadores cortos ({A2}, {R3_5}) y el script las
      reemplaza por la etiqueta EXACTA que produce ``src/rag.py`` para esa sección
      (ej. "[Fuente: atributos_calidad_y_tacticas.md, Sección 2: Escenarios de
      atributos de calidad]"). Así ningún ejemplo enseña al modelo una cita falsa.
    - La línea final "Fuentes:" se genera a partir de las citas usadas.
    - Las 25 respuestas de "calculo" se calculan con ``src/calculator.py``: los
      números de los ejemplos son exactamente los que devolvería la herramienta.

Marcadores de documento:
    A = atributos_calidad_y_tacticas.md      S = disponibilidad_y_slas.md
    V = vistas_4mas1_y_c4.md                 P = principios_solid_y_ddd.md
    E = estilos_arquitectonicos.md           D = patrones_sistemas_distribuidos.md
    T = tradeoffs_y_atam.md                  R1/R2/R3 = ADR-D01/D02/D03 (adr_dominio/)

Temas EXCLUIDOS a propósito (son las 10 preguntas de eval/eval_compare_dataset.json,
para garantizar cero fuga de datos): vista de procesos, regla de dependencia de la
Arquitectura Limpia, CQRS en módulos con muchas lecturas, Strangler Fig, Bulkhead,
CAP para datos financieros, rendimiento vs modificabilidad, microservicios para un
equipo pequeño (y el ADR-D01), serie 99,95/99,8/99,9 y quórum 3-de-5.

Ejecutar desde la raíz:  python data/build_examples.py
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.calculator import execute  # noqa: E402
from src.rag import load_corpus  # noqa: E402

DOCS = {
    "A": "atributos_calidad_y_tacticas.md",
    "S": "disponibilidad_y_slas.md",
    "V": "vistas_4mas1_y_c4.md",
    "P": "principios_solid_y_ddd.md",
    "E": "estilos_arquitectonicos.md",
    "D": "patrones_sistemas_distribuidos.md",
    "T": "tradeoffs_y_atam.md",
    "R1": "adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md",
    "R2": "adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md",
    "R3": "adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md",
}
_MARKER = re.compile(r"\{(R\d_\d|[A-Z]\d)\}")

# ---------------------------------------------------------------------------
# Ejemplos de texto: (pregunta, respuesta con marcadores de cita)
# ---------------------------------------------------------------------------
CONCEPTUAL = [
    ("¿Qué es un atributo de calidad y en qué se diferencia de la funcionalidad?",
     "Un atributo de calidad es una propiedad medible o comprobable que indica qué tan bien el sistema satisface a sus interesados, más allá de la funcionalidad básica {A1}.\n\n- La funcionalidad describe lo que el sistema hace.\n- Los atributos de calidad describen qué tan bien lo hace: disponibilidad, rendimiento, modificabilidad, seguridad, entre otros {A1}.\n\nLa arquitectura es la principal responsable de estos atributos: dos sistemas con la misma funcionalidad pueden tener arquitecturas muy distintas según los atributos que prioricen {A1}."),
    ("¿Cuáles son las partes de un escenario de atributo de calidad?",
     "Un escenario de atributo de calidad tiene seis partes {A2}:\n\n- Fuente del estímulo: quién lo genera (usuario, atacante, componente).\n- Estímulo: la condición que llega (petición, fallo, ataque, cambio).\n- Artefacto: la parte del sistema afectada.\n- Entorno: las condiciones (operación normal, sobrecarga, modo degradado).\n- Respuesta: lo que hace el sistema.\n- Medida de la respuesta: el valor cuantificable que permite verificar el requisito.\n\nSin la medida de la respuesta, el requisito no es verificable {A2}."),
    ("¿Por qué \"el sistema debe ser rápido\" no sirve como requisito de calidad?",
     "Porque no es medible: un requisito de calidad debe expresarse como un escenario con una medida de la respuesta cuantificable {A2}.\n\nUna versión verificable sería: \"ante 500 peticiones por segundo en operación normal, el 99 % de las respuestas se entrega en menos de 300 ms\". Ahí aparecen el estímulo, el entorno y la medida, como la latencia en un percentil {A2}. El rendimiento se caracteriza justamente con medidas como latencia, percentiles y throughput {A5}."),
    ("¿Cuál es la diferencia entre una falla y una falta en disponibilidad?",
     "Son conceptos distintos {A3}:\n\n- Falla (failure): la desviación observable del comportamiento especificado, la que percibe el usuario.\n- Falta o defecto (fault): la causa que puede producir esa falla.\n\nLas tácticas de disponibilidad buscan que una falta no se convierta en una falla visible: detectarla a tiempo, recuperarse o prevenirla {A3}. Por eso un sistema puede tener faltas y seguir siendo altamente disponible si se recupera rápido {A3}. Por ejemplo, un servicio que se reinicia solo en segundos tras un error interno tiene una falta, pero el usuario apenas percibe la falla."),
    ("¿Qué es una táctica arquitectónica?",
     "Una táctica es una decisión de diseño que influye en la respuesta de un atributo de calidad {A4}.\n\nPor ejemplo, para disponibilidad las tácticas se agrupan en detectar fallas (heartbeat, ping/echo), recuperarse de fallas (redundancia activa o pasiva, rollback, reintento) y prevenir fallas (transacciones, retirar de servicio) {A4}. Para modificabilidad, tácticas como encapsular o usar un intermediario reducen el acoplamiento {A6}.\n\nLas tácticas son más pequeñas que los patrones: un patrón suele combinar varias tácticas."),
    ("¿Cómo funcionan las tácticas heartbeat y ping/echo?",
     "Ambas son tácticas para detectar fallas {A4}:\n\n- Ping/echo: un componente envía un mensaje y espera la respuesta dentro de un tiempo límite; si no llega, se considera que el otro falló.\n- Heartbeat (latido): el componente vigilado emite periódicamente una señal de vida y un monitor detecta su ausencia.\n\nLa diferencia es quién inicia la comunicación: en ping/echo pregunta el monitor; en heartbeat informa el componente vigilado {A4}."),
    ("¿En qué se diferencian la redundancia activa, la pasiva y el repuesto en frío?",
     "Son tácticas de recuperación con distinto tiempo de conmutación {A4}:\n\n- Redundancia activa (hot spare): todas las réplicas procesan en paralelo y una toma el control de inmediato.\n- Redundancia pasiva (warm spare): solo la primaria procesa y las secundarias reciben actualizaciones periódicas de estado.\n- Repuesto en frío (cold spare): la réplica se inicia solo cuando ocurre la falla, con mayor tiempo de recuperación.\n\nA mayor preparación de la réplica, menor tiempo de recuperación, pero mayor consumo de recursos {A4}."),
    ("¿Qué es la degradación elegante?",
     "La degradación elegante (graceful degradation) es una táctica de recuperación de fallas: cuando falla una parte del sistema, se mantienen las funciones más críticas en lugar de caer por completo {A4}.\n\nUn ejemplo es el de PedidosUni: si la pasarela de pagos falla, el circuit breaker se abre y el catálogo sigue disponible aunque temporalmente no se puedan cobrar pedidos {R3_5}. Es preferible a una caída total: el usuario conserva las funciones esenciales mientras se repara la parte afectada."),
    ("¿Qué tácticas existen para controlar la demanda de recursos en rendimiento?",
     "Las tácticas para controlar la demanda de recursos son {A5}:\n\n- Gestionar la tasa de peticiones (muestreo, rate limiting).\n- Limitar la respuesta a eventos.\n- Priorizar eventos.\n- Reducir la sobrecarga computacional, por ejemplo eliminando intermediarios.\n- Acotar los tiempos de ejecución.\n- Aumentar la eficiencia de los algoritmos.\n\nSe complementan con las tácticas para gestionar recursos, como aumentar recursos, introducir concurrencia o usar caché {A5}."),
    ("¿Qué diferencia hay entre latencia y throughput?",
     "Son dos medidas del rendimiento {A5}:\n\n- Latencia: cuánto tarda el sistema en responder a un evento. Se mide con promedios y percentiles como p95 o p99.\n- Throughput: cuántos eventos procesa por unidad de tiempo.\n\nPueden mejorar o empeorar por separado: procesar en lotes grandes aumenta el throughput pero puede elevar la latencia de cada petición. Otras medidas útiles son el jitter y la tasa de eventos descartados {A5}."),
    ("¿De qué depende la modificabilidad de un sistema?",
     "La modificabilidad trata del costo y el riesgo de hacer cambios, y depende principalmente de dos propiedades {A6}:\n\n- Cohesión: qué tan relacionadas están las responsabilidades de un módulo. Más cohesión facilita los cambios.\n- Acoplamiento: qué tanto un cambio en un módulo obliga a cambiar otros. Menos acoplamiento reduce el impacto.\n\nPor eso sus tácticas buscan aumentar la cohesión (dividir módulos, redistribuir responsabilidades) y reducir el acoplamiento (encapsular, usar intermediarios, restringir dependencias) {A6}."),
    ("¿Qué significa diferir el enlace (defer binding)?",
     "Diferir el enlace es una táctica de modificabilidad: decidir un comportamiento en tiempo de configuración o de ejecución en lugar de fijarlo en tiempo de compilación {A6}.\n\nEjemplos:\n- Archivos de configuración.\n- Plugins cargados en ejecución.\n- Inyección de dependencias.\n\nAsí se puede cambiar el comportamiento sin modificar ni recompilar el código {A6}. El costo es que parte del comportamiento queda fuera del código fuente, así que la configuración también debe versionarse y probarse."),
    ("¿Qué es la tríada CIA en seguridad?",
     "La seguridad se caracteriza con la tríada CIA {A7}:\n\n- Confidencialidad: los datos solo los ven quienes están autorizados.\n- Integridad: los datos no se alteran sin autorización.\n- Disponibilidad: el sistema sigue dando acceso a los usuarios legítimos.\n\nLas tácticas de seguridad se organizan en detectar, resistir, reaccionar y recuperarse de ataques; por ejemplo, autenticar y autorizar actores, cifrar datos o mantener una pista de auditoría {A7}."),
    ("¿Qué diferencia hay entre escalado vertical y escalado horizontal?",
     "Son dos formas de manejar más carga {A8}:\n\n- Vertical (scale up): se añade capacidad a una sola máquina (más CPU o memoria). Tiene un límite físico y de costo.\n- Horizontal (scale out): se añaden más instancias. Requiere que los componentes sean preferiblemente sin estado o que el estado se particione (sharding).\n\nEl escalado horizontal también mejora la disponibilidad, porque hay varias instancias que pueden atender si una falla {A8}."),
    ("¿Qué relación hay entre MTBF, MTTR y la disponibilidad?",
     "La disponibilidad en estado estacionario es A = MTBF / (MTBF + MTTR) {S2}:\n\n- MTBF: tiempo medio entre fallas, es decir, cada cuánto falla el sistema.\n- MTTR: tiempo medio de reparación, es decir, cuánto tarda en volver a operar.\n\nCon un MTBF de 1000 horas y un MTTR de 1 hora, A ≈ 0,999. Si el MTTR baja a 6 minutos, A ≈ 0,9999 {S2}. Por eso recuperarse rápido es tan efectivo como evitar fallos {S2}."),
    ("¿Qué diferencia hay entre un SLI, un SLO y un SLA?",
     "Son tres niveles relacionados {S4}:\n\n- SLI (indicador): una métrica cuantitativa del servicio, como el porcentaje de peticiones exitosas o la latencia p99.\n- SLO (objetivo): el valor objetivo para un SLI en un periodo, por ejemplo 99,9 % de peticiones exitosas en 30 días.\n- SLA (acuerdo): un contrato con los usuarios que incluye consecuencias, como reembolsos, si no se cumplen los SLO.\n\nEl SLA suele ser menos estricto que el SLO interno, para dejar un margen de seguridad {S4}."),
    ("¿Qué es un presupuesto de errores?",
     "Es la cantidad de indisponibilidad aceptable que deja un SLO {S5}. Con un SLO de 99,9 %, el presupuesto es el 0,1 % del tiempo o de las peticiones, unos 43 minutos en un mes de 30 días {S5}.\n\nSe usa para decidir:\n- Si queda presupuesto, el equipo puede desplegar y asumir riesgos.\n- Si se agota, se priorizan la estabilidad y la confiabilidad sobre las nuevas funcionalidades {S5}."),
    ("¿Qué es un agregado en DDD?",
     "Un agregado es un grupo de entidades y objetos de valor que se trata como una unidad de consistencia, con una entidad raíz que es el único punto de acceso desde fuera {P9}.\n\nLas reglas de Vernon recomiendan {P9}:\n- Modelar invariantes verdaderos dentro del límite de consistencia.\n- Diseñar agregados pequeños.\n- Referenciar otros agregados solo por su identidad.\n- Usar consistencia eventual fuera del límite del agregado.\n\nUna transacción debería modificar un solo agregado {P9}."),
    ("¿Qué es una vista arquitectónica?",
     "Una vista es una representación de un conjunto de elementos del sistema y sus relaciones, elegida para atender las preocupaciones de un grupo de interesados {V1}.\n\nSe necesitan varias porque una arquitectura es demasiado compleja para un solo diagrama: un desarrollador necesita la estructura de módulos y un operador la topología de despliegue {V1}. Documentar una arquitectura consiste en elegir las vistas relevantes, documentarlas y añadir la información común a varias, como la justificación de las decisiones {V1}."),
    ("¿Qué representa la vista lógica del modelo 4+1?",
     "La vista lógica describe la funcionalidad que el sistema ofrece a los usuarios finales {V2}.\n\n- Elementos: abstracciones del dominio como clases, objetos, módulos o paquetes, y sus relaciones.\n- Notación habitual: diagramas de clases o de paquetes UML.\n- Pregunta que responde: ¿qué hace el sistema y con qué conceptos?\n\nEs una de las cuatro vistas del modelo de Kruchten, junto con la de procesos, la de desarrollo y la física {V2}."),
    ("¿Para qué sirve la vista de escenarios del modelo 4+1?",
     "La vista de escenarios es el \"+1\" del modelo {V6}. Un pequeño conjunto de casos de uso importantes muestra cómo colaboran los elementos de las otras cuatro vistas.\n\nCumple dos funciones {V6}:\n- Guía el descubrimiento de los elementos de la arquitectura durante el diseño.\n- Sirve para validar e ilustrar la arquitectura una vez diseñada.\n\nTambién muestra la correspondencia entre las vistas, que no son independientes {V6}."),
    ("¿Cuáles son los niveles del modelo C4?",
     "El modelo C4 de Simon Brown describe la arquitectura en cuatro niveles de zoom {V7}:\n\n- Contexto del sistema: el sistema, sus usuarios y los sistemas externos.\n- Contenedores: unidades desplegables por separado (aplicación web, API, base de datos, cola). No son necesariamente contenedores Docker.\n- Componentes: las agrupaciones de funcionalidad dentro de un contenedor.\n- Código: clases e interfaces, recomendado solo para las partes más complejas.\n\nSe añaden diagramas complementarios: paisaje del sistema, dinámico y de despliegue {V8}."),
    ("¿Qué dice el principio de responsabilidad única?",
     "El SRP establece que un módulo debe ser responsable ante uno, y solo un, actor {P1}. Un actor es un grupo de interesados que pide cambios por la misma razón. No significa \"hacer una sola cosa\", sino tener una sola razón para cambiar {P1}.\n\nEjemplo: si una clase Empleado calcula el pago (finanzas) y también genera reportes de horas (recursos humanos), un cambio pedido por un actor puede romper lo del otro. La solución es separar esas responsabilidades {P1}."),
    ("¿Qué establece el principio de sustitución de Liskov?",
     "El LSP, propuesto por Barbara Liskov, establece que los objetos de un subtipo deben poder sustituir a los de su tipo base sin alterar la corrección del programa {P3}.\n\nPara cumplirlo, el subtipo debe {P3}:\n- No reforzar las precondiciones.\n- No debilitar las poscondiciones.\n- Preservar los invariantes.\n\nEl ejemplo clásico de violación es el cuadrado que hereda de rectángulo. A nivel arquitectónico aplica a interfaces y servicios: todas las implementaciones deben respetar el mismo contrato {P3}."),
    ("¿Qué es un contexto delimitado y qué relación tiene con el lenguaje ubicuo?",
     "En DDD, el lenguaje ubicuo es un vocabulario común y riguroso que comparten expertos y desarrolladores, y que se usa en conversaciones, documentación y código {P7}.\n\nEl contexto delimitado (bounded context) es el límite explícito dentro del cual un modelo y su lenguaje ubicuo son válidos y consistentes {P7}. Un mismo término como \"Cliente\" puede significar cosas distintas en Ventas y en Soporte; cada contexto tiene su propio modelo. Los contextos delimitados son un criterio muy usado para definir límites de microservicios {P7}."),
]

PATTERN = [
    ("¿Qué es la arquitectura en capas y qué ventajas tiene?",
     "La arquitectura en capas organiza los componentes en capas horizontales con roles definidos: presentación, lógica de negocio, persistencia y base de datos {E1}. En la variante cerrada, una petición solo pasa a la capa inmediatamente inferior, lo que aísla los cambios {E1}.\n\nVentajas {E1}:\n- Simplicidad y bajo costo.\n- Familiaridad para la mayoría de los equipos.\n- Buen punto de partida para aplicaciones pequeñas.\n\nSu partición es técnica y no por dominio, así que un cambio de negocio suele tocar todas las capas {E1}."),
    ("¿Qué es el antipatrón sumidero en una arquitectura en capas?",
     "El antipatrón sumidero (architecture sinkhole) ocurre cuando las peticiones atraviesan las capas sin que estas añadan lógica: cada capa solo pasa la petición a la siguiente {E1}.\n\nEs una desventaja típica de la arquitectura en capas, junto con su tendencia a convertirse en un monolito difícil de desplegar y escalar por partes {E1}. Si la mayoría de las peticiones son de paso, la separación en capas añade costo sin beneficio."),
    ("¿Qué son los puertos y adaptadores en la arquitectura hexagonal?",
     "En la arquitectura hexagonal de Alistair Cockburn, el núcleo contiene la lógica de negocio y se comunica con el exterior solo a través de puertos {E2}:\n\n- Puertos: interfaces definidas por la propia aplicación.\n- Adaptadores: implementaciones de esos puertos para una tecnología concreta.\n\nAsí la lógica de negocio no depende de frameworks ni de infraestructura, se puede probar con adaptadores falsos y se puede cambiar una tecnología sustituyendo solo su adaptador {E2}."),
    ("¿Cuál es la diferencia entre adaptadores primarios y secundarios en la arquitectura hexagonal?",
     "Se distinguen por quién inicia la interacción {E2}:\n\n- Adaptadores primarios o de entrada (driving): invocan a la aplicación. Por ejemplo, un controlador REST, una interfaz de línea de comandos o un bot de mensajería.\n- Adaptadores secundarios o de salida (driven): son invocados por la aplicación. Por ejemplo, un repositorio de base de datos, un cliente de correo o un cliente de una API externa.\n\nAmbos implementan puertos definidos por el núcleo, que nunca conoce la tecnología concreta {E2}."),
    ("¿Qué es un monolito modular?",
     "Un monolito modular es una aplicación que se despliega como una sola unidad, pero cuyo código está organizado en módulos alineados con el dominio, como Pedidos, Catálogo o Pagos {E3}.\n\nCaracterísticas {E3}:\n- Límites explícitos e interfaces públicas entre módulos.\n- Ningún módulo accede directamente a los datos internos de otro.\n- Llamadas en proceso, sin latencia de red, y transacciones locales ACID.\n\nSi los límites están bien definidos, un módulo puede extraerse más adelante como microservicio {E3}."),
    ("¿Qué limitaciones tiene un monolito modular?",
     "Sus principales limitaciones son {E3}:\n\n- Todo el sistema escala y se despliega junto.\n- Una falla grave en un módulo puede afectar a todo el proceso.\n\nAdemás, mantener los límites exige disciplina: si los módulos empiezan a acceder a los datos internos de otros, se pierde la ventaja de la modularidad {E3}. A cambio ofrece un solo despliegue, transacciones locales y una observabilidad más simple {E3}. Por eso conviene vigilar sus límites con revisiones de código o reglas automáticas de dependencias entre módulos."),
    ("¿Cuáles son las características de los microservicios según Lewis y Fowler?",
     "Lewis y Fowler describen los microservicios como servicios pequeños, cada uno en su propio proceso, que se comunican con mecanismos ligeros como HTTP o mensajería {E4}. Sus características son {E4}:\n\n- Componentización mediante servicios.\n- Organización alrededor de capacidades de negocio.\n- Productos en lugar de proyectos.\n- Endpoints inteligentes y tuberías tontas.\n- Gobierno y gestión de datos descentralizados.\n- Automatización de la infraestructura.\n- Diseño para la falla y diseño evolutivo.\n\nEstas características explican tanto sus ventajas, como el despliegue y el escalado independientes, como su costo operativo {E4}."),
    ("¿Qué significa \"smart endpoints and dumb pipes\" en microservicios?",
     "Es una de las características de los microservicios descritas por Lewis y Fowler {E4}. La lógica de negocio vive en los servicios (endpoints inteligentes) y el canal de comunicación solo transporta mensajes (tuberías tontas), normalmente con HTTP o mensajería ligera {E4}.\n\nSe opone a poner reglas de negocio o transformaciones complejas en el bus de integración, lo que acoplaría a los servicios con ese intermediario. Así cada servicio conserva su autonomía y puede evolucionar y desplegarse sin depender de un bus de integración central."),
    ("¿Por qué en microservicios cada servicio debe ser dueño de su base de datos?",
     "La gestión de datos descentralizada es una característica de los microservicios: cada servicio es dueño de su base de datos {E4}. Así un servicio puede cambiar su esquema y desplegarse de forma independiente sin coordinarse con los demás.\n\nEl costo es que ya no hay transacciones ACID entre servicios {E4}. Por eso se necesitan patrones como la saga, una secuencia de transacciones locales con compensaciones, en lugar del commit en dos fases {D2}."),
    ("¿Qué diferencia hay entre la topología broker y la topología mediator en una arquitectura orientada a eventos?",
     "Richards y Ford distinguen dos topologías {E6}:\n\n- Broker: no hay coordinador central. Los eventos se difunden por un intermediario de mensajes y cada procesador reacciona y publica nuevos eventos. Tiene alta escalabilidad y desacoplamiento, pero el manejo de errores y del flujo global es difícil.\n- Mediator: un mediador orquesta los pasos de un evento complejo. Da mejor control del flujo y de los errores, a cambio de más acoplamiento y un posible cuello de botella."),
    ("¿Qué diferencia hay entre notificación de eventos y transferencia de estado transportada por el evento?",
     "Fowler los distingue dentro de lo que suele llamarse \"event-driven\" {E6}:\n\n- Notificación de eventos: el evento solo avisa que algo cambió y el consumidor consulta los detalles al productor.\n- Transferencia de estado transportada por el evento (event-carried state transfer): el evento lleva los datos necesarios y el consumidor no tiene que consultar.\n\nLa segunda reduce las llamadas de vuelta al productor, a cambio de eventos más grandes y de que el consumidor mantenga una copia de los datos."),
    ("¿Qué es event sourcing?",
     "Event sourcing es un patrón en el que el estado de una entidad no se guarda directamente, sino que se reconstruye a partir del registro completo de los eventos que le ocurrieron {E6}. Fowler lo incluye entre los patrones que suelen confundirse bajo el nombre \"event-driven\" {E6}.\n\nSe combina con frecuencia con CQRS: el modelo de escritura registra eventos y el de lectura mantiene proyecciones que se actualizan a partir de ellos {D1}."),
    ("¿Por qué los consumidores de eventos deben ser idempotentes?",
     "En una arquitectura orientada a eventos hay que manejar mensajes duplicados, por eso se necesitan consumidores idempotentes {E6}. Un consumidor es idempotente si procesar el mismo evento dos veces deja el mismo resultado que procesarlo una vez.\n\nEs una de las desventajas del estilo, junto con la consistencia eventual, la dificultad para depurar flujos y el orden de los eventos {E6}. En el ADR-D02 de PedidosUni, cada comando lleva un identificador de idempotencia para no generar cobros duplicados {R2_3}."),
    ("¿Qué es CQRS y de qué principio deriva?",
     "CQRS (Command Query Responsibility Segregation) consiste en usar un modelo para actualizar la información (comandos) distinto del modelo para leerla (consultas) {D1}.\n\nDeriva del principio CQS de Bertrand Meyer, que separa los métodos que cambian el estado de los que lo consultan, pero lo lleva al nivel de los modelos y, opcionalmente, de los almacenes de datos {D1}:\n- El lado de escritura aplica las reglas de negocio y valida invariantes.\n- El lado de lectura mantiene proyecciones optimizadas que se actualizan a partir de eventos."),
    ("¿Qué es una saga y por qué se usa en lugar del commit en dos fases?",
     "Una saga es una secuencia de transacciones locales: cada una actualiza datos de un solo servicio y publica un evento o mensaje que dispara la siguiente {D2}. Si un paso falla, se ejecutan transacciones compensatorias que deshacen los pasos anteriores {D2}.\n\nSe usa porque en microservicios cada servicio tiene su propia base de datos y el commit en dos fases (2PC) reduce la disponibilidad y bloquea recursos {D2}. El concepto lo propusieron Garcia-Molina y Salem en 1987."),
    ("¿Qué es una transacción compensatoria en una saga?",
     "Es la operación que deshace semánticamente un paso ya completado de la saga cuando un paso posterior falla {D2}. No es un rollback de base de datos, sino una nueva acción de negocio: reembolsar un pago o liberar el inventario reservado {D2}.\n\nEn PedidosUni, si la cocina rechaza la orden, el orquestador ejecuta las compensaciones en orden inverso (cancelar la orden en cocina y solicitar el reembolso) y marca el pedido como CANCELADO {R2_3}."),
    ("¿Cómo se maneja la falta de aislamiento en una saga?",
     "A diferencia de una transacción ACID, una saga no tiene aislamiento: otros procesos pueden ver sus estados intermedios {D2}. Se aplican contramedidas como {D2}:\n\n- Bloqueos semánticos: estados como PENDIENTE que indican que el proceso no ha terminado.\n- Versionado.\n- Relecturas de los datos.\n\nEn PedidosUni, el estado PENDIENTE actúa como bloqueo semántico para que el usuario no vea su pedido como confirmado antes de tiempo {R2_3}."),
    ("¿Cuál es la diferencia entre una saga por coreografía y una por orquestación?",
     "La diferencia es quién coordina el flujo {D3}:\n\n- Coreografía: no hay coordinador central. Cada servicio escucha eventos y decide qué hacer. Es simple y con bajo acoplamiento para pocos pasos, pero el flujo queda disperso y hay riesgo de dependencias cíclicas.\n- Orquestación: un orquestador envía comandos a cada participante y mantiene el estado de la saga como máquina de estados. Facilita entender, probar y monitorear.\n\nRichardson recomienda la orquestación para sagas no triviales {D3}."),
    ("¿Cuáles son los estados de un circuit breaker?",
     "El circuit breaker funciona como una máquina de tres estados {D4}:\n\n- Cerrado: las llamadas pasan y se cuentan las fallas. Si superan un umbral, el circuito se abre.\n- Abierto: las llamadas fallan de inmediato sin invocar a la dependencia (fail fast), con un error o una respuesta alternativa. Tras un tiempo de espera pasa a semiabierto.\n- Semiabierto: se permiten pocas llamadas de prueba. Si tienen éxito, se cierra; si fallan, vuelve a abrirse.\n\nAsí se evitan las fallas en cascada {D4}."),
    ("¿Por qué un circuit breaker debe combinarse con timeouts?",
     "Porque una llamada remota sin tiempo límite puede bloquearse indefinidamente y el circuit breaker nunca llegaría a contar esa falla {D4}.\n\nEn PedidosUni ocurrió así: sin timeout, la pasarela de pagos lenta bloqueó los hilos del servidor, agotó el pool de conexiones y tumbó también el catálogo {R3_2}. Por eso la decisión combinó un timeout de 3 segundos, reintentos limitados y un circuit breaker {R3_3}."),
    ("¿Qué buenas prácticas tiene el patrón Retry?",
     "El patrón Retry reintenta una operación que falló por una causa transitoria, como un error de red momentáneo {D5}. Buenas prácticas {D5}:\n\n- Reintentar solo errores transitorios y operaciones idempotentes.\n- Limitar el número de reintentos.\n- Usar espera exponencial (exponential backoff) con jitter, para no sincronizar a todos los clientes.\n- No reintentar cuando el circuit breaker está abierto.\n\nSin estas reglas, los reintentos pueden empeorar una sobrecarga {D5}."),
    ("¿Qué es una tormenta de reintentos?",
     "Es lo que ocurre cuando muchos clientes reintentan sin control contra un servicio que ya está sobrecargado: los reintentos multiplican la carga y empeoran la falla {D5}. Se evita limitando los reintentos y usando espera exponencial con jitter {D5}.\n\nEn PedidosUni se descartó usar solo reintentos por este motivo: ante una pasarela caída, multiplican la carga y prolongan el bloqueo {R3_4}. Por eso los reintentos deben combinarse con un circuit breaker que corte las llamadas mientras la dependencia está caída."),
    ("¿Qué responsabilidades puede asumir un API Gateway y qué riesgo tiene?",
     "Un API Gateway es un punto de entrada único que enruta las peticiones de los clientes a los servicios internos {D7}. Puede encargarse de responsabilidades transversales {D7}:\n\n- Autenticación.\n- Limitación de tasa.\n- Terminación TLS.\n- Agregación de respuestas y traducción de protocolos.\n\nSu riesgo es convertirse en un cuello de botella o en un punto único de falla si no se escala y se replica {D7}."),
    ("¿Cómo funciona la saga orquestada de PedidosUni?",
     "El orquestador vive en el módulo de Pedidos y lleva cada pedido como una máquina de estados: PENDIENTE, PAGADO, EN_PREPARACION, CONFIRMADO y CANCELADO {R2_3}. Los pasos son {R2_3}:\n\n- Crear el pedido en PENDIENTE.\n- Cobrar en la pasarela (compensación: reembolso).\n- Enviar la orden a cocina (compensación: cancelarla).\n- Marcar como CONFIRMADO.\n\nSi un paso falla, se compensan los anteriores en orden inverso y el pedido queda CANCELADO {R2_3}. Así el equipo de soporte puede consultar en qué paso está cada pedido."),
    ("¿Por qué PedidosUni descartó la saga por coreografía?",
     "La descartó por dos razones {R2_4}:\n\n- Los sistemas externos (la pasarela de pagos y la cocina) no publican eventos en un bus común.\n- El flujo quedaría disperso y sería difícil de rastrear para el equipo de soporte.\n\nEsto coincide con la desventaja general de la coreografía: el flujo global no está en un solo lugar y cuesta entenderlo y depurarlo {D3}. Con la orquestación, el estado de cada pedido es consultable {R2_5}."),
]

TRADEOFF = [
    ("¿Qué dice la primera ley de la arquitectura de software?",
     "Richards y Ford la formulan así: todo en arquitectura de software es un compromiso (trade-off) {T1}. Si un arquitecto cree haber encontrado algo que no implica un compromiso, probablemente aún no lo ha identificado {T1}.\n\nPor eso \"¿cuál es la mejor arquitectura?\" no tiene respuesta absoluta: depende de qué atributos de calidad se prioricen en el contexto del negocio. La tarea del arquitecto es hacer explícitos los compromisos, justificarlos y documentarlos, por ejemplo en ADRs {T1}."),
    ("¿Qué es el ATAM y qué resultados produce?",
     "El ATAM (Architecture Tradeoff Analysis Method) es un método del SEI de Carnegie Mellon para evaluar una arquitectura frente a sus objetivos de atributos de calidad, descubriendo riesgos y compromisos antes de que sea costoso cambiarla {T2}. No califica la arquitectura {T2}.\n\nSus resultados son {T2}:\n- Los enfoques arquitectónicos identificados.\n- Un árbol de utilidad con escenarios priorizados.\n- Riesgos, no riesgos, puntos de sensibilidad y puntos de compromiso.\n- Temas de riesgo que agrupan riesgos sistémicos."),
    ("¿Qué es un punto de sensibilidad en ATAM?",
     "Es una propiedad de uno o más componentes, o de sus relaciones, que es crítica para lograr una respuesta particular de un atributo de calidad {T3}.\n\nEjemplos {T3}:\n- La latencia de un servicio es sensible al número de saltos de red entre componentes.\n- La confidencialidad es sensible al nivel de cifrado.\n\nSi esa propiedad afecta a más de un atributo en direcciones opuestas, además es un punto de compromiso {T3}."),
    ("¿Qué diferencia hay entre un punto de sensibilidad y un punto de compromiso?",
     "Un punto de sensibilidad afecta de forma crítica a un atributo de calidad {T3}. Un punto de compromiso (tradeoff point) es una propiedad que es punto de sensibilidad para más de un atributo, en direcciones opuestas {T3}.\n\nEjemplo de compromiso: aumentar el nivel de cifrado mejora la seguridad pero empeora el rendimiento. Otro: más réplicas mejoran la disponibilidad pero aumentan el costo y la complejidad de mantener la consistencia {T3}."),
    ("¿Qué es un riesgo y qué es un no riesgo en ATAM?",
     "Son dos de las clasificaciones que produce el ATAM {T3}:\n\n- Riesgo: una decisión arquitectónica potencialmente problemática a la luz de los atributos de calidad.\n- No riesgo: una buena decisión que se apoya en supuestos que deben hacerse explícitos.\n\nLos riesgos relacionados se agrupan en temas de riesgo, que señalan problemas sistémicos de la arquitectura {T2}. Hacer explícitos los supuestos de los no riesgos importa: si un supuesto cambia, una buena decisión puede convertirse en un riesgo."),
    ("¿Cuáles son los pasos del ATAM?",
     "El ATAM tiene nueve pasos {T4}:\n\n- 1. Presentar el método.\n- 2. Presentar los impulsores de negocio.\n- 3. Presentar la arquitectura.\n- 4. Identificar los enfoques arquitectónicos.\n- 5. Generar el árbol de utilidad.\n- 6. Analizar los enfoques arquitectónicos.\n- 7. Generar y priorizar escenarios con todos los interesados.\n- 8. Volver a analizar los enfoques con los nuevos escenarios.\n- 9. Presentar los resultados.\n\nLos pasos 7 y 8 amplían el análisis con escenarios de todos los interesados y no solo del equipo de arquitectura {T4}."),
    ("¿Cómo se priorizan los escenarios en el árbol de utilidad del ATAM?",
     "El árbol de utilidad descompone la utilidad del sistema en atributos de calidad, luego en refinamientos y finalmente en escenarios concretos {T4}. Cada escenario recibe dos calificaciones (Alta, Media o Baja) {T4}:\n\n- Su importancia para el negocio.\n- La dificultad o el riesgo de lograrlo.\n\nLos escenarios calificados (A, A) reciben la mayor atención en el análisis, porque son a la vez críticos y difíciles {T4}."),
    ("¿Qué plantea el teorema CAP?",
     "El teorema CAP, planteado por Brewer en 2000 y demostrado por Gilbert y Lynch en 2002, dice que un sistema de datos distribuido no puede garantizar a la vez {T5}:\n\n- Consistencia: todas las lecturas ven la escritura más reciente.\n- Disponibilidad: toda petición a un nodo sano recibe respuesta.\n- Tolerancia a particiones: el sistema opera aunque se pierdan mensajes entre nodos.\n\nComo las particiones no se pueden descartar, la decisión práctica es qué sacrificar durante una partición: un sistema CP o un sistema AP {T5}."),
    ("¿Qué agrega PACELC al teorema CAP?",
     "Daniel Abadi propuso PACELC: si hay partición (P), se elige entre disponibilidad (A) y consistencia (C); en caso contrario (E), en operación normal, se elige entre latencia (L) y consistencia (C) {T6}.\n\nLo que agrega es que el compromiso entre latencia y consistencia existe siempre, no solo durante fallos {T6}. Por ejemplo, Cassandra o DynamoDB por defecto son PA/EL, mientras que las bases relacionales distribuidas con consistencia fuerte son PC/EC {T6}."),
    ("¿Por qué la consistencia fuerte aumenta la latencia entre regiones?",
     "Porque garantizar consistencia fuerte exige replicación síncrona o lecturas y escrituras por quórum: cada operación espera confirmaciones de otros nodos, lo que añade viajes de red {T6}. Entre regiones geográficas esos viajes son más largos, así que el costo en latencia crece {T6}.\n\nLa alternativa es la consistencia eventual con resolución de conflictos, aceptable cuando leer un dato algo desactualizado no causa daño de negocio {T7}."),
    ("¿Es aceptable la consistencia eventual para un contador de \"me gusta\"?",
     "Sí, es un caso típico en el que la consistencia eventual es aceptable: leer un contador de \"me gusta\" ligeramente desactualizado no causa daño de negocio {T7}. Así se evita el costo en latencia de la replicación síncrona y los quórums {T7}.\n\nLa decisión cambia con datos donde un valor incorrecto sí tiene costo de negocio. El criterio es comparar el costo de devolver un dato incorrecto con el costo de responder más lento o de no responder {T7}."),
    ("¿Qué compromiso implica aumentar el número de réplicas de un servicio?",
     "Aumentar las réplicas es un punto de compromiso típico {T3}:\n\n- Mejora la disponibilidad, porque hay más copias que pueden atender si una falla.\n- Aumenta el costo y la complejidad de mantener la consistencia entre réplicas.\n\nAdemás, cada nueve adicional de disponibilidad requiere más redundancia, monitoreo y personal, con un costo que crece de forma aproximadamente exponencial {S6}. Por eso el número de réplicas debe justificarse con la disponibilidad objetivo del negocio."),
    ("¿Qué compromiso hay al cifrar todas las comunicaciones internas?",
     "El nivel de cifrado es un ejemplo clásico de punto de compromiso: mejora la seguridad, en concreto la confidencialidad, pero empeora el rendimiento {T3}. Los atributos de calidad no se logran aislados; añadir cifrado aumenta la latencia {A1}.\n\nLa decisión debe partir de escenarios concretos: qué datos viajan, qué amenaza se mitiga y cuánta latencia adicional es aceptable para el negocio."),
    ("¿Qué compromiso hay entre seguridad y usabilidad?",
     "Medidas como la autenticación multifactor, las sesiones cortas y las validaciones estrictas reducen riesgos de seguridad, pero añaden fricción para el usuario {T7}.\n\nEs un compromiso que conviene hacer explícito: no todas las operaciones necesitan el mismo nivel de protección. Una práctica habitual es exigir más controles solo en las operaciones sensibles y mantener simples las de bajo riesgo. Por ejemplo, pedir un segundo factor al cambiar los datos de pago, pero no al consultar el catálogo."),
    ("¿Cómo se debería fijar la disponibilidad objetivo de un servicio?",
     "Debe derivarse del impacto de negocio de una interrupción, no fijarse arbitrariamente en el valor más alto posible {S6}. Factores a considerar {S6}:\n\n- Pérdidas por hora de caída.\n- Penalizaciones contractuales.\n- Daño a la reputación.\n\nEl motivo es el costo: cada nueve adicional requiere más redundancia, monitoreo, automatización y guardias, y crece de forma aproximadamente exponencial {S6}. El 100 % no es un objetivo correcto {S5}."),
    ("¿Qué compromiso gestiona el presupuesto de errores?",
     "El presupuesto de errores equilibra la velocidad de cambio con la estabilidad {S5}:\n\n- Mientras quede presupuesto, el equipo puede desplegar cambios y asumir riesgos.\n- Si se agota, se priorizan la estabilidad y la confiabilidad sobre las nuevas funcionalidades.\n\nCon un SLO de 99,9 %, el presupuesto es el 0,1 % del tiempo, unos 43 minutos en 30 días {S5}. Convierte una discusión subjetiva en una regla basada en datos."),
    ("¿Qué compromiso asume PedidosUni al usar una saga en lugar del commit en dos fases?",
     "PedidosUni acepta la consistencia eventual y la complejidad de diseñar compensaciones a cambio de no depender de transacciones distribuidas bloqueantes y de mantener la disponibilidad del flujo de pedidos {R2_5}.\n\nConsecuencias negativas que asume {R2_5}:\n- Estados intermedios visibles (PENDIENTE) que hay que comunicar al usuario.\n- Compensaciones que deben diseñarse y probarse para cada paso.\n- Reembolsos no instantáneos.\n- Un orquestador que debe persistir su estado.\n\nEl compromiso se justifica porque los participantes externos no soportan el commit en dos fases {R2_2}."),
    ("¿Qué compromiso asume PedidosUni al proteger la pasarela de pagos con un circuit breaker?",
     "Acepta rechazar temporalmente algunos pagos para proteger la disponibilidad global del sistema y evitar fallas en cascada {R3_5}.\n\n- Ganancia: si la pasarela falla, el catálogo y el resto de funcionalidades siguen disponibles, y se liberan hilos y conexiones rápidamente {R3_5}.\n- Costo: mientras el circuito está abierto no se pueden cobrar pedidos y algunos usuarios deben reintentar {R3_5}.\n\nEs aceptable porque un pago rechazado temporalmente afecta a pocos usuarios, mientras que una falla en cascada dejaría sin servicio a todos."),
    ("¿Por qué los umbrales de un circuit breaker son puntos de sensibilidad?",
     "Porque la respuesta del sistema depende críticamente de esos valores: un punto de sensibilidad es una propiedad crítica para lograr una respuesta de un atributo de calidad {T3}.\n\nEn PedidosUni, el 50 % de fallas, los 30 segundos de apertura y los 3 segundos de timeout son puntos de sensibilidad que deben calibrarse con datos reales {R3_5}. Si son muy sensibles, se rechazan pagos innecesariamente; si son muy laxos, vuelven las fallas en cascada."),
    ("¿Por qué PedidosUni no agregó una segunda pasarela de pagos en paralelo?",
     "Una segunda pasarela independiente elevaría la disponibilidad del pago de 99,5 % a aproximadamente 99,9975 %, pero duplicaría los costos de integración, la conciliación contable y los contratos {R3_4}. Por eso se pospuso hasta que el volumen de ventas lo justifique {R3_4}.\n\nEs un caso de disponibilidad frente a costo: la disponibilidad objetivo debe derivarse del impacto de negocio y no del máximo técnico posible {S6}."),
    ("¿Qué se gana y qué se pierde al adoptar una arquitectura orientada a eventos?",
     "Se gana {E6}:\n- Escalabilidad y desacoplamiento entre productores y consumidores.\n- Capacidad de reaccionar en tiempo real.\n- Extensibilidad: se agregan consumidores sin cambiar productores.\n\nSe pierde {E6}:\n- Consistencia inmediata: pasa a ser eventual.\n- Facilidad para depurar y probar flujos.\n- Simplicidad: hay que manejar mensajes duplicados y el orden de los eventos.\n\nConviene cuando el desacoplamiento y la escalabilidad pesan más que la necesidad de consistencia inmediata."),
    ("En una saga, ¿qué se gana y qué se pierde al elegir orquestación en lugar de coreografía?",
     "Con orquestación se gana {D3}:\n- La lógica del flujo centralizada y fácil de entender, probar y monitorear.\n- Ausencia de dependencias cíclicas entre servicios.\n\nSe pierde {D3}:\n- Parte del bajo acoplamiento de la coreografía.\n- Simplicidad: se concentra lógica en el orquestador, que no debe convertirse en un servicio con demasiada lógica de negocio.\n\nPara flujos de pocos pasos la coreografía puede bastar {D3}."),
    ("¿Cuándo los reintentos empeoran la disponibilidad en lugar de mejorarla?",
     "Cuando el fallo no es transitorio o el servicio ya está sobrecargado: los reintentos sin control multiplican la carga y provocan una tormenta de reintentos {D5}. También son riesgosos en operaciones no idempotentes, porque pueden duplicar efectos {D5}.\n\nLa mitigación es limitar los reintentos, usar espera exponencial con jitter y no reintentar mientras el circuit breaker está abierto {D5}. En otras palabras, un reintento solo ayuda si la falla es pasajera y la operación puede repetirse sin efectos duplicados."),
    ("¿Qué compromiso hay entre la redundancia activa y la pasiva?",
     "Es un compromiso entre tiempo de recuperación y consumo de recursos {A4}:\n\n- Redundancia activa (hot spare): todas las réplicas procesan en paralelo, así que el relevo es inmediato, pero consume recursos de todas las réplicas todo el tiempo.\n- Redundancia pasiva (warm spare): solo la primaria procesa y las secundarias reciben actualizaciones periódicas. Consume menos, pero la conmutación tarda más y puede perder el estado más reciente.\n\nEl repuesto en frío es aún más barato y más lento de recuperar {A4}."),
    ("¿Por qué el SLA suele ser menos estricto que el SLO interno?",
     "Para dejar un margen de seguridad {S4}. El SLA es un contrato con los usuarios con consecuencias, como reembolsos o créditos, si no se cumple; el SLO es el objetivo interno del equipo {S4}.\n\nSi el SLO es más exigente, el equipo detecta y corrige la degradación antes de incumplir el contrato. El compromiso es operar con objetivos internos más costosos para reducir el riesgo financiero y de reputación. Así, una alerta por incumplir el SLO interno llega antes de que se viole el contrato con los clientes."),
]

# ---------------------------------------------------------------------------
# Ejemplos de cálculo: (pregunta, operación, parámetros, frase de contexto)
# ---------------------------------------------------------------------------
CALCULATION = [
    ("Un servidor web de 99,9 % depende de una base de datos de 99,95 %. ¿Cuál es la disponibilidad del sistema?",
     "serie", {"availabilities": [0.999, 0.9995]}),
    ("Tengo CDN de 99,99 %, API de 99,9 %, caché de 99,95 % y base de datos de 99,9 % en serie. ¿Qué disponibilidad y downtime tengo?",
     "serie", {"availabilities": [0.9999, 0.999, 0.9995, 0.999]}),
    ("Un microservicio de 99,9 % llama de forma síncrona a tres servicios de 99,5 % cada uno. ¿Cuál es su disponibilidad efectiva?",
     "serie", {"availabilities": [0.999, 0.995, 0.995, 0.995]}),
    ("Balanceador de 99,99 %, aplicación de 99,9 %, base de datos de 99,95 % y pasarela de pagos de 99,5 % en serie: ¿qué disponibilidad tiene el flujo de pago?",
     "serie", {"availabilities": [0.9999, 0.999, 0.9995, 0.995]}),
    ("Si el DNS tiene 99,99 % y la aplicación 99,7 %, ¿qué disponibilidad ve el usuario?",
     "serie", {"availabilities": [0.9999, 0.997]}),
    ("Una petición atraviesa cinco componentes de 99,9 % cada uno. ¿Qué disponibilidad tiene la ruta completa?",
     "serie", {"availabilities": [0.999] * 5}),
    ("Un proceso de facturación usa una cola de 99,9 %, un worker de 99,5 % y un almacenamiento de 99,99 %. ¿Cuál es la disponibilidad y el downtime anual?",
     "serie", {"availabilities": [0.999, 0.995, 0.9999]}),
    ("¿Qué disponibilidad tienen dos servidores de 99 % en paralelo?",
     "paralelo", {"availabilities": [0.99, 0.99]}),
    ("Tengo tres instancias de 95 % detrás de un balanceador; basta con que una funcione. ¿Qué disponibilidad logro?",
     "paralelo", {"availabilities": [0.95, 0.95, 0.95]}),
    ("Despliego la aplicación en dos regiones de 99,9 % cada una en activo-activo. ¿Qué disponibilidad combinada obtengo?",
     "paralelo", {"availabilities": [0.999, 0.999]}),
    ("Una base de datos primaria de 99,5 % tiene un standby de 99 % que puede asumir la carga. ¿Cuál es la disponibilidad del par?",
     "paralelo", {"availabilities": [0.995, 0.99]}),
    ("La oficina tiene dos proveedores de Internet, uno de 99,5 % y otro de 99,7 %. ¿Qué disponibilidad de conexión tiene?",
     "paralelo", {"availabilities": [0.995, 0.997]}),
    ("Cuatro réplicas de 90 % en paralelo, ¿qué disponibilidad dan?",
     "paralelo", {"availabilities": [0.9, 0.9, 0.9, 0.9]}),
    ("Un clúster de 3 nodos de 99 % necesita que al menos 2 estén activos. ¿Qué disponibilidad tiene?",
     "k_de_n", {"k": 2, "n": 3, "availability": 0.99}),
    ("Con 3 réplicas de 95 % y quórum de 2, ¿cuál es la disponibilidad del sistema?",
     "k_de_n", {"k": 2, "n": 3, "availability": 0.95}),
    ("Un almacenamiento distribuido tiene 4 nodos de 99 % y necesita 3 activos para operar. ¿Qué disponibilidad tiene?",
     "k_de_n", {"k": 3, "n": 4, "availability": 0.99}),
    ("Un sistema de 6 servidores de 97 % funciona si al menos 4 están activos. ¿Cuál es su disponibilidad?",
     "k_de_n", {"k": 4, "n": 6, "availability": 0.97}),
    # Antes era "clúster de consenso de 7 nodos por mayoría": el chequeo de fuga de
    # eval/compare_fewshot.py lo marcó (Jaccard 0.50) como reformulación de CMP-10.
    ("Para soportar la carga pico necesito 4 servidores web activos y tengo 7 instancias de 95 %. ¿Qué disponibilidad de capacidad logro?",
     "k_de_n", {"k": 4, "n": 7, "availability": 0.95}),
    ("Si los 3 de 3 componentes de 99,9 % deben funcionar, ¿qué disponibilidad da la fórmula k-de-n?",
     "k_de_n", {"k": 3, "n": 3, "availability": 0.999}),
    ("¿Cuánto downtime anual permite una disponibilidad de 99,9 %?",
     "downtime", {"availability": 0.999}),
    ("¿Cuántas horas al año puede estar caído un servicio con 99,95 %?",
     "downtime", {"availability": 0.9995}),
    ("¿Cuánto tiempo de inactividad al año implica un SLA de cuatro nueves?",
     "downtime", {"nines": 4}),
    ("¿Cuántos minutos de caída al año permiten cinco nueves?",
     "downtime", {"nines": 5}),
    ("Mi proveedor ofrece un SLA de 99,5 %. ¿Cuánto downtime anual debo esperar?",
     "downtime", {"availability": 0.995}),
    ("¿Qué downtime anual corresponde a dos nueves?",
     "downtime", {"nines": 2}),
]


def _fmt(value: float) -> str:
    """Formatea un número como lo devuelve la herramienta (sin ceros sobrantes)."""
    return f"{value:g}" if abs(value) >= 1e-4 else f"{value:.6f}"


def calculation_answer(operation: str, params: dict) -> str:
    """Redacta la respuesta modelo a partir del resultado EXACTO de la calculadora."""
    out = execute(operation, params).output
    # Se usan los valores tal como los devuelve la herramienta (sin redondeo adicional).
    availability, pct = out["availability"], f"{out['availability_percent']} %"
    hours, minutes = out["downtime_hours_per_year"], out["downtime_minutes_per_year"]
    if operation == "serie":
        values = " × ".join(_fmt(a) for a in params["availabilities"])
        intro = (f"En serie el sistema funciona solo si todos los componentes funcionan, así que se "
                 f"multiplican las disponibilidades: A = {values} = {availability}.")
        meaning = ("La disponibilidad en serie siempre queda por debajo del componente más débil; para mejorarla "
                   "conviene eliminar dependencias síncronas innecesarias o hacer redundante el componente más débil.")
    elif operation == "paralelo":
        values = " × ".join(f"(1 − {_fmt(a)})" for a in params["availabilities"])
        intro = (f"En paralelo el sistema falla solo si todas las réplicas fallan: "
                 f"A = 1 − {values} = {availability}.")
        meaning = ("La redundancia en paralelo supera a la mejor réplica individual; para que se cumpla, la conmutación "
                   "o el balanceo entre réplicas también debe ser confiable.")
    elif operation == "k_de_n":
        k, n, a = params["k"], params["n"], params["availability"]
        intro = (f"Con redundancia {k}-de-{n} y componentes idénticos de {_fmt(a)}, se usa la binomial: "
                 f"A = Σ de i={k} a {n} de C({n}, i) · {_fmt(a)}^i · (1 − {_fmt(a)})^({n} − i) = {availability}.")
        meaning = ("Con k = n el resultado equivale a la serie." if k == n
                   else f"El sistema tolera la caída de hasta {n - k} componente(s) sin dejar de operar, "
                   "por eso la redundancia k-de-n es la base de los clústeres con quórum.")
    else:
        source = (f"{params['nines']} nueves equivalen a A = 1 − 10^(−{params['nines']}) = {availability}. "
                  if "nines" in params else
                  f"Con una disponibilidad de {availability}, el tiempo restante del año es el downtime esperado. ")
        intro = f"{source}El downtime anual es (1 − A) × 8760 horas."
        meaning = "Cada nueve adicional divide el downtime permitido entre 10."
    assumption = ("Supuesto del cálculo: año de 365 días (8760 horas); el resultado no distingue entre "
                  "caídas planificadas y no planificadas, así que un SLA real debe aclarar si excluye "
                  "las ventanas de mantenimiento." if operation == "downtime" else
                  "Supuesto del cálculo: los fallos de los componentes son independientes. Si comparten "
                  "infraestructura (misma zona, red o fuente de energía), la disponibilidad real será "
                  "menor que la calculada.")
    return (f"{intro}\n\n- Disponibilidad: {availability} ({pct}).\n"
            f"- Downtime anual esperado: {hours} horas ({minutes} minutos).\n\n"
            f"{meaning}\n\n{assumption}\n\nFuentes: herramienta de cálculo src/calculator.py")


_CITATION = re.compile(r"\[Fuente: [^\]]+\]")


def _dedupe_citations(body: str) -> str:
    """
    Deja UNA sola aparición de cada cita por párrafo (la última), como exige la
    regla 2 del generador ("agrupa las citas por párrafo o viñeta"). Los ejemplos
    enseñan el estilo: si repitieran la cita en cada oración, el modelo la repetiría.
    """
    paragraphs = []
    for paragraph in body.split("\n\n"):
        citations = [m.group(0) for m in _CITATION.finditer(paragraph)]
        for citation in set(citations):
            for _ in range(citations.count(citation) - 1):
                index = paragraph.find(citation)
                start = index - 1 if index > 0 and paragraph[index - 1] == " " else index
                paragraph = paragraph[:start] + paragraph[index + len(citation):]
        paragraphs.append(paragraph)
    return "\n\n".join(paragraphs)


def build() -> list[dict]:
    """Construye la lista completa de 100 ejemplos con citas exactas."""
    sections, _ = load_corpus(ROOT / "data" / "corpus")
    # Solo secciones "##" (número entero): los marcadores {A4} no apuntan a subsecciones "###".
    labels = {(s.source, int(m.group(1))): s.page for s in sections
              if (m := re.match(r"Sección (\d+):", s.page))}

    def render(answer: str) -> str:
        used: list[str] = []

        def replace(match: re.Match) -> str:
            key = match.group(1)
            doc_key, number = (key.split("_") if key.startswith("R") else (key[0], key[1]))
            source = DOCS[doc_key]
            label = labels[(source, int(number))]  # KeyError si la sección no existe.
            if source not in used:
                used.append(source)
            return f"[Fuente: {source}, {label}]"

        body = _MARKER.sub(replace, answer)
        return f"{_dedupe_citations(body)}\n\nFuentes: {', '.join(used)}"

    bank = []
    for prefix, category, items in (("CON", "conceptual", CONCEPTUAL), ("PAT", "patron", PATTERN),
                                    ("TRA", "tradeoff", TRADEOFF)):
        for i, (question, answer) in enumerate(items, start=1):
            bank.append({"id": f"{prefix}-{i:03d}", "category": category,
                         "question": question, "answer": render(answer)})
    for i, (question, operation, params) in enumerate(CALCULATION, start=1):
        bank.append({"id": f"CAL-{i:03d}", "category": "calculo", "question": question,
                     "answer": calculation_answer(operation, params),
                     "tool_call": {"operation": operation, "params": params}})
    return bank


if __name__ == "__main__":
    examples = build()
    counts: dict[str, int] = {}
    for e in examples:
        counts[e["category"]] = counts.get(e["category"], 0) + 1
    assert all(c == 25 for c in counts.values()) and len(counts) == 4, counts
    out = ROOT / "data" / "examples.json"
    out.write_text(json.dumps(examples, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(examples)} ejemplos escritos en {out.relative_to(ROOT)}: {counts}")
