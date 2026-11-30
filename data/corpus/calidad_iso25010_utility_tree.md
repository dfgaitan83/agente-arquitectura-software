# Calidad del software: ISO/IEC 25010, escenarios de calidad, árbol de utilidad, matriz impacto-esfuerzo y estructura de ADRs

> Documento de síntesis elaborado para este proyecto. Fuentes base: ISO/IEC 25010:2011 *Systems and software Quality Requirements and Evaluation (SQuaRE) — System and software quality models* (revisada en 2023); Bass, Clements y Kazman (2021), capítulos 3 y 21; Kazman, Klein y Clements (2000), CMU/SEI-2000-TR-004; Nygard (2011); MADR (Markdown Architectural Decision Records). Ver `FUENTES.md` [1], [20], [24], [27] y [28].

## 1. La norma ISO/IEC 25010

### Propósito de la norma
ISO/IEC 25010 pertenece a la familia SQuaRE y define un modelo de calidad del producto de software: un conjunto de características y subcaracterísticas con un vocabulario común para especificar requisitos de calidad, diseñar y evaluar. Sustituyó a la norma ISO/IEC 9126. La edición 2011 define 8 características de calidad del producto, y además un modelo aparte de calidad en uso (efectividad, eficiencia, satisfacción, ausencia de riesgo y cobertura de contexto).

### Nota sobre la revisión de 2023
La edición ISO/IEC 25010:2023 reorganizó el modelo en 9 características: adecuación funcional, eficiencia de desempeño, compatibilidad, capacidad de interacción (antes usabilidad), fiabilidad, seguridad, mantenibilidad, flexibilidad (antes portabilidad, que incorpora la escalabilidad) y protección (safety, característica nueva). En cursos y en mucha bibliografía se sigue usando la edición 2011 con sus 8 características, descrita a continuación.

## 2. Las 8 características de ISO/IEC 25010:2011

Resumen: las 8 características de calidad del producto de ISO/IEC 25010:2011 son (1) adecuación funcional, (2) eficiencia de desempeño, (3) compatibilidad, (4) usabilidad, (5) fiabilidad, (6) seguridad, (7) mantenibilidad y (8) portabilidad. Tienen en total 31 subcaracterísticas: adecuación funcional (3), eficiencia de desempeño (3), compatibilidad (2), usabilidad (6), fiabilidad (4), seguridad (5), mantenibilidad (5) y portabilidad (3). Cada una se detalla en las subsecciones siguientes.

### Adecuación funcional
Grado en que el producto proporciona funciones que satisfacen las necesidades declaradas e implícitas. Subcaracterísticas: completitud funcional (cubre todas las tareas y objetivos), corrección funcional (resultados correctos con la precisión necesaria) y pertinencia funcional (las funciones facilitan las tareas del usuario).

### Eficiencia de desempeño
Desempeño relativo a la cantidad de recursos usados bajo condiciones determinadas. Subcaracterísticas: comportamiento temporal (tiempos de respuesta, de procesamiento y throughput), utilización de recursos (CPU, memoria, red) y capacidad (límites máximos de un parámetro, como usuarios concurrentes o tamaño de la base de datos).

### Compatibilidad
Capacidad de intercambiar información con otros sistemas y de funcionar compartiendo un mismo entorno. Subcaracterísticas: coexistencia (funcionar sin perjudicar a otros productos que comparten recursos) e interoperabilidad (intercambiar información y usarla).

### Usabilidad
Grado en que usuarios específicos pueden usar el producto para lograr objetivos con efectividad, eficiencia y satisfacción. Subcaracterísticas: capacidad para reconocer su adecuación, capacidad de aprendizaje, operabilidad, protección contra errores de usuario, estética de la interfaz de usuario y accesibilidad.

### Fiabilidad
Grado en que el sistema desempeña funciones especificadas bajo condiciones y durante un periodo determinados. Subcaracterísticas: madurez (fiabilidad en operación normal), disponibilidad (operativo y accesible cuando se requiere), tolerancia a fallos (opera a pesar de fallos de hardware o software) y capacidad de recuperación (recupera datos y restablece el estado tras una interrupción).

### Seguridad
Grado de protección de la información y los datos para que personas o sistemas accedan solo según su nivel de autorización. Subcaracterísticas: confidencialidad, integridad, no repudio (las acciones no pueden negarse después), responsabilidad o trazabilidad (accountability, las acciones se atribuyen a una entidad) y autenticidad (la identidad de un sujeto o recurso puede demostrarse).

### Mantenibilidad
Grado de efectividad y eficiencia con que el producto puede modificarse para corregirlo, mejorarlo o adaptarlo. Subcaracterísticas: modularidad, reusabilidad, analizabilidad (facilidad para diagnosticar deficiencias o el impacto de un cambio), capacidad de modificación (modificabilidad) y capacidad de prueba (testability).

### Portabilidad
Grado en que el producto puede transferirse de un entorno de hardware, software u operación a otro. Subcaracterísticas: adaptabilidad (adaptarse a entornos distintos), facilidad de instalación e intercambiabilidad (reemplazar a otro producto con el mismo propósito).

## 3. Escenarios de calidad

