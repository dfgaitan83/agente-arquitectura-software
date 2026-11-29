"""Pruebas de ``eval/metrics.py`` (funciones puras de evaluación)."""

from types import SimpleNamespace

import pytest

from eval.evaluate_rag import to_markdown as rag_markdown
from eval.metrics import (
    LeakageReport,
    classify_citations,
    extract_citations,
    find_rank,
    has_telegram_format,
    normalize_text,
    score_answer,
    section_key,
    summarize_ranks,
)


def chunk(source, page):
    return SimpleNamespace(source=source, page=page)


RETRIEVED = [chunk("a.md", "Sección 1: Uno"), chunk("adr/b.md", "Sección 3: Tres")]
GOOD_RAG = ("Texto " * 90 + "[Fuente: a.md, Sección 1: Uno] y [Fuente: b.md, Sección 3: Tres]\n\nFuentes: a.md, b.md")


class TestRetrievalMetrics:
    def test_find_rank_returns_first_matching_position(self):
        expected = [{"source": "adr/b.md", "page": "Sección 3: Tres"}]
        assert find_rank(RETRIEVED, expected) == 2
        assert find_rank(RETRIEVED, [{"source": "x.md", "page": "Sección 1: Uno"}]) is None

    def test_summarize_ranks(self):
        summary = summarize_ranks([1, 2, None, 4])
        assert (summary.total, summary.hits) == (4, 3)
        assert summary.hit_rate == pytest.approx(0.75)
        assert summary.mrr == pytest.approx((1 + 0.5 + 0.25) / 4)

    def test_summarize_empty(self):
        assert summarize_ranks([]).hit_rate == 0.0

    def test_rag_markdown_report_lists_hits_and_misses(self):
        rows = [{"id": "RAG-01", "question": "q", "expected": [{"source": "a.md", "page": "Sección 1: Uno"}],
                 "rank": None, "retrieved": [{"source": "b.md", "page": "Sección 2: Dos", "score": 0.5}]}]
        report = rag_markdown(rows, k=4)
        assert "Hit Rate @ 4: 0/1" in report and "**RAG-01** recuperó" in report


class TestCitations:
    def test_extract_citations(self):
        assert extract_citations("x [Fuente: a.md, Sección 1: Uno] y") == [("a.md", "Sección 1: Uno")]

    def test_section_key_normalizes_label(self):
        assert section_key("Sección 4: Circuit Breaker (cortocircuito)") == "sección 4"
        assert section_key("Página 12") == "página 12"

    def test_valid_and_invalid_citations_ignore_folder_and_title_variants(self):
        text = "[Fuente: a.md, Sección 1] [Fuente: adr/b.md, Sección 3: otro título] [Fuente: c.md, Sección 1]"
        assert classify_citations(text, RETRIEVED) == (2, 1)


class TestRubric:
    def test_perfect_rag_answer_scores_5(self):
        result = score_answer(GOOD_RAG, "RAG", RETRIEVED)
        assert result.score == 5 and result.failed() == []

    def test_invented_citation_fails_c2(self):
        text = GOOD_RAG.replace("Sección 3: Tres", "Sección 9: Inventada")
        result = score_answer(text, "RAG", RETRIEVED)
        assert result.criteria["C2_fidelidad"] is False and result.invalid_citations == 1

    def test_no_valid_citation_fails_c1(self):
        result = score_answer("Texto " * 90 + "\nFuentes: nada", "RAG", RETRIEVED)
        assert result.criteria["C1_anclaje"] is False

    def test_length_and_format_criteria(self):
        result = score_answer("# Título\n**corto**", "RAG", RETRIEVED)
        assert not result.criteria["C4_extension"] and not result.criteria["C5_formato"]
        assert not result.criteria["C3_fuentes"]

    def test_calculation_requires_exact_numbers_accepting_decimal_comma(self):
        output = {"availability": 0.9999, "availability_percent": 99.99,
                  "downtime_hours_per_year": 0.876, "downtime_minutes_per_year": 52.56}
        text = "Disponibilidad 99,99 % y 52,56 minutos al año. " + "palabra " * 80 + "\nFuentes: herramienta"
        result = score_answer(text, "HERRAMIENTA", tool_output=output)
        assert result.criteria["C1_anclaje"] and result.criteria["C2_fidelidad"]
        assert not score_answer("Disponibilidad 99.9 %", "HERRAMIENTA", tool_output=output).criteria["C1_anclaje"]

    @pytest.mark.parametrize("text, ok", [("- viñeta\ntexto", True), ("| a | b |", False), ("## Título", False)])
    def test_telegram_format(self, text, ok):
        assert has_telegram_format(text) is ok


