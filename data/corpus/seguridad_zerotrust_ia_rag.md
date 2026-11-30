# Arquitectura Zero Trust y arquitecturas de IA: RAG frente a Fine-Tuning

> Documento de síntesis elaborado para este proyecto. Fuentes base: Rose, S., Borchert, O., Mitchell, S. y Connelly, S. (2020). *Zero Trust Architecture*, NIST Special Publication 800-207; Kindervag, J. (2010). *No More Chewy Centers: Introducing the Zero Trust Model of Information Security*. Forrester Research; Microsoft, *Zero Trust guidance*; Lewis, P. et al. (2020). "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks". *NeurIPS*; Hu, E. et al. (2021). "LoRA: Low-Rank Adaptation of Large Language Models"; Brown, T. et al. (2020). "Language Models are Few-Shot Learners". *NeurIPS*. Ver `FUENTES.md` [36] a [41].

## 1. Arquitectura Zero Trust

### Origen y motivación
El modelo de seguridad perimetral tradicional ("castillo y foso") confía en todo lo que está dentro de la red corporativa. Con la nube, el trabajo remoto, los dispositivos personales y las APIs expuestas, el perímetro desapareció y un atacante que logra entrar se mueve lateralmente sin obstáculos. John Kindervag, de Forrester, propuso en 2010 el modelo Zero Trust con la idea central de "nunca confiar, siempre verificar". El NIST lo formalizó en 2020 en la publicación especial SP 800-207.

### Los tres principios de Zero Trust en resumen
Zero Trust se resume en tres principios: (1) verificar explícitamente cada solicitud de acceso con todas las señales disponibles, sin importar su origen en la red; (2) conceder acceso con mínimo privilegio, justo a tiempo y lo suficiente para la tarea; y (3) asumir la brecha, diseñando para minimizar el radio de impacto mediante microsegmentación, cifrado de extremo a extremo y monitoreo continuo. Cada principio se detalla a continuación.

### Principio 1: verificar explícitamente
Toda solicitud de acceso se autentica y autoriza con todos los datos disponibles, sin importar desde dónde provenga, incluso si viene de dentro de la red: identidad del usuario, estado y cumplimiento del dispositivo, ubicación, servicio o recurso solicitado, clasificación de los datos y anomalías de comportamiento. Se apoya en autenticación fuerte (multifactor), identidad de servicios (por ejemplo mTLS entre microservicios) y evaluación continua, no solo en el inicio de sesión.

### Principio 2: acceso con mínimo privilegio
Cada usuario, servicio o proceso recibe solo los permisos que necesita para su tarea y solo durante el tiempo necesario: acceso justo a tiempo (just-in-time), lo suficiente (just-enough-access), políticas basadas en riesgo y control de acceso por roles o atributos. Así se reduce el radio de impacto si una credencial es comprometida.

### Principio 3: asumir la brecha
El diseño parte de que el atacante ya está dentro o lo estará. Por eso se minimiza el radio de impacto con microsegmentación (cada carga de trabajo es su propio perímetro), se cifra el tráfico de extremo a extremo incluso dentro de la red interna, se registra y monitorea toda actividad para detectar y responder rápido, y se usa analítica para identificar amenazas.

### Componentes lógicos según NIST SP 800-207
El Policy Engine (motor de políticas) decide si se concede el acceso a un recurso evaluando las políticas y las señales de riesgo. El Policy Administrator (administrador de políticas) ejecuta esa decisión estableciendo o cerrando la sesión y emitiendo credenciales o tokens. El Policy Enforcement Point (punto de aplicación de políticas) se sitúa entre el sujeto y el recurso, habilita, monitorea y termina la conexión. NIST también define principios como que todas las comunicaciones se aseguran sin importar la ubicación de red y que el acceso se concede por sesión.

### Zero Trust en una arquitectura de microservicios
Cada servicio autentica a sus pares (mTLS, frecuentemente gestionado por un service mesh), cada petición lleva un token con alcance mínimo (por ejemplo OAuth 2.0 con scopes y JWT), el API Gateway aplica autenticación y limitación de tasa en el borde pero los servicios internos no confían ciegamente en él, los secretos se guardan en un gestor de secretos y no en el código, y las políticas de red solo permiten las comunicaciones necesarias. Es una aplicación directa de las tácticas de seguridad de resistir y detectar ataques.

## 2. Formas de adaptar un modelo de lenguaje a un dominio

### Tres estrategias: prompting con few-shot, RAG y fine-tuning
Un modelo de lenguaje grande (LLM) puede adaptarse a un dominio sin reentrenarlo o reentrenándolo. Prompting con ejemplos (few-shot): se incluyen ejemplos resueltos en el prompt para guiar formato y estilo; no cambia los pesos (Brown et al., 2020). RAG: se recupera información relevante de una base de conocimiento externa y se inyecta en el prompt en cada consulta; tampoco cambia los pesos. Fine-tuning: se continúa el entrenamiento del modelo con datos del dominio y se ajustan sus pesos.

