# Fundamentos de Arquitectura de Software: definición, rol del arquitecto, ISO/IEC/IEEE 42010 y ASR

> Documento de síntesis elaborado para este proyecto. Fuentes base: ISO/IEC/IEEE 42010:2011 *Systems and software engineering — Architecture description* (sucesora de IEEE Std 1471-2000); Bass, Clements y Kazman (2021), capítulos 1, 2 y 19; Richards y Ford (2020), capítulo 1. Ver `FUENTES.md` [1], [9], [25] y [26].

## 1. Qué es la Arquitectura de Software

### Definición de Bass, Clements y Kazman
La arquitectura de software de un sistema es el conjunto de estructuras necesarias para razonar sobre el sistema, compuestas por elementos de software, las relaciones entre ellos y las propiedades de ambos. La definición enfatiza que la arquitectura es una abstracción: omite detalles internos de los elementos que no afectan a cómo se usan, se relacionan o interactúan con otros elementos.

### Definición de ISO/IEC/IEEE 42010
La norma define la arquitectura como los conceptos o propiedades fundamentales de un sistema en su entorno, materializados en sus elementos, sus relaciones y los principios de su diseño y evolución. Distingue entre la arquitectura (una propiedad del sistema, exista o no documentación) y la descripción de arquitectura (el artefacto que la documenta).

### Por qué importa la arquitectura
La arquitectura determina en gran medida los atributos de calidad del sistema (rendimiento, disponibilidad, modificabilidad, seguridad), concentra las decisiones más costosas de revertir, sirve como vehículo de comunicación entre interesados, define la estructura del trabajo de los equipos y permite estimar costos y riesgos tempranamente. Por eso se dice que las decisiones de arquitectura son las decisiones difíciles de cambiar.

## 2. El rol del arquitecto de software

### Expectativas del arquitecto según Richards y Ford
Richards y Ford enumeran ocho expectativas para un arquitecto: tomar decisiones de arquitectura, analizar continuamente la arquitectura, mantenerse actualizado en tendencias, asegurar el cumplimiento de las decisiones, tener exposición y experiencia diversas en tecnologías, conocer el dominio de negocio, poseer habilidades interpersonales y entender y navegar la política de la organización.

### Responsabilidades prácticas
El arquitecto traduce objetivos de negocio en requisitos de atributos de calidad, identifica los requisitos arquitectónicamente significativos, elige estilos, patrones y tácticas, documenta las decisiones y su justificación (por ejemplo con ADRs), evalúa la arquitectura frente a escenarios (por ejemplo con ATAM) y vigila que la implementación no se desvíe de la arquitectura acordada. Su trabajo es gestionar compromisos (trade-offs), no buscar soluciones perfectas.

## 3. IEEE 1471 e ISO/IEC/IEEE 42010

### De IEEE 1471 a ISO/IEC/IEEE 42010
IEEE Std 1471-2000 (*Recommended Practice for Architectural Description of Software-Intensive Systems*) fue el primer estándar ampliamente adoptado sobre cómo describir arquitecturas. En 2007 se adoptó como ISO/IEC 42010 y en 2011 se publicó la revisión conjunta ISO/IEC/IEEE 42010:2011, que precisó sus conceptos. En 2022 se publicó una nueva edición que generaliza el alcance a cualquier entidad de interés. La norma no prescribe un método ni una notación: define qué debe contener una buena descripción de arquitectura.

### Conceptos centrales del modelo conceptual
Interesado (stakeholder): individuo, equipo u organización con intereses en el sistema. Preocupación (concern): interés de un interesado respecto al sistema, por ejemplo rendimiento, costo o seguridad. Descripción de arquitectura: artefacto que expresa la arquitectura. Punto de vista (viewpoint): convenciones para construir, interpretar y usar vistas que atienden un conjunto de preocupaciones. Vista (view): producto que expresa la arquitectura desde la perspectiva de esas preocupaciones. Tipo de modelo (model kind): convenciones de un tipo de modelo. Correspondencias: relaciones entre elementos de distintas vistas. Justificación (rationale): explicación de las decisiones tomadas.

