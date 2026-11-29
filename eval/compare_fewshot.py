"""
Script ``eval/compare_fewshot.py`` — Comparación CON vs. SIN few-shot dinámico.

Diseño del experimento (control de variables):
    Para cada una de las 10 preguntas de ``eval/eval_compare_dataset.json``:
      1. Se clasifica UNA sola vez (Etapa 1 real con DeepSeek).
      2. Se planifica la ruta UNA sola vez con ``Agent.plan_route`` (Etapa 2):
         los MISMOS fragmentos RAG o el MISMO resultado de la herramienta.
      3. Se genera DOS veces con el MISMO system prompt y el MISMO mensaje final:
           - SIN few-shot: [system, pregunta + contexto]
           - CON few-shot: [system, 3 ejemplos de la categoría, pregunta + contexto]
         La única variable que cambia es la presencia de los ejemplos.
      4. Ambas respuestas se califican con la rúbrica C1–C5 de ``eval/metrics.py``.

Garantía de cero fuga de datos (se verifica ANTES de gastar tokens):
    Cada pregunta de prueba se compara con las 100 preguntas de data/examples.json:
    coincidencia literal, Jaccard léxico máximo (< 0.5) y similitud coseno máxima
    de embeddings (< 0.90). Si alguna supera un umbral, el script se detiene.

Salidas (eval/results/):
    - compare_fewshot.md          : tabla comparativa + criterio + chequeo de fuga.
    - compare_fewshot_respuestas.md: las 20 respuestas completas para revisión humana.
    - compare_fewshot.json        : datos completos para auditoría.

Ejecutar:  python -m eval.compare_fewshot
"""

import argparse
import json
import logging
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.metrics import (  # noqa: E402
    LEAK_COSINE_THRESHOLD,
    LEAK_JACCARD_THRESHOLD,
    MAX_WORDS,
    MIN_WORDS,
    LeakageReport,
    normalize_text,
    score_answer,
)

DATASET = ROOT / "eval" / "eval_compare_dataset.json"
RESULTS_DIR = ROOT / "eval" / "results"


# ---------------------------------------------------------------------------
# Chequeo de fuga de datos
# ---------------------------------------------------------------------------
def check_leakage(dataset: list[dict], examples, embed) -> list[LeakageReport]:
    """Compara cada pregunta de prueba con todas las preguntas del banco few-shot."""
    from src.fewshot import _cosine, _tokens, jaccard

    bank_questions = [e.question for e in examples]
    bank_vectors = embed(bank_questions)
    bank_normalized = {normalize_text(q) for q in bank_questions}
    bank_tokens = [_tokens(q) for q in bank_questions]

    reports = []
    for item, vector in zip(dataset, embed([d["question"] for d in dataset])):
        tokens = _tokens(item["question"])
        jaccards = [jaccard(tokens, t) for t in bank_tokens]
        cosines = [_cosine(vector, v) for v in bank_vectors]
        j, c = max(range(len(jaccards)), key=jaccards.__getitem__), max(range(len(cosines)), key=cosines.__getitem__)
        reports.append(LeakageReport(
            question_id=item["id"],
            literal_match=normalize_text(item["question"]) in bank_normalized,
            max_jaccard=round(jaccards[j], 3), max_jaccard_example=examples[j].id,
            max_cosine=round(cosines[c], 3), max_cosine_example=examples[c].id,
        ))
    return reports


