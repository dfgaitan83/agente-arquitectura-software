# Vistas arquitectónicas: modelo 4+1 y modelo C4

> Documento de síntesis elaborado para este proyecto. Fuentes base: Kruchten, P. (1995). "The 4+1 View Model of Architecture". *IEEE Software*, 12(6), 42–50; Brown, S. *The C4 model for visualising software architecture* (https://c4model.com); Clements, P. et al. (2010). *Documenting Software Architectures: Views and Beyond* (2.ª ed.). Ver `FUENTES.md` [3], [4] y [5].

## 1. Por qué documentar con vistas

Una arquitectura de software es demasiado compleja para describirse con un solo diagrama. Una vista es una representación de un conjunto de elementos del sistema y sus relaciones, elegida para atender las preocupaciones de un grupo particular de interesados. Documentar una arquitectura consiste en elegir las vistas relevantes, documentarlas y añadir la información que aplica a varias vistas a la vez (por ejemplo, la justificación de las decisiones).

El principio de Views and Beyond es que cada vista debe responder a preguntas concretas de un interesado: un desarrollador necesita la estructura de módulos, un operador necesita la topología de despliegue y un analista de rendimiento necesita la vista de procesos y comunicación.

## 2. Vista lógica (modelo 4+1)

El modelo 4+1 de Philippe Kruchten organiza la descripción de la arquitectura en cuatro vistas más una vista de escenarios que las integra.

La vista lógica describe la funcionalidad que el sistema ofrece a los usuarios finales. Sus elementos son abstracciones del dominio: clases, objetos, módulos o paquetes y sus relaciones. Se suele representar con diagramas de clases o de paquetes UML. Responde a la pregunta: ¿qué hace el sistema y con qué conceptos?

## 3. Vista de procesos (modelo 4+1)

La vista de procesos describe los aspectos dinámicos y de concurrencia: procesos, hilos, tareas y cómo se comunican (mensajes, llamadas remotas, eventos). Atiende atributos de calidad como rendimiento, escalabilidad, concurrencia, distribución y tolerancia a fallos. Está dirigida a los integradores del sistema y se representa con diagramas de secuencia, de actividad o de comunicación.

## 4. Vista de desarrollo (modelo 4+1)

La vista de desarrollo (también llamada vista de implementación) describe la organización estática del software en el entorno de desarrollo: subsistemas, componentes, librerías, capas y repositorios de código. Está dirigida a los programadores y a la gestión del proyecto, y facilita la reutilización, la asignación de trabajo a equipos y la gestión de la configuración. Se representa con diagramas de componentes y de paquetes.

## 5. Vista física (modelo 4+1)

La vista física (o vista de despliegue) describe cómo se asigna el software al hardware: nodos, servidores, contenedores, redes y su topología. Atiende disponibilidad, confiabilidad, rendimiento y escalabilidad desde la infraestructura, y está dirigida a los ingenieros de sistemas y operaciones. Se representa con diagramas de despliegue UML.

## 6. Vista de escenarios: el "+1"

La vista de escenarios (casos de uso) es el "+1" del modelo. Un pequeño conjunto de escenarios o casos de uso importantes ilustra cómo los elementos de las cuatro vistas colaboran. Cumple dos funciones: guía el descubrimiento de los elementos de la arquitectura durante el diseño y sirve para validar e ilustrar la arquitectura una vez diseñada. Las cuatro vistas no son independientes: los escenarios muestran la correspondencia entre ellas.

## 7. Modelo C4: cuatro niveles de abstracción

El modelo C4 de Simon Brown propone describir la arquitectura con cuatro niveles de zoom jerárquicos, como un mapa que se amplía progresivamente:

Nivel 1, Contexto del sistema: muestra el sistema como una caja, sus usuarios (personas) y los sistemas externos con los que interactúa. Es comprensible para personas no técnicas.

Nivel 2, Contenedores: descompone el sistema en contenedores, entendidos como unidades ejecutables o de almacenamiento desplegables por separado (aplicación web, API, aplicación móvil, base de datos, cola de mensajes). Muestra las tecnologías y cómo se comunican. No se refiere necesariamente a contenedores Docker.

Nivel 3, Componentes: descompone un contenedor en sus componentes principales (agrupaciones de funcionalidad detrás de una interfaz) y sus responsabilidades.

Nivel 4, Código: detalla cómo se implementa un componente (clases, interfaces), normalmente con diagramas UML generados por herramientas; se recomienda solo para las partes más importantes o complejas.

## 8. Diagramas complementarios de C4 y comparación con 4+1

C4 añade diagramas complementarios: el diagrama de paisaje del sistema (system landscape) para mostrar varios sistemas de una organización, el diagrama dinámico para mostrar cómo colaboran los elementos en un escenario concreto y el diagrama de despliegue para mapear contenedores a la infraestructura.

Comparación: 4+1 organiza la documentación por preocupaciones de los interesados (vistas lógica, de procesos, de desarrollo y física), mientras que C4 la organiza por niveles de abstracción de la estructura estática y es independiente de la notación. Ambos son complementarios: el diagrama dinámico de C4 se asemeja a la vista de procesos y el diagrama de despliegue de C4 a la vista física de 4+1.