class TestLeakage:
    def test_normalize_text(self):
        assert normalize_text("¿Qué es CQRS?") == "que es cqrs"

    @pytest.mark.parametrize("literal, jac, cos, leak", [
        (True, 0.1, 0.1, True), (False, 0.5, 0.1, True), (False, 0.1, 0.9, True), (False, 0.49, 0.89, False)])
    def test_leak_thresholds(self, literal, jac, cos, leak):
        assert LeakageReport("X", literal, jac, "E1", cos, "E2").is_leak is leak


# ---------------------------------------------------------------------------
# eval/compare_fewshot.py con dobles de prueba (sin DeepSeek ni modelo)
# ---------------------------------------------------------------------------
class TestCompareFewshotScript:
    @staticmethod
    def _agent(answers):
        import json as _json

        from src.fewshot import FewShotSelector
        from src.rag import RetrievedChunk
        from src.router import Agent
        from src.traces import TraceLogger
        from tests.test_router import FakeLLM, FakeRetriever

        chunks = [RetrievedChunk("t", "a.md", "Sección 1: Uno", "T", 0.7)]
        classification = _json.dumps({"categoria": "patron", "operacion": None, "parametros": {}})
        llm = FakeLLM(classification, *answers)
        return Agent(llm, FakeRetriever(chunks), FewShotSelector([]), TraceLogger(None)), llm

    def test_run_item_generates_twice_from_the_same_plan(self):
        from eval.compare_fewshot import run_item
        from src.fewshot import Example, FewShotSelector

        good = "palabra " * 90 + "[Fuente: a.md, Sección 1: Uno]\nFuentes: a.md"
        agent, llm = self._agent([good, good])
        selector = FewShotSelector([Example("PAT-001", "patron", "¿Qué es CQRS?", "resp")])

        row = run_item(agent, selector, {"id": "CMP-X", "question": "¿CQRS?", "expected_category": "patron"}, 3)

        assert len(llm.calls) == 3  # 1 clasificación + 2 generaciones
        sin, con = llm.calls[1]["messages"], llm.calls[2]["messages"]
        assert sin[-1] == con[-1] and sin[0] == con[0]  # mismo system y mismo mensaje final
        assert len(con) == len(sin) + 2                  # solo cambian los ejemplos
        assert row["sin_fewshot"]["score"] == row["con_fewshot"]["score"] == 5
        assert row["fewshot_ids"] == ["PAT-001"]

    def test_reports_render_tables(self):
        from eval.compare_fewshot import answers_markdown, to_markdown

        cond = {"text": "t", "error": None, "score": 4, "words": 90, "valid_citations": 1,
                "invalid_citations": 0, "failed": ["C4_extension"],
                "criteria": {"C1_anclaje": True, "C4_extension": False}}
        rows = [{"id": "CMP-01", "question": "q", "expected_category": "patron", "category": "conceptual",
                 "route": "RAG", "fewshot_ids": [], "sin_fewshot": cond, "con_fewshot": {**cond, "score": 5}}]
        leaks = [LeakageReport("CMP-01", False, 0.1, "E1", 0.5, "E2")]
        report = to_markdown(rows, leaks)
        assert "| CMP-01 | patron → **conceptual** | RAG | — | 4/5 | 5/5 | +1 |" in report
        assert "✅ no" in report
        assert "### Con few-shot — 5/5" in answers_markdown(rows)

    def test_check_leakage_detects_literal_copy(self):
        from eval.compare_fewshot import check_leakage
        from src.fewshot import Example

        examples = [Example("E1", "patron", "¿Qué es CQRS?", "a"), Example("E2", "patron", "Saga", "b")]
        vectors = {"CQRS": [1.0, 0.0, 0.0], "Saga": [0.0, 1.0, 0.0]}
        fake_embed = lambda texts: [next((v for k, v in vectors.items() if k in t), [0.0, 0.0, 1.0])  # noqa: E731
                                    for t in texts]
        dataset = [{"id": "T1", "question": "¿qué es CQRS?"}, {"id": "T2", "question": "Patrón bulkhead"}]

        reports = check_leakage(dataset, examples, fake_embed)

        assert reports[0].literal_match and reports[0].is_leak
        assert not reports[1].is_leak
