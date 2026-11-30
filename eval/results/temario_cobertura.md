# Verificación de cobertura del temario ampliado

Corrida real con DeepSeek a través de `Agent.answer` (`python -m eval.verify_temario`).
Estas preguntas se usaron para depurar la ampliación del corpus: **no es una evaluación ciega** (ver docstring).

**Recuperadas en el top-4: 12/12 · Respuestas con "no cubre": 0/12 · Citan el documento nuevo: 12/12**

| Pregunta | Categoría | Ruta | Posición del doc. esperado | ¿"No cubre"? | Top-1 recuperado |
|----------|-----------|------|----------------------------|---------------|------------------|
| ¿Qué diferencia hay entre una vista y un punto de vista según ISO/IEC/IEEE 42010? | conceptual | RAG | 1 | no | fundamentos_arquitectura_ieee | Sección 3.1: IEEE 1471 e ISO/IEC/IEEE 42010 › |
| ¿Qué es un requerimiento arquitectónicamente significativo y qué columnas tiene una matriz ASR? | conceptual | RAG | 1 | no | fundamentos_arquitectura_ieee | Sección 6.3: Requerimientos Arquitectónicamen |
| ¿Cuáles son las subcaracterísticas de la fiabilidad en ISO/IEC 25010? | conceptual | RAG | 1 | no | calidad_iso25010_utility_tree | Sección 2.5: Las 8 características de ISO/IEC |
| ¿Cuáles son las 8 características de calidad de la norma ISO 25010? | conceptual | RAG | 1 | no | calidad_iso25010_utility_tree | Sección 1.1: La norma ISO/IEC 25010 › Propósi |
| Explica los cuatro niveles del árbol de utilidad y la tupla de importancia y dificultad | tradeoff | RAG | 1 | no | calidad_iso25010_utility_tree | Sección 4.1: Árbol de utilidad (Utility Tree) |
| ¿Qué secciones debe tener un ADR? | conceptual | RAG | 1 | no | calidad_iso25010_utility_tree | Sección 6.2: Estructura estándar de un ADR ›  |
| ¿Qué es el estilo de tuberías y filtros y cuándo no conviene usarlo? | patron | RAG | 1 | no | estilos_patrones_arquitectonicos | Sección 3.1: Tuberías y filtros (Pipes and Fi |
| ¿Qué responsabilidad tiene el controlador en MVC? | patron | RAG | 1 | no | estilos_patrones_arquitectonicos | Sección 4.2: Modelo-Vista-Controlador (MVC) › |
| ¿Cuándo usar gRPC en lugar de REST o GraphQL? | patron | RAG | 1 | no | monolitos_microservicios_ddd | Sección 6.4: REST frente a GraphQL frente a g |
| ¿Qué significa BASE frente a ACID? | tradeoff | RAG | 1 | no | monolitos_microservicios_ddd | Sección 7.1: Transacciones ACID frente a cons |
| ¿Cuáles son los tres principios de Zero Trust? | conceptual | RAG | 1 | no | seguridad_zerotrust_ia_rag | Sección 1.2: Arquitectura Zero Trust › Los tr |
| ¿Cuándo conviene RAG y cuándo fine-tuning? | conceptual | RAG | 1 | no | seguridad_zerotrust_ia_rag | Sección 5.1: RAG frente a Fine-Tuning: compar |