# ---------------------------------------------------------------------------
# Experimento
# ---------------------------------------------------------------------------
def run_item(agent, selector, item: dict, fewshot_n: int) -> dict:
    """Clasifica y planifica una vez; genera sin y con few-shot; califica ambas."""
    from src.router import build_fewshot_messages, classify

    classification = classify(agent._llm, item["question"])
    plan = agent.plan_route(item["question"], classification)
    examples = selector.select(item["question"], classification.category, fewshot_n)
    tool_output = (plan.tool_io or {}).get("output")

    conditions = {}
    for name, fewshot in (("sin_fewshot", []), ("con_fewshot", build_fewshot_messages(examples))):
        started = time.perf_counter()
        text, error = agent.generate(plan, fewshot)
        rubric = score_answer(text, plan.route, plan.chunks, tool_output)
        conditions[name] = {
            "text": text, "error": error, "latency": round(time.perf_counter() - started, 2),
            "score": rubric.score, "criteria": rubric.criteria, "failed": rubric.failed(),
            "words": rubric.words, "valid_citations": rubric.valid_citations,
            "invalid_citations": rubric.invalid_citations,
        }
    return {
        "id": item["id"], "question": item["question"],
        "expected_category": item["expected_category"], "category": classification.category,
        "route": plan.route, "fewshot_ids": [e.id for e in examples],
        "rag_sources": [c.to_trace() for c in plan.chunks], "tool_io": plan.tool_io,
        **conditions,
    }


def to_markdown(rows: list[dict], leaks: list[LeakageReport]) -> str:
    """Informe Markdown: criterio, tabla comparativa, resumen por criterio y fuga."""
    n = len(rows)
    mean = lambda key: sum(r[key]["score"] for r in rows) / n  # noqa: E731
    criteria = list(rows[0]["sin_fewshot"]["criteria"]) if rows else []
    lines = [
        "# Comparación Few-Shot dinámico: con vs. sin ejemplos",
        "",
        f"- Fecha: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC · Modelo: deepseek-chat (temperature 0.3)",
        f"- Preguntas: {n} nuevas (`eval/eval_compare_dataset.json`), sin fuga respecto a `data/examples.json`",
        "- Control: misma clasificación, mismo system prompt, mismos fragmentos RAG / mismo resultado de herramienta;"
        " la única variable es la inyección de 3 ejemplos de la misma categoría.",
        "",
        "## Criterio de evaluación (rúbrica, 1 punto por criterio, máximo 5)",
        "",
        "| Criterio | Ruta RAG | Ruta HERRAMIENTA |",
        "|----------|----------|------------------|",
        "| C1 anclaje | ≥ 1 cita `[Fuente: archivo, sección]` que coincide con un fragmento recuperado | Incluye la disponibilidad exacta de la herramienta |",
        "| C2 fidelidad | 0 citas a archivos/secciones no recuperados | Incluye el downtime exacto (horas o minutos) |",
        "| C3 fuentes | Termina con línea `Fuentes:` | Ídem |",
        f"| C4 extensión | Entre {MIN_WORDS} y {MAX_WORDS} palabras | Ídem |",
        "| C5 formato | Sin `#`, `**` ni tablas (texto plano para Telegram) | Ídem |",
        "",
        f"**Puntaje promedio: sin few-shot {mean('sin_fewshot'):.2f}/5 · con few-shot {mean('con_fewshot'):.2f}/5**",
        "",
        "| ID | Categoría (esperada → obtenida) | Ruta | Ejemplos inyectados | Sin few-shot | Con few-shot | Δ | Fallos sin → con |",
        "|----|-------------------------------|------|---------------------|--------------|--------------|---|------------------|",
    ]
    for r in rows:
        s, c = r["sin_fewshot"], r["con_fewshot"]
        cat = r["category"] if r["category"] == r["expected_category"] else f"{r['expected_category']} → **{r['category']}**"
        lines.append(
            f"| {r['id']} | {cat} | {r['route']} | {', '.join(r['fewshot_ids']) or '—'} | {s['score']}/5 | "
            f"{c['score']}/5 | {c['score'] - s['score']:+d} | {', '.join(s['failed']) or '—'} → {', '.join(c['failed']) or '—'} |"
        )
    lines += ["", "## Cumplimiento por criterio", "", "| Criterio | Sin few-shot | Con few-shot |",
              "|----------|--------------|--------------|"]
    for name in criteria:
        a = sum(r["sin_fewshot"]["criteria"][name] for r in rows)
        b = sum(r["con_fewshot"]["criteria"][name] for r in rows)
        lines.append(f"| {name} | {a}/{n} | {b}/{n} |")
    words = lambda key: sum(r[key]["words"] for r in rows) / n  # noqa: E731
    cites = lambda key: sum(r[key]["valid_citations"] for r in rows) / n  # noqa: E731
    lines += [f"| Palabras promedio | {words('sin_fewshot'):.0f} | {words('con_fewshot'):.0f} |",
              f"| Citas válidas promedio | {cites('sin_fewshot'):.1f} | {cites('con_fewshot'):.1f} |"]
    lines += ["", "## Chequeo de fuga de datos (antes de ejecutar)", "",
              f"Umbrales: literal = fuga; Jaccard ≥ {LEAK_JACCARD_THRESHOLD}; coseno ≥ {LEAK_COSINE_THRESHOLD}.", "",
              "| ID | Literal | Jaccard máx. (ejemplo) | Coseno máx. (ejemplo) | ¿Fuga? |",
              "|----|---------|------------------------|-----------------------|--------|"]
    for leak in leaks:
        lines.append(f"| {leak.question_id} | {'sí' if leak.literal_match else 'no'} | "
                     f"{leak.max_jaccard:.3f} ({leak.max_jaccard_example}) | "
                     f"{leak.max_cosine:.3f} ({leak.max_cosine_example}) | {'❌ sí' if leak.is_leak else '✅ no'} |")
    lines += ["", "Las respuestas completas están en `compare_fewshot_respuestas.md`."]
    return "\n".join(lines) + "\n"


