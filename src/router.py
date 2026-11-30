"""
Módulo ``router`` — Motor de decisión del agente (pipeline de 5 etapas).

Cada mensaje del usuario atraviesa, en este orden y de forma trazable:

    1. CLASIFICACIÓN   ``classify()``      deepseek-chat, temperature=0, salida JSON.
    2. ENRUTAMIENTO    ``Agent.answer()``  if / elif EXPLÍCITO:
                         calculo                      → HERRAMIENTA (src/calculator.py)
                         conceptual / patron / tradeoff → RAG (top_k = 4)
                         directo                      → DIRECTO (sin RAG ni herramienta)
    3. FEW-SHOT        ``FewShotSelector`` N = 3 ejemplos de la misma categoría.
    4. GENERACIÓN      ``Agent._generate()`` system prompt + few-shot + contexto.
    5. TRAZA           ``TraceLogger``     una línea en logs/traces.jsonl.

Decisiones de diseño:
    - NO se usa ningún framework de agentes (AgentExecutor, LangGraph...): la
      decisión es un ``if / elif`` escrito a mano para poder explicarlo línea a línea.
    - Inyección de dependencias: ``Agent`` recibe el cliente LLM, el índice RAG,
      el selector few-shot y el logger. En las pruebas se reemplazan por dobles
      falsos y pytest no gasta tokens de la API.
    - ``Agent.answer()`` NUNCA lanza excepciones: ante cualquier fallo devuelve un
      mensaje amable al usuario y deja el error registrado en la traza.

Uso por consola (prueba manual sin Telegram):
    python -m src.router "¿Qué es el patrón Circuit Breaker?"
"""

import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Protocol, Sequence

from src import calculator
from src.fewshot import Example, FewShotSelector
from src.prompts import (
    CATEGORIES,
    CATEGORY_CALCULATION,
    CATEGORY_CONCEPTUAL,
    CATEGORY_DIRECT,
    CLASSIFIER_SYSTEM_PROMPT,
    DIRECT_SYSTEM_PROMPT,
    FALLBACK_DIRECT_MESSAGE,
    FALLBACK_ERROR_MESSAGE,
    GENERATOR_SYSTEM_PROMPT,
    RAG_CATEGORIES,
    RAG_USER_TEMPLATE,
    TOOL_USER_TEMPLATE,
)
from src.rag import RetrievedChunk, format_context
from src.traces import ROUTE_DIRECT, ROUTE_RAG, ROUTE_TOOL, Trace, TraceLogger, utc_now_iso

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constantes del pipeline
# ---------------------------------------------------------------------------
CLASSIFIER_TEMPERATURE = 0.0   # Determinista: la misma pregunta → la misma categoría.
CLASSIFIER_MAX_TOKENS = 300
GENERATOR_TEMPERATURE = 0.3    # Algo de fluidez en la redacción, sin creatividad excesiva.
GENERATOR_MAX_TOKENS = 900
DIRECT_MAX_TOKENS = 200
LLM_TIMEOUT_SECONDS = 60
MAX_QUERY_CHARS = 2000         # Validación de entrada: evita prompts gigantes.
# Si el clasificador falla, se usa "conceptual": la respuesta seguirá anclada al RAG.
FALLBACK_CATEGORY = CATEGORY_CONCEPTUAL

Message = dict[str, str]
# Prefijo de cada pregunta de ejemplo. Advierte que las citas del ejemplo pertenecen a OTRO
# contexto: en la Fase 5 se observó que el modelo copiaba la cita de un ejemplo (ver GUIA).
FEWSHOT_USER_PREFIX = ("(Ejemplo resuelto: imita su estructura y estilo; sus citas corresponden a otro "
                       "contexto y NO deben reutilizarse)")


# ---------------------------------------------------------------------------
# Contratos (Protocols) de las dependencias inyectadas
# ---------------------------------------------------------------------------
class LLMError(RuntimeError):
    """Error al invocar el modelo de lenguaje (red, timeout, cuota, respuesta vacía)."""


