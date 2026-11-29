"""
Pruebas de calidad del banco few-shot ``data/examples.json``.

Estas pruebas nacieron de un hallazgo de la Fase 5: las respuestas de cálculo del
banco tenían 37–63 palabras, por debajo del mínimo de 80 que exige el system
prompt, y el few-shot "enseñaba" al modelo a incumplirlo. Ahora cualquier ejemplo
que contradiga las reglas del generador hace fallar pytest.
"""

import json
from pathlib import Path

import pytest

from eval.metrics import MAX_WORDS, MIN_WORDS, extract_citations, has_telegram_format, word_count
from src.calculator import execute
from src.fewshot import _tokens, jaccard, load_examples
from src.rag import load_corpus

ROOT = Path(__file__).resolve().parent.parent
BANK = json.loads((ROOT / "data" / "examples.json").read_text(encoding="utf-8"))
COMPARE = json.loads((ROOT / "eval" / "eval_compare_dataset.json").read_text(encoding="utf-8"))
CATEGORIES = ("conceptual", "patron", "calculo", "tradeoff")


@pytest.fixture(scope="module")
def corpus_labels():
    """Conjunto (archivo, etiqueta de sección) exactamente como los produce src/rag.py."""
    sections, _ = load_corpus(ROOT / "data" / "corpus")
    return {(s.source, s.page) for s in sections}


def test_bank_has_exactly_25_per_technical_category():
    counts = {c: sum(e["category"] == c for e in BANK) for c in CATEGORIES}
    assert counts == {c: 25 for c in CATEGORIES}
    assert len(BANK) == 100


def test_ids_are_unique_and_loader_accepts_all():
    assert len({e["id"] for e in BANK}) == 100
    assert len(load_examples(ROOT / "data" / "examples.json")) == 100


@pytest.mark.parametrize("example", BANK, ids=[e["id"] for e in BANK])
def test_every_answer_follows_generator_format_rules(example):
    answer = example["answer"]
    assert MIN_WORDS <= word_count(answer) <= MAX_WORDS
    assert has_telegram_format(answer)
    assert answer.rstrip().splitlines()[-1].startswith("Fuentes:")


@pytest.mark.parametrize("example", [e for e in BANK if e["category"] != "calculo"],
                         ids=[e["id"] for e in BANK if e["category"] != "calculo"])
def test_every_citation_exists_verbatim_in_corpus(example, corpus_labels):
    citations = extract_citations(example["answer"])
    assert citations, "los ejemplos de contenido deben citar el corpus"
    for source, page in citations:
        assert (source, page) in corpus_labels, f"cita inexistente: {source} | {page}"


@pytest.mark.parametrize("example", [e for e in BANK if e["category"] == "calculo"],
                         ids=[e["id"] for e in BANK if e["category"] == "calculo"])
def test_calculation_answers_contain_exact_tool_output(example):
    call = example["tool_call"]
    output = execute(call["operation"], call["params"]).output
    assert str(output["availability"]) in example["answer"]
    assert str(output["downtime_hours_per_year"]) in example["answer"]


def test_no_lexical_leakage_against_compare_dataset():
    """Ninguna pregunta de prueba coincide literalmente ni comparte >= 50 % de vocabulario."""
    bank_tokens = [_tokens(e["question"]) for e in BANK]
    for item in COMPARE:
        tokens = _tokens(item["question"])
        assert max(jaccard(tokens, t) for t in bank_tokens) < 0.5, item["id"]