def answers_markdown(rows: list[dict]) -> str:
    """Las 20 respuestas completas, lado a lado por pregunta, para revisión humana."""
    lines = ["# Respuestas completas: con vs. sin few-shot", ""]
    for r in rows:
        lines += [f"## {r['id']} — {r['question']}", "",
                  f"Categoría: {r['category']} · Ruta: {r['route']} · Ejemplos: {', '.join(r['fewshot_ids']) or '—'}", ""]
        for key, title in (("sin_fewshot", "Sin few-shot"), ("con_fewshot", "Con few-shot")):
            cond = r[key]
            lines += [f"### {title} — {cond['score']}/5 ({cond['words']} palabras)", "", "```text",
                      cond["text"] or f"(error: {cond['error']})", "```", ""]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Verifica fuga, ejecuta el experimento y exporta los resultados."""
    from src.config import settings
    from src.fewshot import FewShotSelector, load_examples
    from src.router import build_agent

    logging.basicConfig(level=logging.WARNING)
    parser = argparse.ArgumentParser(description="Comparación con vs. sin few-shot.")
    parser.add_argument("--only-leakage", action="store_true", help="Solo verifica la fuga de datos.")
    args = parser.parse_args(argv)

    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    agent = build_agent(fewshot_mode="categoria")
    examples = load_examples(settings.examples_path)
    leaks = check_leakage(dataset, examples, agent._retriever.embed)
    leaked = [leak for leak in leaks if leak.is_leak]
    for leak in leaks:
        print(f"{leak.question_id}: jaccard={leak.max_jaccard:.3f} ({leak.max_jaccard_example}) "
              f"coseno={leak.max_cosine:.3f} ({leak.max_cosine_example}) {'FUGA' if leak.is_leak else 'ok'}")
    if leaked:
        print(f"Se detectó fuga de datos en {[x.question_id for x in leaked]}; se aborta.")
        return 2
    if args.only_leakage:
        return 0

    selector = FewShotSelector(examples, mode="categoria")
    rows = [run_item(agent, selector, item, settings.fewshot_n) for item in dataset]

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = {"leakage": [leak.__dict__ for leak in leaks], "rows": rows}
    (RESULTS_DIR / "compare_fewshot.json").write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    (RESULTS_DIR / "compare_fewshot.md").write_text(to_markdown(rows, leaks), encoding="utf-8")
    (RESULTS_DIR / "compare_fewshot_respuestas.md").write_text(answers_markdown(rows), encoding="utf-8")

    n = len(rows)
    print(f"Puntaje promedio: sin few-shot {sum(r['sin_fewshot']['score'] for r in rows) / n:.2f}/5 | "
          f"con few-shot {sum(r['con_fewshot']['score'] for r in rows) / n:.2f}/5")
    print(f"Informe: {(RESULTS_DIR / 'compare_fewshot.md').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
