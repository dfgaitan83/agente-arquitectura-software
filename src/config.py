"""
Módulo ``config`` — Configuración centralizada del agente.

Propósito:
    Leer TODAS las variables de entorno en un solo lugar y exponerlas como un
    objeto inmutable (``Settings``). Así ningún otro módulo llama directamente a
    ``os.getenv``, lo que facilita las pruebas y la explicación del sistema.

Decisiones de diseño:
    - ``@dataclass(frozen=True)``: la configuración no puede modificarse en
      tiempo de ejecución (inmutabilidad, evita efectos secundarios ocultos).
    - Las credenciales (API key de DeepSeek y token de Telegram) se validan
      únicamente cuando se necesitan, mediante ``require_secrets()``. De este
      modo se puede usar la calculadora o el RAG sin tener claves configuradas.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Carga el archivo .env (si existe) en las variables de entorno del proceso.
# En Docker las variables llegan por "env_file", y load_dotenv no las pisa.
load_dotenv()


def _get_int(name: str, default: int) -> int:
    """
    Lee una variable de entorno entera y valida que sea positiva.

    Args:
        name: Nombre de la variable de entorno.
        default: Valor usado si la variable no está definida.

    Returns:
        El entero leído (o el valor por defecto).

    Raises:
        ValueError: Si el valor no es un entero o no es mayor que cero.
    """
    raw = os.getenv(name, str(default))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"La variable {name} debe ser un entero, se recibió '{raw}'.") from exc
    if value <= 0:
        raise ValueError(f"La variable {name} debe ser mayor que 0, se recibió {value}.")
    return value


@dataclass(frozen=True)
class Settings:
    """
    Contenedor inmutable con toda la configuración del agente.

    Atributos:
        deepseek_api_key: Clave de la API de DeepSeek.
        deepseek_base_url: URL base compatible con el SDK de OpenAI.
        deepseek_model: Modelo usado para clasificar y generar (deepseek-chat).
        telegram_bot_token: Token del bot entregado por @BotFather.
        chroma_path: Carpeta persistente de ChromaDB.
        corpus_path: Carpeta con los documentos fuente del RAG.
        chroma_collection: Nombre de la colección vectorial.
        embedding_model: Modelo local de embeddings (sentence-transformers).
        rag_top_k: Número de fragmentos a recuperar por consulta (k = 4).
        examples_path: Ruta del banco de ejemplos few-shot.
        fewshot_n: Número de ejemplos few-shot a inyectar (N = 3).
        fewshot_mode: Criterio de selección: "categoria" (por defecto), "coseno" o "ninguno".
        traces_path: Archivo JSONL donde se registran las trazas.
        log_level: Nivel de logging de Python (INFO, DEBUG, ...).
        github_corpus_url: URL base del corpus en GitHub (enlaces de /evidencia).
    """

    deepseek_api_key: str
    deepseek_base_url: str
    deepseek_model: str
    telegram_bot_token: str
    chroma_path: Path
    corpus_path: Path
    chroma_collection: str
    embedding_model: str
    rag_top_k: int
    examples_path: Path
    fewshot_n: int
    fewshot_mode: str
    traces_path: Path
    log_level: str
    github_corpus_url: str

    def require_secrets(self) -> None:
        """
        Verifica que las credenciales obligatorias para el bot estén presentes.

        Se invoca al arrancar ``src.bot`` (fail fast): si falta una credencial,
        el proceso se detiene con un mensaje claro en lugar de fallar más tarde.

        Raises:
            RuntimeError: Si falta la API key de DeepSeek o el token de Telegram.
        """
        missing = [
            name
            for name, value in (
                ("DEEPSEEK_API_KEY", self.deepseek_api_key),
                ("TELEGRAM_BOT_TOKEN", self.telegram_bot_token),
            )
            if not value or value.startswith(("sk-reemplazar", "reemplazar"))
        ]
        if missing:
            raise RuntimeError(
                "Faltan credenciales en el archivo .env: " + ", ".join(missing)
            )


def load_settings() -> Settings:
    """
    Construye el objeto ``Settings`` a partir de las variables de entorno.

    Returns:
        Una instancia inmutable de ``Settings`` con valores por defecto sensatos.
    """
    return Settings(
        deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", ""),
        deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        deepseek_model=os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", ""),
        chroma_path=Path(os.getenv("CHROMA_PATH", "./data/chroma_db")),
        corpus_path=Path(os.getenv("CORPUS_PATH", "./data/corpus")),
        chroma_collection=os.getenv("CHROMA_COLLECTION", "arquitectura_software"),
        embedding_model=os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2"),
        rag_top_k=_get_int("RAG_TOP_K", 4),
        examples_path=Path(os.getenv("EXAMPLES_PATH", "./data/examples.json")),
        fewshot_n=_get_int("FEWSHOT_N", 3),
        fewshot_mode=os.getenv("FEWSHOT_MODE", "categoria").strip().lower(),
        traces_path=Path(os.getenv("TRACES_PATH", "./logs/traces.jsonl")),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        github_corpus_url=os.getenv(
            "GITHUB_CORPUS_URL",
            "https://github.com/dfgaitan83/agente-arquitectura-software/blob/main/data/corpus",
        ).rstrip("/"),
    )


# Instancia única que importan los demás módulos: ``from src.config import settings``.
settings = load_settings()
