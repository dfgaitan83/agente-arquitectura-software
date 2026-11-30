# Compendio de estándares y diseño arquitectónico: glosario del temario

> Documento de síntesis elaborado para este proyecto. Es un glosario de repaso: cada término tiene una definición breve y la referencia al documento del corpus que lo desarrolla. Fuentes: las mismas de los documentos referidos (ver `FUENTES.md`), más CISA (2023) *Modelo de madurez de confianza cero v2.0* [42] y el artículo "Norma ISO/IEC 25000", Revista TIA (2015) [43].

## 1. Glosario: fundamentos y normas de arquitectura

Arquitectura de software: conjunto de estructuras necesarias para razonar sobre un sistema, formadas por elementos, sus relaciones y sus propiedades (Bass, Clements y Kazman). Detalle en `fundamentos_arquitectura_ieee.md` §1.
Arquitecto de software: rol que toma y documenta decisiones de arquitectura, analiza la arquitectura de forma continua, equilibra atributos de calidad y alinea la técnica con el negocio. Detalle en `fundamentos_arquitectura_ieee.md` §2.
IEEE 1471-2000: primera práctica recomendada para describir arquitecturas de sistemas intensivos en software; evolucionó a ISO/IEC/IEEE 42010.
ISO/IEC/IEEE 42010: norma que define qué debe contener una descripción de arquitectura: interesados, preocupaciones, puntos de vista, vistas, tipos de modelo, correspondencias y justificación. Ediciones 2011 y 2022.
Interesado (stakeholder): persona, equipo u organización con intereses en el sistema, como usuarios, clientes, desarrolladores, operadores o reguladores.
Preocupación (concern): interés de un interesado sobre el sistema, por ejemplo costo, rendimiento o seguridad.
Punto de vista (viewpoint): plantilla con las convenciones para construir y usar vistas que atienden ciertas preocupaciones.
Vista (view): representación concreta de la arquitectura de un sistema desde la perspectiva de un punto de vista.
Requerimiento funcional: lo que el sistema debe hacer. Requerimiento no funcional: qué tan bien debe hacerlo o bajo qué restricciones (atributos de calidad y restricciones).
ASR (requerimiento arquitectónicamente significativo): requerimiento que tiene un efecto profundo en la arquitectura; si no existiera, la arquitectura sería distinta.
Matriz ASR: tabla que registra cada ASR con su atributo de calidad, interesado, impacto en la arquitectura, valor de negocio y dificultad técnica, para priorizarlos.

## 2. Glosario: vistas y documentación

Modelo 4+1 (Kruchten, 1995): vista lógica (funcionalidad), vista de procesos (concurrencia y comunicación), vista de desarrollo (organización del código), vista física (despliegue en hardware) y escenarios que las integran. Detalle en `vistas_4mas1_y_c4.md`.
Modelo C4 (Simon Brown): cuatro niveles de zoom: contexto del sistema, contenedores, componentes y código.
ADR (Architecture Decision Record): documento breve que registra una decisión arquitectónicamente significativa. Secciones: título, estado, contexto, decisión, consecuencias y, en plantillas como MADR, alternativas consideradas. Detalle en `calidad_iso25010_utility_tree.md` §6.
Estado de un ADR: propuesto, aceptado, rechazado, obsoleto o sustituido. Un ADR aceptado no se edita: se reemplaza por otro que lo sustituye.

## 3. Glosario: calidad, escenarios y evaluación

