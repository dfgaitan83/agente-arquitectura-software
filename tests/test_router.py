"""
Pruebas del pipeline ``src/router.py`` SIN llamar a la API de DeepSeek.

Estrategia: se inyectan dobles de prueba en ``Agent``:
    - ``FakeLLM``: devuelve respuestas programadas y guarda cada llamada, para
      verificar temperatura, modo JSON y el contenido exacto del prompt.
    - ``FakeRetriever``: devuelve fragmentos fijos en lugar de consultar ChromaDB.
La calculadora y el selector few-shot son los reales.
"""

import json
from pathlib import Path

import pytest

from src.fewshot import Example, FewShotSelector
from src.rag import RetrievedChunk
from src.router import (
    CLASSIFIER_TEMPERATURE,
    FALLBACK_CATEGORY,
    GENERATOR_TEMPERATURE,
    MAX_QUERY_CHARS,
    Agent,
    LLMError,
    build_fewshot_messages,
    classify,
    parse_classification,
)
from src.prompts import FALLBACK_DIRECT_MESSAGE, FALLBACK_ERROR_MESSAGE
from src.traces import TraceLogger


class FakeLLM:
    """LLM falso: devuelve (o lanza) las respuestas en el orden programado."""

    def __init__(self, *responses):
        self._responses = list(responses)
        self.calls = []

    def complete(self, messages, temperature, max_tokens, json_mode=False):
        self.calls.append(
            {"messages": messages, "temperature": temperature, "max_tokens": max_tokens, "json_mode": json_mode}
        )
        response = self._responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response


class FakeRetriever:
    """RAG falso con fragmentos fijos; registra las consultas recibidas."""

    def __init__(self, chunks=None, error=None):
        self._chunks = chunks or []
        self._error = error
        self.queries = []

    def search(self, query, top_k=4):
        self.queries.append((query, top_k))
        if self._error:
            raise self._error
        return self._chunks[:top_k]


CHUNKS = [
    RetrievedChunk("El circuit breaker tiene tres estados.", "patrones.md", "Sección 4: Circuit Breaker", "T", 0.71),
    RetrievedChunk("Combinar con timeouts.", "patrones.md", "Sección 5: Retry", "T", 0.55),
]
EXAMPLES = [
    Example("PAT-001", "patron", "¿Qué es el patrón circuit breaker?", "Respuesta ejemplo CB"),
    Example("PAT-002", "patron", "¿Qué es CQRS?", "Respuesta ejemplo CQRS"),
    Example("PAT-003", "patron", "¿Saga o 2PC?", "Respuesta ejemplo saga"),
    Example("PAT-004", "patron", "¿Cuándo usar bulkhead?", "Respuesta ejemplo bulkhead"),
    Example("CAL-001", "calculo", "Dos servidores en paralelo de 99 %", "Respuesta ejemplo cálculo"),
    Example("CON-001", "conceptual", "¿Qué es la disponibilidad?", "Respuesta ejemplo conceptual"),
]


def _json(category, operation=None, params=None):
    return json.dumps({"categoria": category, "operacion": operation, "parametros": params or {}, "razon": "r"})


@pytest.fixture
def trace_path(tmp_path):
    return tmp_path / "logs" / "traces.jsonl"


def make_agent(llm, trace_path, retriever=None, examples=EXAMPLES, mode="categoria"):
    return Agent(
        llm=llm,
        retriever=retriever or FakeRetriever(CHUNKS),
        selector=FewShotSelector(examples, mode=mode),
        tracer=TraceLogger(trace_path),
        top_k=4,
        fewshot_n=3,
    )


def read_traces(path: Path):
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


# ---------------------------------------------------------------------------
# Etapa 1: parse_classification (función pura)
# ---------------------------------------------------------------------------
class TestParseClassification:
    @pytest.mark.parametrize("category", ["conceptual", "patron", "calculo", "tradeoff", "directo"])
    def test_accepts_the_five_categories(self, category):
        assert parse_classification(_json(category)).category == category

    def test_extracts_operation_and_params_for_calculation(self):
        result = parse_classification(_json("calculo", "serie", {"availabilities": [0.99, 0.999]}))
        assert result.operation == "serie"
        assert result.params == {"availabilities": [0.99, 0.999]}
        assert result.is_fallback is False

    def test_tolerates_code_fences_and_surrounding_text(self):
        raw = 'Aquí va:\n```json\n{"categoria": "PATRON", "operacion": null}\n```'
        result = parse_classification(raw)
        assert result.category == "patron" and result.operation is None

    @pytest.mark.parametrize("raw", ["", "no es json", "{malformado", "[1, 2]", None])
    def test_invalid_json_falls_back(self, raw):
        result = parse_classification(raw)
        assert result.category == FALLBACK_CATEGORY and result.is_fallback

    def test_unknown_category_falls_back(self):
        result = parse_classification(_json("filosofia"))
        assert result.is_fallback and "filosofia" in result.reason

    def test_null_string_operation_and_non_dict_params_are_normalized(self):
        raw = json.dumps({"categoria": "calculo", "operacion": "null", "parametros": [1, 2]})
        result = parse_classification(raw)
        assert result.operation is None and result.params == {}


