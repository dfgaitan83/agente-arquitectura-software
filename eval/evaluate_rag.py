"""
Script ``eval/evaluate_rag.py`` — Hit Rate @ k del sistema RAG.

Qué mide:
    Para cada una de las 18 preguntas de ``eval/eval_rag_dataset.json`` se ejecuta
    la búsqueda REAL (ChromaDB + all-MiniLM-L6-v2, la misma de producción) y se
    comprueba si alguna de las secciones esperadas (documento + sección exacta)
    aparece entre los k = 4 fragmentos recuperados.

    - Hit Rate @ 4 = aciertos / preguntas.
    - MRR @ 4      = promedio de 1/posición del primer acierto.

    No usa el LLM: evalúa solo la recuperación, aislada de la generación.

Salidas (eval/results/):
    - rag_eval.md   : tabla Markdown lista para el informe.
    - rag_eval.json : resultados detallados (top-k con scores) para auditoría.

Ejecutar:  python -m eval.evaluate_rag [--k 4]
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from eval.metrics import find_rank, summarize_ranks  # noqa: E402

DATASET = ROOT / "eval" / "eval_rag_dataset.json"
RESULTS_DIR = ROOT / "eval" / "results"


def _short(source: str) -> str:
    """Nombre corto del documento para la tabla."""
    return source.split("/")[-1].removesuffix(".md")


def evaluate(index, dataset: list[dict], k: int) -> list[dict]:
    """Ejecuta la búsqueda para cada pregunta y registra la posición del acierto."""
    rows = []
    for item in dataset:
        results = index.search(item["question"], top_k=k)
        rows.append({
            "id": item["id"],
            "question": item["question"],
            "expected": item["expected"],
            "rank": find_rank(results, item["expected"]),
            "retrieved": [r.to_trace() for r in results],
        })
    return rows


def to_markdown(rows: list[dict], k: int) -> str:
    """Construye el informe Markdown con la tabla por pregunta y el resumen."""
    summary = summarize_ranks([r["rank"] for r in rows])
    lines = [
        f"# Evaluación del RAG — Hit Rate @ k={k}",
        "",
        f"- Fecha: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
        "- Recuperador: ChromaDB (coseno) + all-MiniLM-L6-v2, chunks de 800/150 por sección",
        f"- Preguntas: {summary.total} (`eval/eval_rag_dataset.json`)",
        "- Criterio de acierto: el documento **y** la sección esperados aparecen en el top-k",
        "",
        f"**Hit Rate @ {k}: {summary.hits}/{summary.total} = {summary.hit_rate:.1%}** · "
        f"**MRR @ {k}: {summary.mrr:.3f}**",
        "",
        "| ID | Pregunta | Sección esperada | Top-1 recuperado (score) | Posición | Hit |",
        "|----|----------|------------------|--------------------------|----------|-----|",
    ]
    for row in rows:
        expected = " o ".join(f"{_short(e['source'])} — {e['page']}" for e in row["expected"])
        top = row["retrieved"][0] if row["retrieved"] else None
        top_txt = f"{_short(top['source'])} — {top['page']} ({top['score']:.2f})" if top else "—"
        rank = row["rank"] if row["rank"] is not None else "—"
        lines.append(f"| {row['id']} | {row['question']} | {expected} | {top_txt} | {rank} | "
                     f"{'✅' if row['rank'] else '❌'} |")
    misses = [r for r in rows if r["rank"] is None]
    lines += ["", "## Fallos", ""]
    if not misses:
        lines.append("Ninguno.")
    for row in misses:
        got = ", ".join(f"{_short(r['source'])} — {r['page']} ({r['score']:.2f})" for r in row["retrieved"])
        lines.append(f"- **{row['id']}** recuperó: {got}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada: indexa si hace falta, evalúa y exporta resultados."""
    from src.config import settings
    from src.rag import RagIndex

    logging.basicConfig(level=logging.WARNING)
    parser = argparse.ArgumentParser(description="Hit Rate @ k del RAG.")
    parser.add_argument("--k", type=int, default=settings.rag_top_k)
    args = parser.parse_args(argv)

    dataset = json.loads(DATASET.read_text(encoding="utf-8"))
    index = RagIndex.from_settings()
    if index.count() == 0:
        index.ingest(settings.corpus_path)

    rows = evaluate(index, dataset, args.k)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (RESULTS_DIR / "rag_eval.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
    report = to_markdown(rows, args.k)
    (RESULTS_DIR / "rag_eval.md").write_text(report, encoding="utf-8")

    summary = summarize_ranks([r["rank"] for r in rows])
    print(f"Hit Rate @ {args.k}: {summary.hits}/{summary.total} = {summary.hit_rate:.1%} | MRR: {summary.mrr:.3f}")
    print(f"Informe: {(RESULTS_DIR / 'rag_eval.md').relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
