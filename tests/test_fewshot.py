"""Pruebas de ``src/fewshot.py``: carga y validación del banco + selección por modo."""

import json

import pytest

from src.fewshot import Example, FewShotSelector, jaccard, load_examples, _tokens

BANK = [
    {"id": "PAT-001", "category": "patron", "question": "¿Qué es el patrón Circuit Breaker?", "answer": "a"},
    {"id": "PAT-002", "category": "patron", "question": "¿Qué es CQRS?", "answer": "b"},
    {"id": "PAT-003", "category": "patron", "question": "Saga por orquestación", "answer": "c"},
    {"id": "CON-001", "category": "conceptual", "question": "¿Qué es el circuit breaker como táctica?", "answer": "d"},
]


@pytest.fixture
def bank_file(tmp_path):
    path = tmp_path / "examples.json"
    path.write_text(json.dumps(BANK, ensure_ascii=False), encoding="utf-8")
    return path


class TestLoadExamples:
    def test_loads_valid_examples(self, bank_file):
        examples = load_examples(bank_file)
        assert len(examples) == 4 and isinstance(examples, tuple)
        assert examples[0] == Example("PAT-001", "patron", "¿Qué es el patrón Circuit Breaker?", "a")

    def test_missing_file_returns_empty(self, tmp_path):
        assert load_examples(tmp_path / "no.json") == ()

    @pytest.mark.parametrize("content", ["{no json", '{"id": 1}'])
    def test_invalid_json_or_not_a_list_returns_empty(self, tmp_path, content):
        path = tmp_path / "bad.json"
        path.write_text(content, encoding="utf-8")
        assert load_examples(path) == ()

    def test_skips_incomplete_and_duplicate_examples(self, tmp_path):
        data = BANK[:1] + [BANK[0], {"id": "X", "category": "patron"}, "texto", {**BANK[1], "answer": "  "}]
        path = tmp_path / "e.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        assert [e.id for e in load_examples(path)] == ["PAT-001"]


class TestSelector:
    def test_category_mode_filters_by_category_and_ranks_by_overlap(self, bank_file):
        selector = FewShotSelector(load_examples(bank_file))
        selected = selector.select("Explícame el circuit breaker", "patron", n=2)
        assert [e.id for e in selected] == ["PAT-001", "PAT-002"]  # PAT-002/003 empatan en 0 → orden por id
        assert all(e.category == "patron" for e in selected)

    def test_never_returns_examples_from_other_categories(self, bank_file):
        selected = FewShotSelector(load_examples(bank_file)).select("circuit breaker táctica", "conceptual", 3)
        assert [e.id for e in selected] == ["CON-001"]

    def test_unknown_category_or_zero_n_returns_empty(self, bank_file):
        selector = FewShotSelector(load_examples(bank_file))
        assert selector.select("x", "tradeoff", 3) == []
        assert selector.select("x", "patron", 0) == []

    def test_none_mode_returns_empty(self, bank_file):
        assert FewShotSelector(load_examples(bank_file), mode="ninguno").select("CQRS", "patron", 3) == []

    def test_cosine_mode_uses_embeddings(self, bank_file):
        def fake_embed(texts):
            # Vector [1, 0] para textos con "saga", [0, 1] para el resto.
            return [[1.0, 0.0] if "saga" in t.lower() else [0.0, 1.0] for t in texts]

        selector = FewShotSelector(load_examples(bank_file), mode="coseno", embed=fake_embed)
        assert selector.select("¿Cómo funciona una saga?", "patron", 1)[0].id == "PAT-003"

    def test_invalid_mode_or_missing_embed_raises(self):
        with pytest.raises(ValueError):
            FewShotSelector([], mode="aleatorio")
        with pytest.raises(ValueError):
            FewShotSelector([], mode="coseno")

    def test_count_by_category(self, bank_file):
        counts = FewShotSelector(load_examples(bank_file)).count_by_category()
        assert counts == {"patron": 3, "conceptual": 1}


class TestTextHelpers:
    def test_tokens_remove_accents_stopwords_and_punctuation(self):
        assert _tokens("¿Qué es la Disponibilidad?") == frozenset({"disponibilidad"})

    def test_jaccard(self):
        assert jaccard(frozenset("ab"), frozenset("bc")) == pytest.approx(1 / 3)
        assert jaccard(frozenset(), frozenset()) == 0.0