class TestClassify:
    def test_uses_temperature_zero_and_json_mode(self):
        llm = FakeLLM(_json("conceptual"))
        classify(llm, "¿Qué es un atributo de calidad?")
        call = llm.calls[0]
        assert call["temperature"] == CLASSIFIER_TEMPERATURE == 0.0
        assert call["json_mode"] is True
        assert call["messages"][-1] == {"role": "user", "content": "¿Qué es un atributo de calidad?"}
        assert "json" in call["messages"][0]["content"]  # Requisito de DeepSeek para json_object.

    def test_llm_error_falls_back_without_raising(self):
        result = classify(FakeLLM(LLMError("timeout")), "pregunta")
        assert result.category == FALLBACK_CATEGORY and result.is_fallback


# ---------------------------------------------------------------------------
# Etapas 2 a 5: Agent.answer
# ---------------------------------------------------------------------------
class TestRouting:
    def test_rag_route_injects_chunks_fewshot_and_traces_sources(self, trace_path):
        llm = FakeLLM(_json("patron"), "Respuesta con cita [Fuente: patrones.md, Sección 4: Circuit Breaker]")
        retriever = FakeRetriever(CHUNKS)
        agent = make_agent(llm, trace_path, retriever)

        response = agent.answer("¿Qué es el patrón circuit breaker?", user_id=42)

        assert response.trace.route_taken == "RAG"
        assert retriever.queries == [("¿Qué es el patrón circuit breaker?", 4)]
        generation = llm.calls[1]
        assert generation["temperature"] == GENERATOR_TEMPERATURE
        final_user = generation["messages"][-1]["content"]
        assert "Fuente: patrones.md | Sección 4: Circuit Breaker" in final_user
        # 3 ejemplos de la categoría "patron" → 6 mensajes few-shot entre system y user.
        assert len(generation["messages"]) == 1 + 6 + 1
        assert response.trace.fewshot_example_ids[0] == "PAT-001"  # el más parecido primero
        assert all(i.startswith("PAT") for i in response.trace.fewshot_example_ids)
        assert response.trace.rag_sources[0] == {"source": "patrones.md", "page": "Sección 4: Circuit Breaker", "score": 0.71}
        assert response.trace.tool_input_output is None

    @pytest.mark.parametrize("category", ["conceptual", "tradeoff"])
    def test_other_rag_categories_also_use_rag(self, category, trace_path):
        agent = make_agent(FakeLLM(_json(category), "ok"), trace_path)
        assert agent.answer("pregunta").trace.route_taken == "RAG"

    def test_calculation_route_uses_tool_and_skips_rag(self, trace_path):
        llm = FakeLLM(_json("calculo", "paralelo", {"availabilities": [0.99, 0.99]}), "La disponibilidad es 99.99 %")
        retriever = FakeRetriever(CHUNKS)
        agent = make_agent(llm, trace_path, retriever)

        response = agent.answer("Dos servidores de 99 % en paralelo")

        assert response.trace.route_taken == "HERRAMIENTA"
        assert retriever.queries == []  # NO se consulta el RAG
        tool = response.trace.tool_input_output
        assert tool["ok"] is True and tool["output"]["availability"] == pytest.approx(0.9999)
        assert '"availability": 0.9999' in llm.calls[1]["messages"][-1]["content"]
        assert response.trace.rag_sources == []
        assert response.trace.fewshot_example_ids == ["CAL-001"]

    def test_calculation_with_invalid_params_passes_error_to_generator(self, trace_path):
        llm = FakeLLM(_json("calculo", "serie", {"availabilities": [99.9]}), "Revisa los datos")
        response = make_agent(llm, trace_path).answer("serie de 99.9")
        tool = response.trace.tool_input_output
        assert tool["ok"] is False and "divídelo entre 100" in tool["error"]
        assert "divídelo entre 100" in llm.calls[1]["messages"][-1]["content"]

    def test_calculation_without_operation_is_handled(self, trace_path):
        llm = FakeLLM(_json("calculo", None, {}), "Faltan datos")
        response = make_agent(llm, trace_path).answer("calcula la disponibilidad")
        assert response.trace.tool_input_output["ok"] is False

    def test_direct_route_uses_neither_rag_nor_tool(self, trace_path):
        llm = FakeLLM(_json("directo"), "¡Hola!")
        retriever = FakeRetriever(CHUNKS)
        response = make_agent(llm, trace_path, retriever).answer("hola")
        assert response.trace.route_taken == "DIRECTO"
        assert retriever.queries == []
        assert response.trace.tool_input_output is None
        assert llm.calls[1]["messages"][-1]["content"] == "hola"

    def test_classifier_failure_falls_back_to_rag(self, trace_path):
        llm = FakeLLM(LLMError("caído"), "respuesta")
        response = make_agent(llm, trace_path).answer("¿Qué es CQRS?")
        assert response.trace.category == FALLBACK_CATEGORY
        assert response.trace.route_taken == "RAG"
        assert response.trace.classifier["is_fallback"] is True


