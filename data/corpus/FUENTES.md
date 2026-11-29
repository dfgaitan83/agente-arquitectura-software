# Fuentes del corpus del RAG

Este archivo **no se indexa** (está en `EXCLUDED_FILES` de `src/rag.py`). Documenta el origen de cada documento del corpus para que cualquier cita del agente se pueda verificar.

## Naturaleza del corpus

- Los documentos de `data/corpus/` son **síntesis originales en español** escritas para este proyecto a partir de las fuentes listadas abajo. No son copias ni traducciones literales de material con derechos de autor.
- Cada documento indica al inicio sus fuentes base, con capítulo o sección cuando aplica. Así una afirmación citada por el agente (documento + sección) se puede contrastar con la fuente original.
- Los ADRs de `adr_dominio/` son **decisiones de ejemplo propias** sobre un sistema ficticio ("PedidosUni"). Usan el formato de Nygard e ilustran la aplicación de los patrones y compromisos del corpus.
- Se eligió el español para que coincida con el idioma de las preguntas de los usuarios en Telegram (ver ADR-002 del agente en la Fase 6).
- Para añadir fuentes oficiales en PDF (por ejemplo, el reporte técnico del ATAM [20], de descarga gratuita en el sitio del SEI), basta con copiarlas en `data/corpus/` y ejecutar `python -m src.rag ingest`. Cada página se cita como "Página N".

## Mapa documento → fuentes

| Documento del corpus | Fuentes |
|----------------------|---------|
| `atributos_calidad_y_tacticas.md` | [1] |
| `disponibilidad_y_slas.md` | [1], [2] |
| `vistas_4mas1_y_c4.md` | [3], [4], [5] |
| `principios_solid_y_ddd.md` | [6], [7], [8] |
| `estilos_arquitectonicos.md` | [9], [10], [11], [12], [13] |
| `patrones_sistemas_distribuidos.md` | [14], [15], [16], [17], [18], [19] |
| `tradeoffs_y_atam.md` | [9], [20], [21], [22], [23] |
| `adr_dominio/ADR-D01-monolito-modular-vs-microservicios.md` | [11], [24] |
| `adr_dominio/ADR-D02-saga-orquestada-flujo-pedido.md` | [15], [16], [24] |
| `adr_dominio/ADR-D03-circuit-breaker-pasarela-pagos.md` | [17], [18], [19], [24] |

## Referencias completas

1. Bass, L., Clements, P. y Kazman, R. (2021). *Software Architecture in Practice* (4.ª ed.). Addison-Wesley Professional. ISBN 978-0-13-688609-9.
2. Beyer, B., Jones, C., Petoff, J. y Murphy, N. R. (Eds.) (2016). *Site Reliability Engineering: How Google Runs Production Systems*. O'Reilly Media. Capítulos 3 y 4. Disponible en línea: https://sre.google/sre-book/table-of-contents/
3. Kruchten, P. B. (1995). The 4+1 View Model of Architecture. *IEEE Software*, 12(6), 42–50. https://doi.org/10.1109/52.469759
4. Brown, S. *The C4 model for visualising software architecture*. https://c4model.com
5. Clements, P., Bachmann, F., Bass, L., Garlan, D., Ivers, J., Little, R., Merson, P., Nord, R. y Stafford, J. (2010). *Documenting Software Architectures: Views and Beyond* (2.ª ed.). Addison-Wesley.
6. Martin, R. C. (2017). *Clean Architecture: A Craftsman's Guide to Software Structure and Design*. Prentice Hall. Capítulos 7–11 (SOLID) y 22 (The Clean Architecture).
7. Evans, E. (2003). *Domain-Driven Design: Tackling Complexity in the Heart of Software*. Addison-Wesley.
8. Vernon, V. (2013). *Implementing Domain-Driven Design*. Addison-Wesley. Capítulo 10 (Aggregates).
9. Richards, M. y Ford, N. (2020). *Fundamentals of Software Architecture: An Engineering Approach*. O'Reilly Media. Capítulo 1 (leyes de la arquitectura) y capítulos 10–17 (estilos).
10. Cockburn, A. (2005). Hexagonal Architecture (Ports and Adapters). https://alistair.cockburn.us/hexagonal-architecture/
11. Lewis, J. y Fowler, M. (2014). Microservices. https://martinfowler.com/articles/microservices.html — y Fowler, M. (2015). MonolithFirst (https://martinfowler.com/bliki/MonolithFirst.html) y Microservice Premium (https://martinfowler.com/bliki/MicroservicePremium.html).
12. Fowler, M. (2017). What do you mean by "Event-Driven"? https://martinfowler.com/articles/201701-event-driven.html
13. Richards, M. (2015). *Software Architecture Patterns*. O'Reilly Media (capítulo de arquitectura en capas y orientada a eventos).
14. Fowler, M. (2011). CQRS. https://martinfowler.com/bliki/CQRS.html
15. Garcia-Molina, H. y Salem, K. (1987). Sagas. *Proceedings of the 1987 ACM SIGMOD International Conference on Management of Data*, 249–259. https://doi.org/10.1145/38713.38742
16. Richardson, C. (2018). *Microservices Patterns: With examples in Java*. Manning. Capítulo 4 (sagas). Ver también https://microservices.io/patterns/data/saga.html
17. Nygard, M. T. (2018). *Release It! Design and Deploy Production-Ready Software* (2.ª ed.). Pragmatic Bookshelf. Capítulo 5 (Stability Patterns: Timeouts, Circuit Breaker, Bulkheads).
18. Fowler, M. (2014). CircuitBreaker. https://martinfowler.com/bliki/CircuitBreaker.html
19. Microsoft. *Cloud Design Patterns* (Circuit Breaker, Retry, Bulkhead, Strangler Fig, Gateway Routing). Azure Architecture Center. https://learn.microsoft.com/azure/architecture/patterns/
20. Kazman, R., Klein, M. y Clements, P. (2000). *ATAM: Method for Architecture Evaluation* (CMU/SEI-2000-TR-004). Software Engineering Institute, Carnegie Mellon University. https://insights.sei.cmu.edu/library/atam-method-for-architecture-evaluation/
21. Brewer, E. A. (2000). Towards Robust Distributed Systems. Keynote, *ACM Symposium on Principles of Distributed Computing (PODC)*.
22. Gilbert, S. y Lynch, N. (2002). Brewer's conjecture and the feasibility of consistent, available, partition-tolerant web services. *ACM SIGACT News*, 33(2), 51–59. https://doi.org/10.1145/564585.564601
23. Abadi, D. (2012). Consistency Tradeoffs in Modern Distributed Database System Design: CAP is Only Part of the Story. *IEEE Computer*, 45(2), 37–42. https://doi.org/10.1109/MC.2012.33
24. Nygard, M. (2011). Documenting Architecture Decisions. https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions
