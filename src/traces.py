"""
Módulo ``traces`` — Etapa 5: registro de trazas en ``logs/traces.jsonl``.

Propósito:
    Guardar UNA línea JSON por cada mensaje procesado, con todo lo necesario para
    auditar la decisión del agente: qué categoría eligió, qué ruta tomó, qué
    ejemplos few-shot inyectó, qué fragmentos del RAG usó (fuente, página, score),
    qué entró y salió de la herramienta, la respuesta y la latencia.

Por qué JSONL (JSON Lines):
    - Se escribe en modo "append": cada traza es independiente y una línea
      corrupta no invalida el resto del archivo.
    - Se puede analizar línea a línea con Python, jq o pandas
      (``pd.read_json(path, lines=True)``) para la evidencia de la sustentación.
"""

import json
import logging
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

ROUTE_RAG = "RAG"
ROUTE_TOOL = "HERRAMIENTA"
ROUTE_DIRECT = "DIRECTO"


@dataclass(frozen=True)
class Trace:
    """
    Traza inmutable de una consulta. Los 10 primeros campos son los exigidos
    por la especificación; ``classifier`` y ``error`` añaden diagnóstico.
    """

    timestamp: str
    user_id: str
    query: str
    category: str
    route_taken: str
    tool_input_output: dict[str, Any] | None
    fewshot_example_ids: list[str]
    rag_sources: list[dict[str, Any]]
    response: str
    latency_seconds: float
    classifier: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convierte la traza en un dict listo para ``json.dumps``."""
        return asdict(self)


def utc_now_iso() -> str:
    """Marca de tiempo ISO 8601 en UTC con precisión de milisegundos."""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class TraceLogger:
    """Escritor de trazas JSONL seguro frente a escrituras concurrentes."""

    def __init__(self, path: Path) -> None:
        """
        Args:
            path: Archivo destino (se crean las carpetas si no existen).
        """
        self._path = path
        self._lock = threading.Lock()  # El bot procesa en hilos: evita líneas mezcladas.

    @property
    def path(self) -> Path:
        """Ruta del archivo de trazas."""
        return self._path

    def write(self, trace: Trace) -> bool:
        """
        Añade la traza como una línea JSON al final del archivo.

        Un fallo al escribir la traza se registra pero NO impide responder al
        usuario: la traza es evidencia, no una condición para operar.

        Returns:
            True si se escribió; False si hubo un error de E/S.
        """
        line = json.dumps(trace.to_dict(), ensure_ascii=False)  # ensure_ascii=False: conserva tildes.
        try:
            with self._lock:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                with self._path.open("a", encoding="utf-8") as handle:
                    handle.write(line + "\n")
            return True
        except OSError:
            logger.exception("No se pudo escribir la traza en %s.", self._path)
            return False