class TestErrorHandling:
    def test_generator_failure_returns_friendly_message_and_logs_error(self, trace_path):
        llm = FakeLLM(_json("patron"), LLMError("RateLimitError"))
        response = make_agent(llm, trace_path).answer("¿Qué es CQRS?")
        assert response.text == FALLBACK_ERROR_MESSAGE
        assert "RateLimitError" in response.trace.error

    def test_direct_generator_failure_uses_static_greeting(self, trace_path):
        llm = FakeLLM(_json("directo"), LLMError("timeout"))
        assert make_agent(llm, trace_path).answer("hola").text == FALLBACK_DIRECT_MESSAGE

    def test_rag_failure_continues_without_context(self, trace_path):
        llm = FakeLLM(_json("conceptual"), "El corpus no cubre este punto")
        agent = make_agent(llm, trace_path, FakeRetriever(error=RuntimeError("chroma caído")))
        response = agent.answer("¿Qué es DDD?")
        assert "No se recuperaron fragmentos" in llm.calls[1]["messages"][-1]["content"]
        assert "chroma caído" in response.trace.error

    @pytest.mark.parametrize("query", ["", "   ", "x" * (MAX_QUERY_CHARS + 1)])
    def test_invalid_input_is_rejected_without_calling_llm(self, query, trace_path):
        llm = FakeLLM()
        response = make_agent(llm, trace_path).answer(query)
        assert llm.calls == []
        assert response.trace.route_taken == "DIRECTO"
        assert response.text

    def test_no_fewshot_mode_sends_no_examples(self, trace_path):
        llm = FakeLLM(_json("patron"), "ok")
        response = make_agent(llm, trace_path, mode="ninguno").answer("¿Qué es CQRS?")
        assert len(llm.calls[1]["messages"]) == 2
        assert response.trace.fewshot_example_ids == []

    def test_empty_bank_works_without_examples(self, trace_path):
        llm = FakeLLM(_json("patron"), "ok")
        response = make_agent(llm, trace_path, examples=[]).answer("¿Qué es CQRS?")
        assert response.text == "ok" and response.trace.fewshot_example_ids == []


class TestTraces:
    def test_each_answer_appends_one_jsonl_line_with_required_fields(self, trace_path):
        agent = make_agent(FakeLLM(_json("patron"), "uno", _json("directo"), "dos"), trace_path)
        agent.answer("¿Qué es CQRS?", user_id=7)
        agent.answer("gracias", user_id=7)

        traces = read_traces(trace_path)
        assert len(traces) == 2
        required = {"timestamp", "user_id", "query", "category", "route_taken", "tool_input_output",
                    "fewshot_example_ids", "rag_sources", "response", "latency_seconds"}
        assert required <= traces[0].keys()
        assert traces[0]["user_id"] == "7" and traces[1]["route_taken"] == "DIRECTO"
        assert traces[0]["latency_seconds"] >= 0

    def test_traces_preserve_accents(self, trace_path):
        make_agent(FakeLLM(_json("directo"), "¡Hola, qué tal!"), trace_path).answer("hola")
        assert "¡Hola, qué tal!" in trace_path.read_text(encoding="utf-8")


def test_build_fewshot_messages_alternates_user_and_assistant():
    messages = build_fewshot_messages(EXAMPLES[:2])
    assert [m["role"] for m in messages] == ["user", "assistant", "user", "assistant"]
    assert messages[1]["content"] == "Respuesta ejemplo CB"


# ---------------------------------------------------------------------------
# DeepSeekClient con el SDK de OpenAI simulado (sin red)
# ---------------------------------------------------------------------------
class TestDeepSeekClient:
    @staticmethod
    def _client(create):
        from types import SimpleNamespace

        from src.router import DeepSeekClient

        client = DeepSeekClient(api_key="sk-test", base_url="https://api.deepseek.com", model="deepseek-chat")
        client._client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        return client

    @staticmethod
    def _completion(content):
        from types import SimpleNamespace

        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])

    def test_sends_model_temperature_and_json_format(self):
        captured = {}

        def create(**kwargs):
            captured.update(kwargs)
            return self._completion('  {"categoria": "patron"}  ')

        result = self._client(create).complete([{"role": "user", "content": "x"}], 0.0, 100, json_mode=True)

        assert result == '{"categoria": "patron"}'
        assert captured["model"] == "deepseek-chat" and captured["temperature"] == 0.0
        assert captured["response_format"] == {"type": "json_object"}

    def test_without_json_mode_has_no_response_format(self):
        captured = {}

        def create(**kwargs):
            captured.update(kwargs)
            return self._completion("texto")

        self._client(create).complete([], 0.3, 100)
        assert "response_format" not in captured

    def test_sdk_errors_become_llm_error(self):
        import openai

        def create(**kwargs):
            raise openai.APIConnectionError(request=None)

        with pytest.raises(LLMError, match="APIConnectionError"):
            self._client(create).complete([], 0.0, 10)

    @pytest.mark.parametrize("content", [None, "   "])
    def test_empty_response_raises(self, content):
        with pytest.raises(LLMError, match="vacía"):
            self._client(lambda **kw: self._completion(content)).complete([], 0.0, 10)
