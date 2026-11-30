# Estilos y patrones arquitectónicos: capas, tuberías y filtros, MVC, EDA, Arquitectura Limpia y Hexagonal

> Documento de síntesis elaborado para este proyecto. Fuentes base: Shaw, M. y Garlan, D. (1996). *Software Architecture: Perspectives on an Emerging Discipline*. Prentice Hall; Buschmann, F. et al. (1996). *Pattern-Oriented Software Architecture, Vol. 1*. Wiley; Richards y Ford (2020), capítulos 9 a 15; Martin (2017), capítulos 22 a 24; Cockburn (2005). Ver `FUENTES.md` [6], [9], [10], [29] y [30].

## 1. Estilo arquitectónico frente a patrón arquitectónico

### Diferencia entre estilo, patrón y táctica
Un estilo arquitectónico define una familia de sistemas en términos de los tipos de componentes y conectores que usa y las restricciones de cómo se combinan (por ejemplo, tuberías y filtros o capas). Un patrón arquitectónico es una solución probada a un problema recurrente en un contexto, con sus consecuencias documentadas (por ejemplo MVC o Circuit Breaker). En la práctica los términos se solapan. Una táctica es una decisión de diseño más pequeña que afecta a un atributo de calidad; los patrones suelen agrupar varias tácticas.

## 2. Arquitectura en capas (Layered)

### Estructura y reglas
Organiza el sistema en capas horizontales con responsabilidades definidas, típicamente presentación, lógica de negocio (dominio), persistencia y base de datos. Cada capa ofrece servicios a la capa superior y usa los de la inferior. En las capas cerradas una petición no puede saltarse capas, lo que aísla los cambios; en las capas abiertas se permite el salto, ganando rendimiento a costa de acoplamiento.

### Ventajas, desventajas y cuándo usarla
Ventajas: simple, conocida por casi todos los equipos, separación técnica clara y buena base para aplicaciones pequeñas o de presupuesto limitado. Desventajas: partición técnica y no por dominio (un cambio de negocio atraviesa todas las capas), riesgo del antipatrón sumidero cuando las capas solo reenvían peticiones, despliegue monolítico y escalabilidad limitada. Atributos que favorece: simplicidad, costo y testabilidad por capa.

## 3. Tuberías y filtros (Pipes and Filters)

### Estructura
El sistema se descompone en filtros, componentes independientes que leen datos de entrada, los transforman y producen datos de salida, y en tuberías (pipes), conectores que transportan el flujo de datos de un filtro al siguiente. Cada filtro no conoce a los demás: solo conoce el formato de sus datos de entrada y salida. Shaw y Garlan lo describen como uno de los estilos clásicos.

### Ejemplos de uso
Los comandos encadenados de Unix (`cat datos | grep error | sort | uniq -c`), las fases de un compilador (análisis léxico, sintáctico, semántico, optimización y generación de código), los procesos ETL de extracción, transformación y carga de datos, el procesamiento de audio, imagen y video, y los pipelines de integración continua.

### Ventajas y desventajas
Ventajas: alta reutilización y facilidad para recombinar filtros, cada filtro se prueba de forma aislada, permite procesamiento concurrente (cada filtro puede correr en paralelo sobre flujos) y facilita añadir o reemplazar pasos. Desventajas: no es apropiado para sistemas interactivos, cada filtro puede tener que analizar y volver a serializar los datos (costo de conversión), el manejo de errores a lo largo de la cadena es difícil y el formato común de datos puede volverse un mínimo común denominador.

## 4. Modelo-Vista-Controlador (MVC)

### Los tres componentes
Propuesto por Trygve Reenskaug en 1979 para Smalltalk, separa una aplicación interactiva en tres partes. Modelo: los datos y la lógica de negocio, independientes de la interfaz. Vista: la representación visual del modelo para el usuario. Controlador: recibe las entradas del usuario, las interpreta e invoca operaciones sobre el modelo o selecciona la vista. Cuando el modelo cambia, las vistas se actualizan, tradicionalmente mediante el patrón Observer.