class LLMClient(Protocol):
    """Cualquier objeto con este método puede actuar como LLM (real o falso en tests)."""

    def complete(
        self, messages: list[Message], temperature: float, max_tokens: int, json_mode: bool = False
    ) -> str: ...


class Retriever(Protocol):
    """Cualquier objeto con ``search`` puede actuar como RAG (RagIndex o un doble de prueba)."""

    def search(self, query: str, top_k: int = 4) -> list[RetrievedChunk]: ...


# ---------------------------------------------------------------------------
# Cliente real de DeepSeek (SDK oficial de OpenAI con base_url de DeepSeek)
# ---------------------------------------------------------------------------
class DeepSeekClient:
    """Adaptador de ``deepseek-chat`` que cumple el protocolo ``LLMClient``."""

    def __init__(self, api_key: str, base_url: str, model: str) -> None:
        from openai import OpenAI  # Import local: los tests no necesitan red.

        # max_retries=2: el SDK reintenta con espera exponencial errores transitorios.
        self._client = OpenAI(
            api_key=api_key, base_url=base_url, timeout=LLM_TIMEOUT_SECONDS, max_retries=2
        )
        self._model = model

    def complete(
        self, messages: list[Message], temperature: float, max_tokens: int, json_mode: bool = False
    ) -> str:
        """
        Envía la conversación al modelo y devuelve el texto de la respuesta.

        Args:
            messages: Lista de mensajes {"role": ..., "content": ...}.
            temperature: 0 para clasificar, 0.3 para redactar.
            max_tokens: Límite de tokens de la respuesta.
            json_mode: Si es True, exige un objeto JSON (``response_format``).

        Raises:
            LLMError: Si la API falla o devuelve una respuesta vacía.
        """
        import openai

        extra = {"response_format": {"type": "json_object"}} if json_mode else {}
        try:
            completion = self._client.chat.completions.create(
                model=self._model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                **extra,
            )
        except openai.OpenAIError as exc:
            raise LLMError(f"{type(exc).__name__}: {exc}") from exc
        content = completion.choices[0].message.content if completion.choices else None
        if not content or not content.strip():
            raise LLMError("El modelo devolvió una respuesta vacía.")
        return content.strip()


# ---------------------------------------------------------------------------
# Etapa 1: clasificación
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Classification:
    """
    Resultado de la Etapa 1.

    Atributos:
        category: Una de las 5 categorías.
        operation: Operación de cálculo ("serie", "paralelo", "k_de_n", "downtime") o None.
        params: Parámetros numéricos extraídos para la herramienta.
        reason: Justificación breve del clasificador.
        is_fallback: True si hubo que usar la categoría de respaldo.
        raw: Texto crudo devuelto por el LLM (para diagnóstico en la traza).
    """

    category: str
    operation: str | None = None
    params: dict[str, Any] = field(default_factory=dict)
    reason: str = ""
    is_fallback: bool = False
    raw: str = ""

    def to_trace(self) -> dict[str, Any]:
        """Resumen para el campo ``classifier`` de la traza."""
        return {
            "operation": self.operation,
            "params": dict(self.params),
            "reason": self.reason,
            "is_fallback": self.is_fallback,
        }


def parse_classification(raw: str) -> Classification:
    """
    Convierte la respuesta cruda del clasificador en una ``Classification`` validada.

    Es una función pura (sin red), por eso se prueba con muchos casos.
    Tolera bloques ```json ... ``` y texto alrededor del objeto JSON.

    Returns:
        La clasificación; si el JSON es inválido o la categoría no existe,
        devuelve la categoría de respaldo con ``is_fallback=True``.
    """
    match = re.search(r"\{.*\}", raw or "", re.DOTALL)  # Primer "{" hasta el último "}".
    try:
        data = json.loads(match.group(0)) if match else None
    except json.JSONDecodeError:
        data = None
    if not isinstance(data, dict):
        return Classification(FALLBACK_CATEGORY, reason="JSON inválido", is_fallback=True, raw=raw)

    category = str(data.get("categoria", "")).strip().lower()
    if category not in CATEGORIES:
        return Classification(
            FALLBACK_CATEGORY, reason=f"Categoría desconocida: {category!r}", is_fallback=True, raw=raw
        )

    operation = data.get("operacion")
    operation = operation.strip().lower() if isinstance(operation, str) else None
    params = data.get("parametros") if isinstance(data.get("parametros"), dict) else {}
    return Classification(
        category=category,
        operation=operation if operation not in ("", "null", "none") else None,
        params=params,
        reason=str(data.get("razon", "")),
        raw=raw,
    )