ISO/IEC 25000 (SQuaRE): familia de normas para requisitos y evaluación de la calidad del software. Divisiones: 2500n gestión de la calidad, 2501n modelo de calidad, 2502n medición, 2503n requisitos de calidad y 2504n evaluación.
ISO/IEC 25010: modelo de calidad del producto. La edición 2011 define 8 características: adecuación funcional, eficiencia de desempeño, compatibilidad, usabilidad, fiabilidad, seguridad, mantenibilidad y portabilidad, con 31 subcaracterísticas. La edición 2023 las reorganiza en 9 (añade protección y renombra usabilidad y portabilidad). Detalle en `calidad_iso25010_utility_tree.md` §1 y §2.
Atributo de calidad: propiedad medible que indica qué tan bien el sistema satisface a sus interesados (disponibilidad, rendimiento, modificabilidad, seguridad, usabilidad, etc.).
Escenario de calidad: requisito de calidad verificable con seis partes: fuente del estímulo, estímulo, artefacto, entorno, respuesta y medida de la respuesta.
Táctica arquitectónica: decisión de diseño que influye en la respuesta de un atributo de calidad, como heartbeat, redundancia activa, caché o cifrado.
Árbol de utilidad (Utility Tree): jerarquía de 4 niveles: raíz "Utilidad", atributos de calidad, refinamientos y escenarios concretos. Cada escenario se prioriza con la tupla [Importancia, Dificultad] en valores Alta, Media o Baja.
Matriz de impacto y esfuerzo: priorización en cuatro cuadrantes: victorias rápidas (alto impacto, bajo esfuerzo), proyectos mayores (alto impacto, alto esfuerzo), tareas de relleno (bajo impacto, bajo esfuerzo) y tareas ingratas (bajo impacto, alto esfuerzo).
ATAM: método del SEI para evaluar una arquitectura frente a sus atributos de calidad. Produce riesgos, no riesgos, puntos de sensibilidad y puntos de compromiso. Detalle en `tradeoffs_y_atam.md`.
Punto de sensibilidad: propiedad crítica para lograr la respuesta de un atributo de calidad. Punto de compromiso: propiedad que afecta a varios atributos en direcciones opuestas.

## 4. Glosario: estilos y patrones arquitectónicos

Capas (Layered): componentes organizados en capas horizontales (presentación, negocio, persistencia). Cada capa usa los servicios de la inferior.
Tuberías y filtros (Pipes and Filters): filtros independientes que transforman datos, conectados por tuberías que transportan el flujo. Ejemplos: comandos Unix, compiladores y ETL.
MVC (Modelo-Vista-Controlador): separa datos y lógica (modelo), presentación (vista) y manejo de entradas del usuario (controlador). Variantes: MVP y MVVM.
Arquitectura orientada a eventos (EDA): componentes que se comunican de forma asíncrona produciendo y consumiendo eventos mediante un broker. Topologías broker y mediator.
Arquitectura Limpia (Clean Architecture): círculos concéntricos (entidades, casos de uso, adaptadores de interfaz, frameworks). Su regla de dependencia dice que las dependencias apuntan solo hacia adentro.
Arquitectura Hexagonal (Puertos y Adaptadores): el núcleo de la aplicación se comunica con el exterior por puertos (interfaces) implementados por adaptadores primarios (de entrada) y secundarios (de salida).
CQRS: modelos separados para escribir (comandos) y para leer (consultas).
Circuit Breaker: corta las llamadas a una dependencia que falla. Estados cerrado, abierto y semiabierto.
Retry con espera exponencial y jitter, Bulkhead (aislar recursos), API Gateway (punto de entrada único) y Strangler Fig (migración gradual de un sistema heredado). Detalle en `patrones_sistemas_distribuidos.md`.

## 5. Glosario: monolitos, microservicios y DDD

Monolito tradicional: aplicación desplegada como una sola unidad con base de datos compartida. Sin modularidad, corre el riesgo de convertirse en una gran bola de barro.
Monolito modular: una sola unidad desplegable organizada en módulos por dominio, con límites explícitos y datos propios por módulo.
Microservicios: servicios pequeños y autónomos, desplegables de forma independiente, dueños de sus datos y comunicados por mecanismos ligeros.
DDD (Domain-Driven Design): diseño guiado por un modelo del dominio construido con los expertos del negocio.
Lenguaje ubicuo: vocabulario compartido entre negocio y desarrollo, usado también en el código.
Contexto delimitado (Bounded Context): límite dentro del cual un modelo y su lenguaje son consistentes; es un criterio para definir microservicios.
Entidad: objeto definido por su identidad. Objeto de valor: objeto inmutable definido solo por sus atributos. Agregado: grupo de entidades y objetos de valor con una raíz, que se trata como unidad de consistencia.
Mapa de contextos: relaciones entre contextos delimitados (kernel compartido, cliente/proveedor, conformista, capa anticorrupción, servicio de host abierto). Detalle en `principios_solid_y_ddd.md` y `monolitos_microservicios_ddd.md`.