### Las seis partes de un escenario
Un escenario de atributo de calidad convierte un requisito vago en uno verificable. Sus partes son: fuente del estímulo (quién o qué lo genera), estímulo (el evento que llega al sistema), artefacto (la parte del sistema afectada), entorno (las condiciones: operación normal, sobrecarga, fallo, tiempo de desarrollo), respuesta (lo que el sistema hace) y medida de la respuesta (el valor cuantificable que permite comprobar el cumplimiento).

### Ejemplo de escenario de rendimiento
Fuente: 1000 usuarios concurrentes. Estímulo: solicitan el catálogo. Artefacto: servicio de catálogo. Entorno: hora pico de operación normal. Respuesta: el sistema devuelve la lista de productos. Medida: el percentil 95 de la latencia es menor a 300 ms.

### Ejemplo de escenario de modificabilidad
Fuente: un desarrollador. Estímulo: debe añadir un nuevo medio de pago. Artefacto: módulo de pagos. Entorno: tiempo de desarrollo. Respuesta: el cambio se implementa, se prueba y se despliega sin modificar otros módulos. Medida: en menos de 3 días-persona y sin efectos colaterales en otros módulos.

### Escenarios generales y concretos
Un escenario general es independiente del sistema y sirve como plantilla para un atributo (por ejemplo, todos los estímulos posibles de disponibilidad). Un escenario concreto es la instancia para un sistema particular con valores medibles. Los escenarios concretos son los que se colocan en las hojas del árbol de utilidad.

## 4. Árbol de utilidad (Utility Tree)

### Estructura de cuatro niveles
El árbol de utilidad, usado en el ATAM, organiza los requisitos de calidad de forma jerárquica. Nivel 1, raíz: "Utilidad", la bondad general del sistema. Nivel 2, atributos de calidad: rendimiento, disponibilidad, seguridad, modificabilidad, etc. Nivel 3, refinamientos: aspectos concretos de cada atributo, por ejemplo latencia de transacciones o recuperación ante fallos de hardware. Nivel 4, hojas: escenarios de calidad concretos y medibles.

### Priorización con la tupla [Importancia, Dificultad]
Cada escenario hoja recibe una tupla de dos calificaciones con valores Alta (A), Media (M) o Baja (B): la primera es la importancia para el negocio (cuánto valor aporta al éxito del sistema) y la segunda es la dificultad o riesgo técnico de lograrlo con la arquitectura. En la 4.ª edición de Bass, Clements y Kazman la segunda dimensión se describe como impacto arquitectónico. Los escenarios (A, A) son los candidatos prioritarios para el análisis y para guiar el diseño; los (B, B) normalmente se postergan.

### Ejemplo de rama del árbol
Utilidad → Disponibilidad → Recuperación ante fallos de dependencias externas → "Si la pasarela de pagos deja de responder, el catálogo sigue disponible y los pagos se rechazan de forma controlada en menos de 3 segundos" [A, M]. Utilidad → Rendimiento → Latencia en hora pico → "El 95 % de las consultas al catálogo responde en menos de 300 ms con 1000 usuarios concurrentes" [A, A].

## 5. Matriz de impacto y esfuerzo

### Los cuatro cuadrantes
La matriz de impacto y esfuerzo es una herramienta general de priorización (no exclusiva de la arquitectura) que cruza el impacto o valor de una iniciativa con el esfuerzo que exige. Cuadrantes: alto impacto y bajo esfuerzo, victorias rápidas (hacer primero); alto impacto y alto esfuerzo, proyectos mayores (planificar); bajo impacto y bajo esfuerzo, tareas de relleno (hacer si sobra capacidad); bajo impacto y alto esfuerzo, tareas ingratas (evitar o descartar).

### Uso en arquitectura
Se aplica para priorizar ASR, escenarios del árbol de utilidad, deuda técnica o tácticas candidatas. Por ejemplo, añadir timeouts a las llamadas externas suele ser una victoria rápida para la disponibilidad, mientras que migrar a microservicios es un proyecto mayor que solo se justifica si el impacto esperado es alto. Complementa a la tupla [Importancia, Dificultad]: allí la segunda dimensión es el riesgo técnico; aquí es el costo en esfuerzo.

## 6. Estructura estándar de un ADR

### Qué es un ADR
Un Architecture Decision Record (ADR) es un documento corto que registra una decisión arquitectónicamente significativa, su contexto y sus consecuencias. Michael Nygard popularizó el formato en 2011 con la idea de documentos breves, numerados, versionados junto al código e inmutables: una decisión que cambia no se edita, sino que se reemplaza por un nuevo ADR que la sustituye.

### Secciones del ADR
Título: frase corta y numerada, por ejemplo "ADR-007: Usar PostgreSQL como base de datos principal". Estado: propuesto, aceptado, rechazado, obsoleto o sustituido por otro ADR. Contexto: las fuerzas en juego (técnicas, de negocio, de equipo, restricciones), descritas de forma neutral. Decisión: lo que se decidió, redactado en voz activa ("Usaremos…"). Consecuencias: lo que resulta de la decisión, tanto positivo como negativo, incluidos los compromisos aceptados y los riesgos.

### Alternativas consideradas
El formato de Nygard no las incluye explícitamente, pero plantillas posteriores como MADR añaden la sección de opciones consideradas con sus pros y contras, y el resultado de la decisión con su justificación. Registrar las alternativas descartadas evita reabrir discusiones ya resueltas y demuestra que la decisión fue un compromiso informado y no una preferencia.
