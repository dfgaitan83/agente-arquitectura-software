"""
Paquete ``eval`` — Evaluación del agente (Fase 5).

    - ``metrics``          : funciones puras de métricas (Hit Rate, MRR, rúbrica, fuga de datos).
    - ``evaluate_rag``     : Hit Rate @ k=4 del RAG sobre eval_rag_dataset.json.
    - ``compare_fewshot``  : con vs. sin few-shot dinámico sobre eval_compare_dataset.json.

Ejecutar desde la raíz del repositorio:
    python -m eval.evaluate_rag
    python -m eval.compare_fewshot
"""
