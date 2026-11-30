# Fuentes del corpus del RAG

Este archivo **no se indexa** (está en `EXCLUDED_FILES` de `src/rag.py`). Documenta el origen de cada documento del corpus para que cualquier cita del agente se pueda verificar.

## Naturaleza del corpus

- Los archivos `.pdf` son **documentos reales, sin modificar** (ver [42], [43] y [44]). Todo el crédito es de sus autores.
  Cada página se cita como "Página N". Todo el corpus está en español (requisito del autor, verificado por `tests/test_corpus_idioma.py`).
- Los documentos `.md` de `data/corpus/` son **síntesis originales en español** escritas para este proyecto a partir de las fuentes listadas abajo. No son copias ni traducciones literales de material con derechos de autor.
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
| `fundamentos_arquitectura_ieee.md` | [1], [9], [25], [26] |
| `calidad_iso25010_utility_tree.md` | [1], [20], [24], [27], [28] |
| `estilos_patrones_arquitectonicos.md` | [6], [9], [10], [29], [30] |
| `monolitos_microservicios_ddd.md` | [7], [8], [11], [15], [16], [31]–[35] |
| `seguridad_zerotrust_ia_rag.md` | [36]–[41] |
| `01_cisa_modelo_madurez_confianza_cero_v2_es.pdf` (**PDF oficial, original sin modificar**) | [42] |
| `02_articulo_norma_iso_iec_25000_udistrital_es.pdf` (**PDF original sin modificar**) | [43] |
| `04_compendio_estandares_diseno_arquitectonico.md` (glosario de repaso) | todas las anteriores, [42], [43] |
| `introduccion-a-la-arquitectura-de-software.pdf` (**PDF original sin modificar**, compilación de 4 documentos) | [44] |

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
25. ISO/IEC/IEEE 42010:2011. *Systems and software engineering — Architecture description*. ISO, Ginebra. Nueva edición: ISO/IEC/IEEE 42010:2022. https://www.iso.org/standard/50508.html
26. IEEE Std 1471-2000. *IEEE Recommended Practice for Architectural Description of Software-Intensive Systems*. IEEE. https://doi.org/10.1109/IEEESTD.2000.91944
27. ISO/IEC 25010:2011. *Systems and software engineering — Systems and software Quality Requirements and Evaluation (SQuaRE) — System and software quality models*. Revisión: ISO/IEC 25010:2023. https://www.iso.org/standard/35733.html
28. MADR: Markdown Architectural Decision Records. https://adr.github.io/madr/
29. Shaw, M. y Garlan, D. (1996). *Software Architecture: Perspectives on an Emerging Discipline*. Prentice Hall.
30. Buschmann, F., Meunier, R., Rohnert, H., Sommerlad, P. y Stal, M. (1996). *Pattern-Oriented Software Architecture, Volume 1: A System of Patterns*. Wiley (Layers, Pipes and Filters, MVC). Origen de MVC: Reenskaug, T. (1979), notas de Xerox PARC, https://folk.universitetetioslo.no/trygver/themes/mvc/mvc-index.html
31. Foote, B. y Yoder, J. (1997). Big Ball of Mud. *Pattern Languages of Programs (PLoP '97)*. http://www.laputan.org/mud/
32. Fielding, R. T. (2000). *Architectural Styles and the Design of Network-based Software Architectures*. Tesis doctoral, University of California, Irvine. Capítulo 5 (REST). https://ics.uci.edu/~fielding/pubs/dissertation/top.htm
33. GraphQL Foundation. *GraphQL Specification*. https://spec.graphql.org/
34. gRPC Authors. *gRPC Documentation: Introduction and Core concepts*. https://grpc.io/docs/
35. Pritchett, D. (2008). BASE: An ACID Alternative. *ACM Queue*, 6(3), 48–55. https://doi.org/10.1145/1394127.1394128
36. Rose, S., Borchert, O., Mitchell, S. y Connelly, S. (2020). *Zero Trust Architecture* (NIST SP 800-207). National Institute of Standards and Technology. https://doi.org/10.6028/NIST.SP.800-207
37. Kindervag, J. (2010). *No More Chewy Centers: Introducing the Zero Trust Model of Information Security*. Forrester Research.
38. Microsoft. *Zero Trust guidance center* (principios: verificar explícitamente, mínimo privilegio, asumir la brecha). https://learn.microsoft.com/security/zero-trust/
39. Lewis, P., Perez, E., Piktus, A. et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. *Advances in Neural Information Processing Systems 33 (NeurIPS 2020)*. https://arxiv.org/abs/2005.11401
40. Hu, E. J., Shen, Y., Wallis, P. et al. (2021). LoRA: Low-Rank Adaptation of Large Language Models. https://arxiv.org/abs/2106.09685
41. Brown, T. B., Mann, B., Ryder, N. et al. (2020). Language Models are Few-Shot Learners. *NeurIPS 2020*. https://arxiv.org/abs/2005.14165
42. Cybersecurity and Infrastructure Security Agency (CISA) (2023). *Modelo de madurez de confianza cero*, versión 2.0 (abril de 2023), traducción oficial al español. TLP:CLEAR (divulgación no limitada; obra del gobierno de EE. UU.). https://www.cisa.gov/sites/default/files/2024-05/zero_trust_maturity_model_v2_508%20%281%29_ES.pdf
43. "Norma ISO/IEC 25000". *Revista Tecnología, Investigación y Academia (TIA)*, Universidad Distrital Francisco José de Caldas, Vol. 3, No. 2 (julio-diciembre 2015), pp. 26-32. ISSN 2344-8288. Revista de acceso abierto. https://revistas.udistrital.edu.co/index.php/tia/article/download/8373/11349
44. Reynoso, C. y Kicillof, N. (2004). *Introducción a la Arquitectura de Software* (compilación). Universidad de Buenos Aires. © Carlos Reynoso, 2004. Compilación en PDF distribuida gratuitamente por OpenLibro (`introduccion-a-la-arquitectura-de-software.pdf`). Reúne cuatro documentos (las páginas son las del PDF):
    - Reynoso, C. B. *Introducción a la Arquitectura de Software*, versión 1.0, marzo de 2004, Universidad de Buenos Aires (págs. 1–42).
    - Reynoso, C. y Kicillof, N. *Estilos y Patrones en la Estrategia de Arquitectura de Microsoft*, versión 1.0, marzo de 2004, Universidad de Buenos Aires (págs. 43–115).
    - Reynoso, C. y Kicillof, N. *Lenguajes de Descripción de Arquitectura (ADL)*, versión 1.0, marzo de 2004, Universidad de Buenos Aires (págs. 116–166).
    - Reynoso, C. *Métodos Heterodoxos en Desarrollo de Software*, versión 1.0, abril de 2004, Universidad de Buenos Aires; revisión técnica de N. Kicillof (págs. 167–245).

    Se incluye sin modificaciones y con atribución completa a sus autores, con fines académicos y sin ánimo de lucro. Si el titular de los derechos solicita su retiro, se eliminará del repositorio.