def classify(llm: LLMClient, query: str) -> Classification:
    """
    Etapa 1: pide al LLM la categoría (temperature=0, modo JSON).

    Si la llamada falla, no se interrumpe el pipeline: se usa la categoría de respaldo.
    """
    messages = [
        {"role": "system", "content": CLASSIFIER_SYSTEM_PROMPT},
        {"role": "user", "content": query},
    ]
    try:
        raw = llm.complete(messages, CLASSIFIER_TEMPERATURE, CLASSIFIER_MAX_TOKENS, json_mode=True)
    except LLMError as exc:
        logger.warning("Fallo del clasificador, se usa '%s': %s", FALLBACK_CATEGORY, exc)
        return Classification(FALLBACK_CATEGORY, reason=f"Error del LLM: {exc}", is_fallback=True)
    return parse_classification(raw)


# ---------------------------------------------------------------------------
# Etapas 3 y 4: construcción del prompt final
# ---------------------------------------------------------------------------
def build_fewshot_messages(examples: Sequence[Example]) -> list[Message]:
    """
    Convierte los ejemplos few-shot en pares de turnos usuario/asistente.

    El modelo "ve" cómo se respondieron preguntas parecidas y copia el estilo,
    la estructura y la forma de citar, sin cambiar sus pesos.
    """
    messages: list[Message] = []
    for example in examples:
        messages.append({"role": "user", "content": f"{FEWSHOT_USER_PREFIX} {example.question}"})
        messages.append({"role": "assistant", "content": example.answer})
    return messages


@dataclass(frozen=True)
class AgentResponse:
    """
    Lo que el bot necesita: el texto a enviar, la traza registrada y los fragmentos
    RAG usados (con su texto literal), para los comandos de auditoría /evidencia y
    /fuente. ``chunks`` queda vacío en las rutas HERRAMIENTA y DIRECTO.
    """

    text: str
    trace: Trace
    chunks: tuple[RetrievedChunk, ...] = ()


@dataclass(frozen=True)
class RoutePlan:
    """
    Resultado de la Etapa 2: todo lo necesario para generar, ya decidido.

    Separarlo de la generación permite que ``eval/compare_fewshot.py`` genere dos
    veces (con y sin few-shot) a partir del MISMO plan: mismo prompt y mismos
    fragmentos RAG, sin repetir la búsqueda.
    """

    route: str
    system_prompt: str
    user_content: str
    max_tokens: int
    tool_io: dict[str, Any] | None = None
    chunks: tuple[RetrievedChunk, ...] = ()
    error: str | None = None