### Diferencia entre vista y punto de vista
El punto de vista es la plantilla o el patrón: define a qué interesados y preocupaciones atiende y qué notaciones y técnicas usa. La vista es la instancia concreta para un sistema particular, construida siguiendo ese punto de vista. Analogía: un punto de vista es como el tipo de plano "instalaciones eléctricas" y la vista es el plano eléctrico de un edificio específico. Los modelos 4+1 de Kruchten y C4 de Brown pueden entenderse como conjuntos de puntos de vista.

## 4. Stakeholders o interesados

### Quiénes son los interesados
Son todas las partes cuyas preocupaciones debe atender la arquitectura: usuarios finales, clientes que pagan, gerentes de proyecto, desarrolladores, probadores, operadores e ingenieros de infraestructura, equipos de seguridad, mantenedores, entes reguladores y sistemas o equipos que se integran con el sistema.

### Por qué la arquitectura depende de ellos
Cada interesado tiene preocupaciones distintas y a veces contradictorias: el cliente prioriza costo y plazo, el operador la facilidad de despliegue y monitoreo, el equipo de seguridad la protección de datos. La arquitectura es el lugar donde esas preocupaciones se equilibran explícitamente, y por eso la norma exige identificar interesados y preocupaciones antes de elegir vistas.

## 5. Requerimientos funcionales y no funcionales

### Requerimientos funcionales
Describen lo que el sistema debe hacer: sus funciones, servicios y comportamiento ante entradas concretas. Ejemplo: "el sistema permite al estudiante pagar un pedido con tarjeta". Por sí solos, los requerimientos funcionales rara vez determinan la arquitectura: casi cualquier estructura puede implementar una función.

### Requerimientos no funcionales y atributos de calidad
Describen qué tan bien debe hacerlo el sistema o bajo qué condiciones: atributos de calidad (disponibilidad, rendimiento, seguridad, modificabilidad, usabilidad) y también restricciones. Ejemplo: "el pago responde en menos de 2 segundos para el 95 % de las peticiones". Son los que más moldean la arquitectura, y deben expresarse de forma medible mediante escenarios de calidad.

### Restricciones
Son decisiones de diseño ya tomadas que el arquitecto no puede cambiar: tecnologías impuestas, presupuesto, plazos, normativas, integraciones obligatorias o la experiencia del equipo. Se tratan como requisitos no negociables y reducen el espacio de soluciones posibles.

## 6. Requerimientos Arquitectónicamente Significativos (ASR)

### Qué es un ASR
Un requerimiento arquitectónicamente significativo (Architecturally Significant Requirement, ASR) es aquel que tiene un efecto profundo en la arquitectura: si no existiera, la arquitectura probablemente sería muy distinta. Suelen ser requisitos de atributos de calidad exigentes, restricciones fuertes o funcionalidades con alto impacto técnico. Bass, Clements y Kazman dedican el capítulo 19 a cómo identificarlos.

### Fuentes para descubrir ASR
Documentos de requisitos (aunque suelen omitir o expresar vagamente los atributos de calidad), entrevistas y talleres con interesados (por ejemplo el Quality Attribute Workshop del SEI), los objetivos de negocio del sistema y el árbol de utilidad, que organiza los escenarios por atributo de calidad y los prioriza.

### Matriz ASR
La matriz ASR es una práctica común para registrar y priorizar los ASR en una tabla. Columnas típicas: identificador, requerimiento o escenario, atributo de calidad afectado, interesado que lo origina, impacto en la arquitectura (qué decisiones condiciona), valor para el negocio (Alto, Medio, Bajo) y riesgo o dificultad técnica (Alto, Medio, Bajo). Los ASR con valor alto y dificultad alta son los que deben atacarse primero en el diseño y en la evaluación, de forma análoga a los escenarios (A, A) del árbol de utilidad.

### Ejemplo de fila de una matriz ASR
ASR-01 · Escenario: "ante la caída de la pasarela de pagos, el catálogo sigue disponible" · Atributo: disponibilidad · Interesado: operaciones y negocio · Impacto: exige aislar la integración de pagos (timeouts, circuit breaker, bulkhead) · Valor: Alto · Dificultad: Media. Esta fila justifica directamente una decisión como la del ADR-D03 del corpus.