## 3. RAG (Retrieval-Augmented Generation)

### Cómo funciona
Propuesto por Lewis et al. (2020), combina un recuperador con un generador. Fase de indexación: los documentos se dividen en fragmentos (chunks), se convierten en vectores (embeddings) y se guardan en una base vectorial junto con metadatos como el documento y la página. Fase de consulta: la pregunta se convierte en vector, se recuperan los k fragmentos más similares y el LLM genera la respuesta usando esos fragmentos como contexto, idealmente citándolos.

### Ventajas de RAG
Actualización del conocimiento inmediata y barata: basta con añadir o cambiar documentos y re-indexar, sin reentrenar. Trazabilidad: cada respuesta puede citar su fuente y verificarse. Reduce las alucinaciones cuando la recuperación es buena, porque el modelo responde sobre texto real. Permite control de acceso por documento y sirve para conocimiento privado que el modelo nunca vio. Costo inicial bajo.

### Limitaciones de RAG
La calidad depende de la recuperación: si el fragmento correcto no se recupera, el modelo no puede responder bien o puede rellenar con conocimiento propio. Añade latencia por la búsqueda y aumenta el tamaño del prompt (costo por token en cada consulta). Exige decisiones de chunking, modelo de embeddings y k que afectan los resultados, y tiene un límite de contexto que obliga a seleccionar.

## 4. Fine-Tuning

### Cómo funciona
Se continúa el entrenamiento del modelo base con un conjunto de ejemplos del dominio o de la tarea, normalmente pares de instrucción y respuesta, ajustando sus pesos. Las técnicas de ajuste eficiente en parámetros, como LoRA (Hu et al., 2021), entrenan solo matrices pequeñas añadidas a las capas del modelo, lo que reduce drásticamente el costo de cómputo y almacenamiento frente a reentrenar todos los pesos.

### Ventajas del fine-tuning
Enseña comportamiento: formato de salida consistente, estilo, tono, terminología del dominio y tareas especializadas (clasificar, extraer, seguir un formato complejo). Prompts más cortos en producción, porque el comportamiento ya está en los pesos, y menor latencia por consulta. Puede permitir usar un modelo más pequeño y barato con buen desempeño en una tarea acotada.

### Limitaciones del fine-tuning
Actualizar el conocimiento exige un nuevo entrenamiento, con datos curados y evaluación, lo que es lento y costoso. No ofrece citas ni trazabilidad: no se puede saber de qué dato de entrenamiento salió una respuesta. Puede seguir alucinando, e incluso aprender a afirmar con seguridad información incorrecta, y puede degradar capacidades generales del modelo (olvido catastrófico). Exige infraestructura de entrenamiento, conocimientos de ML y un dataset de calidad.

## 5. RAG frente a Fine-Tuning: comparación y criterios de elección

### Comparación por criterio
Conocimiento que cambia con frecuencia: RAG (se re-indexa); fine-tuning requiere reentrenar. Necesidad de citar fuentes y auditar respuestas: RAG; el fine-tuning no lo permite. Alucinaciones: RAG las reduce si la recuperación es buena; el fine-tuning no las elimina. Enseñar formato, estilo o una tarea: fine-tuning (o few-shot como alternativa ligera). Costo inicial: bajo en RAG, medio o alto en fine-tuning. Costo por consulta: mayor en RAG por el contexto añadido. Datos privados con control de acceso: RAG.

### Cuándo usar cada uno
Usar RAG cuando la respuesta depende de hechos de una base documental propia, cambiante o que debe citarse: soporte técnico, normativas, documentación interna, asistentes académicos. Usar fine-tuning cuando el problema es de comportamiento y no de conocimiento: un formato estricto, un estilo, una clasificación o una tarea especializada repetida a gran escala. Son complementarios: un modelo ajustado para seguir un formato puede, además, usar RAG para obtener los hechos.

### Decisión tomada en este proyecto
Este agente usa RAG para el conocimiento (corpus con citas de documento y sección) y few-shot dinámico para el comportamiento (ejemplos de la misma categoría inyectados en el prompt), sin fine-tuning. La evaluación del proyecto mostró el riesgo característico de cada técnica: cuando la recuperación falla, el modelo no tiene de dónde responder, y un ejemplo few-shot mal diseñado puede contaminar la respuesta con citas que no están en el contexto. Ambas situaciones se documentaron y corrigieron (ver docs/TRAZAS_EVIDENCIA.md).
