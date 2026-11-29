"""
Módulo ``fewshot`` — Etapa 3: selección dinámica de ejemplos few-shot.

Propósito:
    Leer el banco ``data/examples.json`` y elegir, para cada consulta, los ``N = 3``
    ejemplos resueltos que se inyectan en el prompt del generador. Los pesos del
    LLM no cambian: lo que cambia dinámicamente es el CONTEXTO según la categoría.

Formato de cada ejemplo en ``data/examples.json`` (lista JSON):
    {"id": "PAT-007", "category": "patron", "question": "...", "answer": "..."}

Modos de selección (``FEWSHOT_MODE``):
    - "categoria" (activo por defecto, obligatorio por especificación):
        1) filtra los ejemplos de la MISMA categoría clasificada;
        2) los ordena por solapamiento léxico (índice de Jaccard entre las palabras
           de la consulta y de la pregunta del ejemplo);
        3) toma los N primeros. Empates → orden por id (determinista).
    - "coseno": mismo filtro por categoría, pero ordena por similitud coseno de
      embeddings (requiere una función ``embed``). Se usa para comparar en Fase 5.
    - "ninguno": no inyecta ejemplos (línea base "sin few-shot" de la evaluación).

Decisiones de diseño:
    - El banco se carga una sola vez y se guarda como tupla inmutable.
    - Un banco ausente o mal formado NO tumba el bot: se registra el problema y
      el agente funciona sin ejemplos (degradación elegante).
"""

import json
import logging
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Sequence

logger = logging.getLogger(__name__)

MODE_CATEGORY = "categoria"
MODE_COSINE = "coseno"
MODE_NONE = "ninguno"
SUPPORTED_MODES = (MODE_CATEGORY, MODE_COSINE, MODE_NONE)
REQUIRED_FIELDS = ("id", "category", "question", "answer")

# Palabras vacías frecuentes en español: no aportan al solapamiento léxico.
_STOPWORDS = frozenset(
    "a al como con cual cuales cuando de del el en entre es esta este la las lo los "
    "me mi o para por que qué se si sin sobre su sus un una uno y ya yo tengo hay "
    "cuál cuáles cómo cuándo".split()
)

EmbedFunction = Callable[[list[str]], list[list[float]]]


@dataclass(frozen=True)
class Example:
    """Un ejemplo resuelto del banco few-shot."""

    id: str
    category: str
    question: str
    answer: str


def load_examples(path: Path) -> tuple[Example, ...]:
    """
    Carga y valida el banco de ejemplos.

    Args:
        path: Ruta de ``data/examples.json``.

    Returns:
        Tupla inmutable con los ejemplos válidos (vacía si el archivo no existe
        o no es JSON válido). Los ejemplos incompletos o con id repetido se omiten.
    """
    if not path.is_file():
        logger.warning("No existe el banco few-shot %s; se continúa sin ejemplos.", path)
        return ()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        logger.exception("El banco few-shot %s no es JSON válido; se continúa sin ejemplos.", path)
        return ()
    if not isinstance(raw, list):
        logger.error("El banco few-shot debe ser una lista JSON; se continúa sin ejemplos.")
        return ()

    examples: list[Example] = []
    seen_ids: set[str] = set()
    for position, item in enumerate(raw):
        if not isinstance(item, dict) or not all(
            isinstance(item.get(f), str) and item[f].strip() for f in REQUIRED_FIELDS
        ):
            logger.warning("Ejemplo #%d inválido (faltan campos); se omite.", position)
            continue
        if item["id"] in seen_ids:
            logger.warning("Id de ejemplo repetido %s; se omite.", item["id"])
            continue
        seen_ids.add(item["id"])
        examples.append(Example(*(item[f].strip() for f in REQUIRED_FIELDS)))
    return tuple(examples)


def _tokens(text: str) -> frozenset[str]:
    """
    Normaliza un texto a un conjunto de palabras significativas: minúsculas,
    sin tildes, sin signos y sin palabras vacías.
    """
    without_accents = "".join(
        c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn"
    )
    words = re.findall(r"[a-z0-9+]+", without_accents)
    return frozenset(w for w in words if w not in _STOPWORDS and len(w) > 1)


def jaccard(a: frozenset[str], b: frozenset[str]) -> float:
    """Índice de Jaccard: |A ∩ B| / |A ∪ B| (0 si ambos conjuntos están vacíos)."""
    union = a | b
    return len(a & b) / len(union) if union else 0.0


def _cosine(u: Sequence[float], v: Sequence[float]) -> float:
    """Similitud coseno entre dos vectores (0 si alguno es nulo)."""
    dot = sum(x * y for x, y in zip(u, v))
    norm = (sum(x * x for x in u) ** 0.5) * (sum(y * y for y in v) ** 0.5)
    return dot / norm if norm else 0.0


class FewShotSelector:
    """
    Selector de ejemplos few-shot sobre un banco cargado en memoria.

    Uso:
        selector = FewShotSelector(load_examples(Path("data/examples.json")))
        ejemplos = selector.select("¿Qué es CQRS?", "patron", n=3)
    """

    def __init__(
        self,
        examples: Sequence[Example],
        mode: str = MODE_CATEGORY,
        embed: EmbedFunction | None = None,
    ) -> None:
        """
        Args:
            examples: Banco de ejemplos validado.
            mode: "categoria", "coseno" o "ninguno".
            embed: Función de embeddings (obligatoria solo en modo "coseno").

        Raises:
            ValueError: Si el modo no existe o falta ``embed`` en modo "coseno".
        """
        if mode not in SUPPORTED_MODES:
            raise ValueError(f"FEWSHOT_MODE inválido: {mode!r}. Opciones: {SUPPORTED_MODES}.")
        if mode == MODE_COSINE and embed is None:
            raise ValueError("El modo 'coseno' requiere una función de embeddings.")
        self._examples = tuple(examples)
        self._mode = mode
        self._embed = embed

    @property
    def mode(self) -> str:
        """Modo de selección activo."""
        return self._mode

    def count_by_category(self) -> dict[str, int]:
        """Cantidad de ejemplos por categoría (útil para verificar el banco)."""
        counts: dict[str, int] = {}
        for example in self._examples:
            counts[example.category] = counts.get(example.category, 0) + 1
        return counts

    def select(self, query: str, category: str, n: int = 3) -> list[Example]:
        """
        Devuelve los ``n`` ejemplos más pertinentes de la categoría indicada.

        Args:
            query: Pregunta del usuario.
            category: Categoría asignada por el clasificador (Etapa 1).
            n: Número de ejemplos a devolver.

        Returns:
            Lista de hasta ``n`` ejemplos (vacía en modo "ninguno" o si no hay
            ejemplos de esa categoría).
        """
        if self._mode == MODE_NONE or n <= 0:
            return []

        # Paso 1 (criterio obligatorio): solo ejemplos de la misma categoría.
        candidates = [e for e in self._examples if e.category == category]
        if not candidates:
            return []

        # Paso 2: puntuar la pertinencia de cada candidato.
        if self._mode == MODE_CATEGORY:
            query_tokens = _tokens(query)
            scores = [jaccard(query_tokens, _tokens(e.question)) for e in candidates]
        else:  # MODE_COSINE
            vectors = self._embed([query] + [e.question for e in candidates])
            scores = [_cosine(vectors[0], v) for v in vectors[1:]]

        # Paso 3: mayor puntaje primero; en empate, id ascendente (determinista).
        ranked = sorted(zip(scores, candidates), key=lambda pair: (-pair[0], pair[1].id))
        return [example for _, example in ranked[:n]]