# ---------------------------------------------------------------------------
# El agente: orquesta las 5 etapas
# ---------------------------------------------------------------------------
class Agent:
    """Pipeline completo con enrutamiento explícito."""

    def __init__(
        self,
        llm: LLMClient,
        retriever: Retriever,
        selector: FewShotSelector,
        tracer: TraceLogger,
        top_k: int = 4,
        fewshot_n: int = 3,
    ) -> None:
        self._llm = llm
        self._retriever = retriever
        self._selector = selector
        self._tracer = tracer
        self._top_k = top_k
        self._fewshot_n = fewshot_n

    def answer(self, query: str, user_id: str = "anon") -> AgentResponse:
        """
        Procesa una consulta de principio a fin. Nunca lanza excepciones.

        Args:
            query: Texto enviado por el usuario.
            user_id: Identificador del usuario de Telegram (para la traza).

        Returns:
            ``AgentResponse`` con la respuesta y la traza ya escrita en disco.
        """
        started = time.perf_counter()
        query = (query or "").strip()
        plan: RoutePlan | None = None
        examples: list[Example] = []
        error: str | None = None

        # Validación de entrada (frontera del sistema).
        if not query or len(query) > MAX_QUERY_CHARS:
            text = (
                "Escribe una pregunta sobre arquitectura de software."
                if not query
                else f"Tu mensaje es muy largo; resúmelo en menos de {MAX_QUERY_CHARS} caracteres."
            )
            classification = Classification(CATEGORY_DIRECT, reason="Entrada inválida")
            route = ROUTE_DIRECT
        else:
            # ---- Etapa 1: clasificación ------------------------------------
            classification = classify(self._llm, query)
            category = classification.category

            # ---- Etapa 3: few-shot dinámico de la misma categoría -----------
            examples = self._selector.select(query, category, self._fewshot_n)

            # ---- Etapa 2: enrutamiento explícito (if / elif) ----------------
            plan = self.plan_route(query, classification)
            route, error = plan.route, plan.error

            # ---- Etapa 4: generación ----------------------------------------
            text, generation_error = self.generate(plan, build_fewshot_messages(examples))
            if generation_error:
                error = "; ".join(e for e in (error, generation_error) if e)
                text = FALLBACK_DIRECT_MESSAGE if route == ROUTE_DIRECT else FALLBACK_ERROR_MESSAGE

        # ---- Etapa 5: traza ------------------------------------------------
        trace = Trace(
            timestamp=utc_now_iso(),
            user_id=str(user_id),
            query=query,
            category=classification.category,
            route_taken=route,
            tool_input_output=plan.tool_io if plan else None,
            fewshot_example_ids=[e.id for e in examples],
            rag_sources=[c.to_trace() for c in plan.chunks] if plan else [],
            response=text,
            latency_seconds=round(time.perf_counter() - started, 3),
            classifier=classification.to_trace(),
            error=error,
        )
        self._tracer.write(trace)
        return AgentResponse(text=text, trace=trace, chunks=plan.chunks if plan else ())

    def plan_route(self, query: str, classification: Classification) -> RoutePlan:
        """
        Etapa 2: ENRUTAMIENTO EXPLÍCITO. Decide la ruta con un ``if / elif`` y
        prepara el contexto (resultado de la herramienta o fragmentos del RAG).

        Args:
            query: Pregunta del usuario (ya validada).
            classification: Resultado de la Etapa 1.

        Returns:
            ``RoutePlan`` inmutable listo para la Etapa 4.
        """
        category = classification.category
        if category == CATEGORY_CALCULATION:
            # Ruta HERRAMIENTA: cálculo exacto; NO se consulta el RAG.
            tool_io = calculator.execute(classification.operation or "", classification.params).to_dict()
            user_content = TOOL_USER_TEMPLATE.format(
                tool_result=json.dumps(tool_io, ensure_ascii=False), query=query
            )
            return RoutePlan(ROUTE_TOOL, GENERATOR_SYSTEM_PROMPT, user_content, GENERATOR_MAX_TOKENS,
                             tool_io=tool_io)
        elif category in RAG_CATEGORIES:
            # Ruta RAG: top-k fragmentos con fuente y página/sección.
            chunks, error = self._retrieve(query)
            user_content = RAG_USER_TEMPLATE.format(context=format_context(chunks), query=query)
            return RoutePlan(ROUTE_RAG, GENERATOR_SYSTEM_PROMPT, user_content, GENERATOR_MAX_TOKENS,
                             chunks=tuple(chunks), error=error)
        elif category == CATEGORY_DIRECT:
            # Ruta DIRECTO: respuesta breve, sin RAG ni herramienta.
            return RoutePlan(ROUTE_DIRECT, DIRECT_SYSTEM_PROMPT, query, DIRECT_MAX_TOKENS)
        else:  # Inalcanzable: parse_classification solo devuelve categorías válidas.
            raise AssertionError(f"Categoría no enrutada: {category}")

    def generate(self, plan: RoutePlan, fewshot: list[Message]) -> tuple[str, str | None]:
        """Etapa 4 a partir de un plan ya decidido (la usan answer() y la evaluación)."""
        return self._generate(plan.system_prompt, fewshot, plan.user_content, plan.max_tokens)

    def _retrieve(self, query: str) -> tuple[list[RetrievedChunk], str | None]:
        """Consulta el RAG; si falla, continúa sin contexto y devuelve el error."""
        try:
            return self._retriever.search(query, self._top_k), None
        except Exception as exc:  # noqa: BLE001 — se registra y el generador dirá que no hay contexto.
            logger.exception("Fallo en la búsqueda RAG.")
            return [], f"RAG: {type(exc).__name__}: {exc}"

    def _generate(
        self, system_prompt: str, fewshot: list[Message], user_content: str, max_tokens: int
    ) -> tuple[str, str | None]:
        """
        Etapa 4: arma [system, ...few-shot..., user] y llama al LLM.

        Returns:
            Tupla (texto, error). Si el LLM falla: ("", descripción del error).
        """
        messages = [{"role": "system", "content": system_prompt}, *fewshot,
                    {"role": "user", "content": user_content}]
        try:
            return self._llm.complete(messages, GENERATOR_TEMPERATURE, max_tokens), None
        except LLMError as exc:
            logger.error("Fallo del generador: %s", exc)
            return "", f"Generador: {exc}"