## 6. Glosario: comunicación, datos y transacciones

Comunicación síncrona: el cliente espera la respuesta (REST, GraphQL, gRPC); acopla temporalmente a los servicios. Comunicación asíncrona: mensajes o eventos por un broker; desacopla, pero introduce consistencia eventual.
REST: estilo de Roy Fielding (2000) con restricciones cliente-servidor, sin estado, cacheable, interfaz uniforme y sistema en capas.
GraphQL: lenguaje de consulta con un único endpoint, en el que el cliente pide exactamente los campos que necesita.
gRPC: llamadas remotas sobre HTTP/2 con Protocol Buffers; contratos .proto y streaming bidireccional, para comunicación interna de baja latencia.
ACID: atomicidad, consistencia, aislamiento y durabilidad. BASE: Basically Available, Soft state, Eventual consistency.
Teorema CAP: durante una partición de red, un sistema distribuido elige entre consistencia y disponibilidad. PACELC: sin partición, elige entre latencia y consistencia.
Saga: transacción de negocio distribuida como secuencia de transacciones locales con compensaciones. Coreografía (sin coordinador, por eventos) frente a orquestación (un orquestador central envía comandos).

## 7. Glosario: disponibilidad y operación

Disponibilidad: A = MTBF / (MTBF + MTTR). En serie, A = A1 × A2 × … × An. En paralelo, A = 1 − (1 − A1) × … × (1 − An). En redundancia k-de-n se usa la distribución binomial.
Los "nueves" y el downtime anual: 99 % equivale a 87,6 horas, 99,9 % a 8,76 horas, 99,99 % a 52,56 minutos y 99,999 % a 5,26 minutos.
SLI, SLO y SLA: indicador medido, objetivo interno y contrato con consecuencias. Presupuesto de errores: indisponibilidad aceptable que deja un SLO. Detalle en `disponibilidad_y_slas.md`.

## 8. Glosario: seguridad Zero Trust y arquitecturas de IA

Zero Trust: modelo de seguridad que nunca confía por la ubicación en la red y siempre verifica. Principios: verificar explícitamente, mínimo privilegio y asumir la brecha (NIST SP 800-207).
Componentes lógicos de Zero Trust según NIST: Policy Engine (decide), Policy Administrator (ejecuta la decisión) y Policy Enforcement Point (aplica y monitorea la conexión).
Modelo de madurez de confianza cero de CISA (v2.0, 2023): organiza la adopción de Zero Trust en cinco pilares (identidad, dispositivos, redes, aplicaciones y cargas de trabajo, y datos) y tres capacidades transversales (visibilidad y análisis, automatización y organización (orquestación), y gobernanza), con cuatro etapas de madurez: tradicional, inicial, avanzada y óptima. Detalle en el PDF `01_cisa_modelo_madurez_confianza_cero_v2_es.pdf`.
RAG (Retrieval-Augmented Generation): recuperar fragmentos de una base de conocimiento e inyectarlos en el prompt del modelo; permite actualizar conocimiento y citar fuentes.
Fine-tuning: ajustar los pesos del modelo con datos del dominio; enseña formato, estilo o tareas, pero no cita fuentes y actualizarlo exige reentrenar. LoRA es una técnica de ajuste eficiente.
Few-shot: incluir ejemplos resueltos en el prompt para guiar formato y estilo, sin cambiar los pesos. Detalle en `seguridad_zerotrust_ia_rag.md`.
