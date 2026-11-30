"""
Módulo ``eval.metrics`` — Métricas puras (sin red ni modelo) de la evaluación.

1. Recuperación (RAG):
    - ``find_rank``: posición (1..k) del primer fragmento que coincide con alguna
      de las secciones esperadas; None si no aparece en el top-k.
    - Hit Rate @ k = preguntas con rank != None / total.
    - MRR @ k (Mean Reciprocal Rank) = promedio de 1/rank (0 si no aparece).
      Premia que la sección correcta salga PRIMERO, no solo dentro del top-k.

2. Rúbrica de respuestas (comparación con/sin few-shot). Cinco criterios
   binarios, derivados de las reglas del system prompt del generador
   (src/prompts.py), de modo que el puntaje mide cuánto cumple el modelo lo que
   se le pide. Puntaje = criterios cumplidos (0 a 5):
     C1 anclaje    RAG: al menos una cita [Fuente: archivo, sección] que coincide
                   con un fragmento realmente recuperado.
                   Cálculo: contiene la disponibilidad EXACTA que devolvió la herramienta.
     C2 fidelidad  RAG: ninguna cita a un archivo/sección que NO se recuperó (cita inventada).
                   Cálculo: contiene el downtime EXACTO (horas o minutos) de la herramienta.
     C3 fuentes    Termina con una línea "Fuentes: ...".
     C4 extensión  Entre 80 y 250 palabras.
     C5 formato    Apto para Telegram: sin encabezados "#", sin "**" y sin tablas "|".

3. Fuga de datos (data leakage) entre el banco few-shot y el conjunto de prueba:
    - Coincidencia literal (texto normalizado idéntico).
    - Jaccard léxico máximo frente a todas las preguntas del banco.
    - Similitud coseno máxima de embeddings (detecta reformulaciones).
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Iterable, Sequence

MIN_WORDS = 80
MAX_WORDS = 250
LEAK_JACCARD_THRESHOLD = 0.5   # >= 0.5: comparten la mitad del vocabulario significativo.
LEAK_COSINE_THRESHOLD = 0.90   # >= 0.90: prácticamente la misma pregunta reformulada.

CITATION_RE = re.compile(r"\[Fuente:\s*([^,\]]+?)\s*,\s*([^\]]+?)\s*\]")
_SECTION_KEY_RE = re.compile(r"(Sección|Página)\s+(\d+(?:\.\d+)?)", re.IGNORECASE)
_FUENTES_LINE_RE = re.compile(r"^\s*Fuentes\s*:", re.IGNORECASE | re.MULTILINE)
_DECIMAL_COMMA_RE = re.compile(r"(\d),(\d)")


# ---------------------------------------------------------------------------
# 1. Recuperación
# ---------------------------------------------------------------------------
def find_rank(results: Sequence[Any], expected: Sequence[dict[str, str]]) -> int | None:
    """
    Devuelve la posición (desde 1) del primer resultado cuya (source, page)
    coincide con alguna sección esperada, o None si ninguno coincide.

    ``results`` son objetos con atributos ``source`` y ``page`` (RetrievedChunk).
    """
    targets = {(e["source"], e["page"]) for e in expected}
    for position, result in enumerate(results, start=1):
        if (result.source, result.page) in targets:
            return position
    return None


@dataclass(frozen=True)
class RetrievalSummary:
    """Métricas agregadas de recuperación."""

    total: int
    hits: int
    hit_rate: float
    mrr: float


def summarize_ranks(ranks: Sequence[int | None]) -> RetrievalSummary:
    """Calcula Hit Rate y MRR a partir de las posiciones obtenidas."""
    total = len(ranks)
    hits = sum(1 for r in ranks if r is not None)
    mrr = sum(1 / r for r in ranks if r is not None) / total if total else 0.0
    return RetrievalSummary(total, hits, hits / total if total else 0.0, mrr)


# ---------------------------------------------------------------------------
# 2. Rúbrica de respuestas
# ---------------------------------------------------------------------------
def _basename(source: str) -> str:
    return source.replace("\\", "/").split("/")[-1].strip()


def section_key(page: str) -> str:
    """Normaliza "Sección 4: Circuit Breaker" → "sección 4" ("Sección 2.3: …" → "sección 2.3")."""
    match = _SECTION_KEY_RE.search(page)
    return f"{match.group(1).lower()} {match.group(2)}" if match else page.strip().lower()


def extract_citations(text: str) -> list[tuple[str, str]]:
    """Extrae las citas [Fuente: archivo, sección] de una respuesta."""
    return [(m.group(1).strip(), m.group(2).strip()) for m in CITATION_RE.finditer(text)]


def classify_citations(text: str, chunks: Iterable[Any]) -> tuple[int, int]:
    """
    Cuenta citas válidas e inválidas: una cita es válida si su archivo (sin
    carpeta) y su número de sección/página coinciden con un fragmento recuperado.

    Returns:
        Tupla (válidas, inválidas).
    """
    retrieved = {(_basename(c.source), section_key(c.page)) for c in chunks}
    valid = invalid = 0
    for source, page in extract_citations(text):
        if (_basename(source), section_key(page)) in retrieved:
            valid += 1
        else:
            invalid += 1
    return valid, invalid


def word_count(text: str) -> int:
    """Número de palabras (secuencias separadas por espacios)."""
    return len(text.split())


def has_telegram_format(text: str) -> bool:
    """True si no hay encabezados Markdown, negritas con ** ni filas de tabla."""
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#") or stripped.startswith("|") or "**" in stripped:
            return False
    return True


def _contains_number(text: str, value: float) -> bool:
    """¿Aparece el número tal como lo devolvió la herramienta? Acepta coma decimal."""
    normalized = _DECIMAL_COMMA_RE.sub(r"\1.\2", text)
    return str(value) in normalized


@dataclass(frozen=True)
class RubricResult:
    """Resultado de la rúbrica para una respuesta."""

    criteria: dict[str, bool]
    words: int
    valid_citations: int
    invalid_citations: int

    @property
    def score(self) -> int:
        """Puntaje = número de criterios cumplidos (0 a 5)."""
        return sum(self.criteria.values())

    def failed(self) -> list[str]:
        """Nombres de los criterios no cumplidos."""
        return [name for name, ok in self.criteria.items() if not ok]


def score_answer(text: str, route: str, chunks: Sequence[Any] = (),
                 tool_output: dict[str, Any] | None = None) -> RubricResult:
    """
    Aplica la rúbrica C1–C5 a una respuesta.

    Args:
        text: Respuesta generada.
        route: "RAG" o "HERRAMIENTA" (cambia el significado de C1 y C2).
        chunks: Fragmentos recuperados (ruta RAG).
        tool_output: Campo ``output`` del resultado de la calculadora (ruta HERRAMIENTA).
    """
    valid, invalid = classify_citations(text, chunks)
    if route == "HERRAMIENTA":
        output = tool_output or {}
        c1 = any(_contains_number(text, output[k]) for k in ("availability", "availability_percent")
                 if k in output)
        c2 = any(_contains_number(text, output[k])
                 for k in ("downtime_hours_per_year", "downtime_minutes_per_year") if k in output)
    else:
        c1, c2 = valid >= 1, invalid == 0
    words = word_count(text)
    criteria = {
        "C1_anclaje": c1,
        "C2_fidelidad": c2,
        "C3_fuentes": bool(_FUENTES_LINE_RE.search(text)),
        "C4_extension": MIN_WORDS <= words <= MAX_WORDS,
        "C5_formato": has_telegram_format(text),
    }
    return RubricResult(criteria, words, valid, invalid)


# ---------------------------------------------------------------------------
# 3. Fuga de datos
# ---------------------------------------------------------------------------
def normalize_text(text: str) -> str:
    """Minúsculas, sin tildes ni signos, espacios simples (para comparación literal)."""
    no_accents = "".join(c for c in unicodedata.normalize("NFD", text.lower())
                         if unicodedata.category(c) != "Mn")
    return " ".join(re.findall(r"[a-z0-9]+", no_accents))


@dataclass(frozen=True)
class LeakageReport:
    """Similitud máxima de una pregunta de prueba frente al banco few-shot."""

    question_id: str
    literal_match: bool
    max_jaccard: float
    max_jaccard_example: str
    max_cosine: float
    max_cosine_example: str

    @property
    def is_leak(self) -> bool:
        """True si supera cualquiera de los umbrales de fuga."""
        return (self.literal_match or self.max_jaccard >= LEAK_JACCARD_THRESHOLD
                or self.max_cosine >= LEAK_COSINE_THRESHOLD)