# ---------------------------------------------------------------------------
# Fábrica con la configuración real (la usan el bot, la CLI y la evaluación)
# ---------------------------------------------------------------------------
def build_agent(fewshot_mode: str | None = None) -> Agent:
    """
    Construye el agente con DeepSeek, ChromaDB, el banco few-shot y el logger reales.

    Si el índice está vacío (primer arranque) o el corpus cambió desde la última
    ingesta (huella SHA-256 distinta), re-indexa el corpus antes de atender.

    Args:
        fewshot_mode: Sobrescribe ``FEWSHOT_MODE`` (útil para comparar modos en Fase 5).
    """
    from src.config import settings
    from src.fewshot import MODE_COSINE, load_examples
    from src.rag import RagIndex

    settings.require_secrets()
    index = RagIndex.from_settings()
    if index.is_stale(settings.corpus_path):  # Vacío o corpus modificado desde la última ingesta.
        logger.info("Índice vacío o desactualizado: indexando el corpus %s ...", settings.corpus_path)
        index.ingest(settings.corpus_path)

    mode = fewshot_mode or settings.fewshot_mode
    embed = index.embed if mode == MODE_COSINE else None
    selector = FewShotSelector(load_examples(settings.examples_path), mode=mode, embed=embed)
    llm = DeepSeekClient(settings.deepseek_api_key, settings.deepseek_base_url, settings.deepseek_model)
    return Agent(llm, index, selector, TraceLogger(settings.traces_path),
                 top_k=settings.rag_top_k, fewshot_n=settings.fewshot_n)


def main(argv: list[str] | None = None) -> None:
    """CLI: ``python -m src.router "pregunta"`` imprime la respuesta y su traza."""
    import argparse

    from src.config import settings

    logging.basicConfig(level=settings.log_level, format="%(levelname)s %(name)s: %(message)s")
    parser = argparse.ArgumentParser(description="Prueba el pipeline sin Telegram.")
    parser.add_argument("query")
    parser.add_argument("--user-id", default="cli")
    args = parser.parse_args(argv)

    response = build_agent().answer(args.query, user_id=args.user_id)
    print(response.text)
    print("\n--- traza ---")
    print(json.dumps(response.trace.to_dict(), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
