"""
Script ``eval/verify_temario.py`` — Verificación de cobertura del temario ampliado (DeepSeek real).

Ejecuta 12 preguntas del temario a través del agente completo (Agent.answer) y comprueba,
para cada una: que el documento nuevo esperado aparece en el top-4 del RAG, que la respuesta
lo cita y que el agente NO responde "el corpus no cubre".

IMPORTANTE: estas 12 preguntas se usaron para DEPURAR la ampliación del corpus (revelaron
que el clasificador mandaba Zero Trust a "directo" y que la lista de las 8 características
de ISO 25010 estaba repartida en 8 subsecciones). No son una evaluación ciega: la
evaluación formal del RAG sigue siendo eval/evaluate_rag.py.

Ejecutar:  python -m eval.verify_temario   (≈ 24 llamadas a DeepSeek)
Salida:    eval/results/temario_cobertura.md
"""

import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
logging.disable(logging.WARNING)
from src.router import build_agent  # noqa: E402

QUESTIONS = [
    ("¿Qué diferencia hay entre una vista y un punto de vista según ISO/IEC/IEEE 42010?", "fundamentos_arquitectura_ieee"),
    ("¿Qué es un requerimiento arquitectónicamente significativo y qué columnas tiene una matriz ASR?", "fundamentos_arquitectura_ieee"),
    ("¿Cuáles son las subcaracterísticas de la fiabilidad en ISO/IEC 25010?", "calidad_iso25010_utility_tree"),
    ("¿Cuáles son las 8 características de calidad de la norma ISO 25010?", "calidad_iso25010_utility_tree"),
    ("Explica los cuatro niveles del árbol de utilidad y la tupla de importancia y dificultad", "calidad_iso25010_utility_tree"),
    ("¿Qué secciones debe tener un ADR?", "calidad_iso25010_utility_tree"),
    ("¿Qué es el estilo de tuberías y filtros y cuándo no conviene usarlo?", "estilos_patrones_arquitectonicos"),
    ("¿Qué responsabilidad tiene el controlador en MVC?", "estilos_patrones_arquitectonicos"),
    ("¿Cuándo usar gRPC en lugar de REST o GraphQL?", "monolitos_microservicios_ddd"),
    ("¿Qué significa BASE frente a ACID?", "monolitos_microservicios_ddd"),
    ("¿Cuáles son los tres principios de Zero Trust?", "seguridad_zerotrust_ia_rag"),
    ("¿Cuándo conviene RAG y cuándo fine-tuning?", "seguridad_zerotrust_ia_rag"),
]


def main() -> None:
    """Ejecuta la verificación (solo al correr el script; importar el módulo no llama a DeepSeek)."""
    agent = build_agent()
    rows = []
    for question, expected_doc in QUESTIONS:
        t = agent.answer(question, user_id="verificacion-temario").trace
        top_docs = [s["source"].split("/")[-1].removesuffix(".md") for s in t.rag_sources]
        hit = expected_doc in top_docs
        rank = top_docs.index(expected_doc) + 1 if hit else None
        no_cubre = "no cubre" in t.response.lower()
        cites_expected = expected_doc in t.response
        rows.append({"q": question, "category": t.category, "route": t.route_taken, "rank": rank,
                     "no_cubre": no_cubre, "cita_doc_nuevo": cites_expected, "error": t.error,
                     "top1": f"{top_docs[0]} | {t.rag_sources[0]['page'][:45]}" if top_docs else "-"})
        print(f"{'OK ' if hit else 'MISS'} rank={rank} {t.category:10} no_cubre={no_cubre!s:5} cita={cites_expected!s:5} | {question[:62]}")
    print("recuperado en top-4:", sum(r["rank"] is not None for r in rows), "/", len(rows))
    print("respuestas con 'no cubre':", sum(r["no_cubre"] for r in rows), "/", len(rows))
    print("respuestas que citan el documento nuevo:", sum(r["cita_doc_nuevo"] for r in rows), "/", len(rows))
    out = ["# Verificación de cobertura del temario ampliado", "",
           "Corrida real con DeepSeek a través de `Agent.answer` (`python -m eval.verify_temario`).",
           "Estas preguntas se usaron para depurar la ampliación del corpus: **no es una evaluación ciega** (ver docstring).", "",
           f"**Recuperadas en el top-4: {sum(r['rank'] is not None for r in rows)}/{len(rows)} · "
           f"Respuestas con \"no cubre\": {sum(r['no_cubre'] for r in rows)}/{len(rows)} · "
           f"Citan el documento nuevo: {sum(r['cita_doc_nuevo'] for r in rows)}/{len(rows)}**", "",
           "| Pregunta | Categoría | Ruta | Posición del doc. esperado | ¿\"No cubre\"? | Top-1 recuperado |",
           "|----------|-----------|------|----------------------------|---------------|------------------|"]
    for r in rows:
        out.append(f"| {r['q']} | {r['category']} | {r['route']} | {r['rank'] or '—'} | {'sí' if r['no_cubre'] else 'no'} | {r['top1']} |")
    (ROOT / "eval" / "results").mkdir(parents=True, exist_ok=True)
    (ROOT / "eval" / "results" / "temario_cobertura.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    if len(sys.argv) > 1:
        json.dump(rows, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