### Variantes y ventajas
Variantes: MVP (Modelo-Vista-Presentador, donde el presentador media toda la lógica de la vista) y MVVM (Modelo-Vista-VistaModelo, con enlace de datos entre la vista y el VistaModelo). Ventajas: varias vistas del mismo modelo, cambiar la interfaz sin tocar la lógica de negocio y probar el modelo sin interfaz gráfica. Desventajas: más componentes y complejidad para interfaces simples, y riesgo de controladores sobrecargados. MVC es un patrón de la capa de presentación, no una arquitectura completa del sistema.

## 5. Arquitectura orientada a eventos (EDA)

### Estructura
Los componentes se comunican de forma asíncrona produciendo y consumiendo eventos (hechos que ya ocurrieron, como PedidoCreado) a través de un intermediario o broker de mensajes, por ejemplo Kafka o RabbitMQ. Los productores no conocen a los consumidores, lo que desacopla a ambos en el tiempo, en el espacio y en el conocimiento mutuo.

### Topologías broker y mediator
En la topología broker no hay coordinador: cada procesador reacciona a eventos y publica otros, con máxima escalabilidad pero un flujo global difícil de seguir. En la topología mediator un mediador orquesta los pasos de los eventos complejos, con mejor control del flujo y del manejo de errores a cambio de más acoplamiento.

### Ventajas y desventajas
Ventajas: escalabilidad, alta capacidad de respuesta, extensibilidad (nuevos consumidores sin modificar a los productores) y tolerancia a fallos de consumidores individuales. Desventajas: consistencia eventual, depuración y pruebas más difíciles, necesidad de consumidores idempotentes ante mensajes duplicados, gestión del orden de los eventos y de la evolución de sus esquemas.

## 6. Arquitectura Limpia (Clean Architecture)

### Los círculos concéntricos
Propuesta por Robert C. Martin, organiza el sistema en círculos concéntricos. Entidades (centro): reglas de negocio de la empresa, las más estables. Casos de uso: reglas de negocio específicas de la aplicación, que orquestan a las entidades. Adaptadores de interfaz: controladores, presentadores y gateways que convierten datos entre los casos de uso y el exterior. Frameworks y drivers (exterior): web, base de datos, interfaz de usuario y dispositivos.

### La regla de dependencia
Las dependencias del código fuente solo pueden apuntar hacia adentro: nada de un círculo interno conoce nombres, clases o funciones de un círculo externo. Cuando un caso de uso necesita guardar datos, define una interfaz (puerto) que la capa externa implementa, aplicando el principio de inversión de dependencias. Los datos que cruzan los límites son estructuras simples, no entidades del ORM ni objetos de la base de datos.

### Beneficios y costos
Beneficios: las reglas de negocio son independientes de frameworks, de la interfaz, de la base de datos y de servicios externos; son fáciles de probar sin infraestructura; y la base de datos o el framework web se pueden cambiar con impacto acotado. Costos: más capas, interfaces y mapeo de datos entre límites, lo que puede ser excesivo para aplicaciones CRUD sencillas.

## 7. Arquitectura Hexagonal (Puertos y Adaptadores)

### Estructura
Propuesta por Alistair Cockburn en 2005, sitúa la lógica de la aplicación en el centro y la conecta con el exterior solo a través de puertos, interfaces definidas por la aplicación. Los adaptadores implementan esos puertos para tecnologías concretas. El hexágono es solo una forma gráfica de representar que hay muchos puertos posibles, no que haya exactamente seis.

### Adaptadores primarios y secundarios
Adaptadores primarios o de entrada (driving): inician la interacción e invocan a la aplicación, como un controlador REST, una interfaz de línea de comandos, un bot de mensajería o una prueba automatizada. Adaptadores secundarios o de salida (driven): son invocados por la aplicación, como un repositorio de base de datos, un cliente de correo, un cliente de una API externa o una cola de mensajes.

### Relación con la Arquitectura Limpia y ejemplo
Hexagonal y Limpia comparten la misma idea central: aislar el dominio de la infraestructura invirtiendo las dependencias; la Arquitectura Limpia añade una estratificación interna más detallada (entidades y casos de uso). En este proyecto, el bot de Telegram actúa como adaptador primario y el cliente de DeepSeek y el índice ChromaDB como adaptadores secundarios definidos por interfaces (Protocol), lo que permite probar el pipeline con dobles de prueba sin red.
