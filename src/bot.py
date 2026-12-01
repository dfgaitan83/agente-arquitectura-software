"""
Módulo ``bot`` — Canal de Telegram en modo Long Polling.

Propósito:
    Recibir los mensajes de Telegram, entregarlos al pipeline (``Agent.answer``)
    y devolver la respuesta, mostrando "escribiendo..." mientras se procesa.

Por qué Long Polling:
    El bot pregunta periódicamente a Telegram si hay mensajes nuevos
    (``getUpdates``). No necesita dominio, IP pública fija ni certificado HTTPS,
    a diferencia de un webhook. Por eso funciona tal cual en Render, en un
    servidor propio o en un equipo local.

Decisiones de diseño:
    - ``Agent.answer`` es síncrono (SDK de OpenAI y ChromaDB bloquean). Se ejecuta
      en un hilo con ``asyncio.to_thread`` para no congelar el bucle de eventos.
      Mientras tanto, una tarea reenvía la acción ``typing`` cada 4 s, porque
      Telegram la muestra solo durante unos 5 s.
    - Limitación de tasa por usuario (ventana deslizante) para proteger la cuota
      de la API de DeepSeek frente a abusos.
    - Las respuestas largas se dividen en partes de máximo 4096 caracteres
      (límite de Telegram), cortando en saltos de línea.
    - El logger de ``httpx`` se sube a WARNING: en nivel INFO imprime las URLs de
      la API de Telegram, que contienen el TOKEN del bot. Por la misma razón,
      ``InvalidToken`` se atrapa y se registra sin el token.

Ejecutar:  python -m src.bot
"""

import asyncio
import contextlib
import logging
import os
import re
import time
from collections import OrderedDict, defaultdict, deque
from dataclasses import dataclass
from pathlib import Path

from telegram import BotCommand, Update
from telegram.constants import ChatAction, ParseMode
from telegram.error import BadRequest, InvalidToken
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from src.config import settings
from src.health import maybe_start_health_server
from src.router import Agent, build_agent
from src.telegram_format import (
    document_caption,
    evidence_messages,
    format_answer_html,
    resolve_corpus_file,
    sources_list_message,
)

logger = logging.getLogger(__name__)

TELEGRAM_MAX_MESSAGE_CHARS = 4096
TYPING_REFRESH_SECONDS = 4
RATE_LIMIT_MESSAGES = 8         # Máximo de mensajes ...
RATE_LIMIT_WINDOW_SECONDS = 60  # ... por usuario en esta ventana.

WELCOME_MESSAGE = (
    "¡Hola! Soy un asistente de Arquitectura de Software.\n\n"
    "Puedo ayudarte con:\n"
    "- Conceptos: atributos de calidad, tácticas, vistas 4+1 y C4, SOLID, DDD.\n"
    "- Patrones: microservicios, monolito modular, hexagonal, CQRS, Saga, Circuit Breaker.\n"
    "- Trade-offs: latencia vs consistencia, escalabilidad vs complejidad, CAP/PACELC.\n"
    "- Cálculos: disponibilidad en serie, paralelo, k-de-n y downtime anual.\n\n"
    "Ejemplo: \"¿Qué disponibilidad tienen 3 nodos de 99 % con quórum 2 de 3?\"\n"
    "Mis respuestas citan el documento y la sección de donde salen.\n\n"
    "Comandos de auditoría:\n"
    "- /evidencia: fragmentos literales que usé en mi última respuesta, con enlace a GitHub.\n"
    "- /fuentes: lista de documentos del corpus.\n"
    "- /fuente <archivo>: descarga el documento original."
)
RATE_LIMIT_MESSAGE = "Estás enviando muchos mensajes seguidos. Espera un minuto e intenta de nuevo."
UNEXPECTED_ERROR_MESSAGE = "Ocurrió un error inesperado. Intenta de nuevo en unos segundos."
NO_EVIDENCE_MESSAGE = ("Todavía no hay evidencia: hazme primero una pregunta sobre arquitectura "
                       "y luego usa /evidencia.")
NO_RAG_EVIDENCE_MESSAGE = ("Mi última respuesta no consultó el corpus (fue un cálculo con la herramienta "
                           "o una respuesta directa), así que no hay fragmentos que mostrar.")
FUENTE_USAGE_MESSAGE = ("Indica el archivo, por ejemplo: <code>/fuente tradeoffs_y_atam.md</code>. "
                        "Usa /fuentes para ver la lista.")
FUENTE_NOT_FOUND_MESSAGE = ("No encontré ese archivo dentro del corpus. Usa /fuentes para ver los "
                            "nombres exactos.")
MAX_EVIDENCE_CHATS = 1000  # Memoria acotada: se descartan los chats más antiguos.
BOT_COMMANDS = [
    ("start", "Presentación y ejemplos"),
    ("evidencia", "Fragmentos literales de la última respuesta"),
    ("fuentes", "Documentos del corpus"),
    ("fuente", "Descargar un documento: /fuente <archivo>"),
]


@dataclass(frozen=True)
class Evidence:
    """Lo que recuperó el RAG en la consulta más reciente de un chat."""

    query: str
    route: str
    chunks: tuple


class EvidenceStore:
    """
    Memoria por ``chat_id`` de la última consulta y sus fragmentos RAG (texto literal,
    documento, sección/página y score). Acotada a ``max_chats`` con política LRU para
    que la memoria del bot no crezca sin límite.
    """

    def __init__(self, max_chats: int = MAX_EVIDENCE_CHATS) -> None:
        self._max = max_chats
        self._data: OrderedDict[int, Evidence] = OrderedDict()

    def save(self, chat_id: int, evidence: Evidence) -> None:
        self._data[chat_id] = evidence
        self._data.move_to_end(chat_id)
        while len(self._data) > self._max:
            self._data.popitem(last=False)

    def get(self, chat_id: int) -> Evidence | None:
        return self._data.get(chat_id)

    def __len__(self) -> int:
        return len(self._data)


class RateLimiter:
    """
    Limitador de ventana deslizante: cada usuario puede enviar hasta ``limit``
    mensajes en ``window`` segundos.
    """

    def __init__(self, limit: int, window: float) -> None:
        self._limit = limit
        self._window = window
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, user_id: str, now: float | None = None) -> bool:
        """Registra un intento y devuelve True si el usuario está dentro del límite."""
        now = time.monotonic() if now is None else now
        hits = self._hits[user_id]
        while hits and now - hits[0] >= self._window:  # Descarta marcas fuera de la ventana.
            hits.popleft()
        if len(hits) >= self._limit:
            return False
        hits.append(now)
        return True


def split_message(text: str, limit: int = TELEGRAM_MAX_MESSAGE_CHARS) -> list[str]:
    """
    Divide un texto en partes de máximo ``limit`` caracteres, preferentemente en
    saltos de línea y, si no hay, en espacios.
    """
    parts: list[str] = []
    remaining = text.strip()
    while len(remaining) > limit:
        cut = remaining.rfind("\n", 0, limit)
        if cut <= 0:
            cut = remaining.rfind(" ", 0, limit)
        if cut <= 0:
            cut = limit
        parts.append(remaining[:cut].rstrip())
        remaining = remaining[cut:].lstrip()
    if remaining:
        parts.append(remaining)
    return parts


async def _keep_typing(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> None:
    """Reenvía la acción "escribiendo..." hasta que la tarea sea cancelada."""
    while True:
        with contextlib.suppress(Exception):  # Un fallo del indicador no debe afectar la respuesta.
            await context.bot.send_chat_action(chat_id=chat_id, action=ChatAction.TYPING)
        await asyncio.sleep(TYPING_REFRESH_SECONDS)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Responde a /start y /ayuda con la presentación del bot."""
    if update.effective_message:
        await update.effective_message.reply_text(WELCOME_MESSAGE)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Procesa un mensaje de texto: límite de tasa → typing → pipeline → respuesta."""
    message = update.effective_message
    if message is None or not message.text:
        return
    user_id = str(update.effective_user.id) if update.effective_user else "desconocido"

    limiter: RateLimiter = context.application.bot_data["rate_limiter"]
    if not limiter.allow(user_id):
        await message.reply_text(RATE_LIMIT_MESSAGE)
        return

    agent: Agent = context.application.bot_data["agent"]
    typing_task = asyncio.create_task(_keep_typing(context, message.chat_id))
    try:
        # El pipeline es bloqueante: se ejecuta en un hilo aparte.
        response = await asyncio.to_thread(agent.answer, message.text, user_id)
    finally:
        typing_task.cancel()

    logger.info(
        "user=%s category=%s route=%s latency=%.2fs",
        user_id, response.trace.category, response.trace.route_taken, response.trace.latency_seconds,
    )
    chunks = getattr(response, "chunks", None)
    if chunks is None:
        # Agente sin metadatos de evidencia: se responde en texto plano.
        for part in split_message(response.text):
            await message.reply_text(part)
        return

    store: EvidenceStore = context.application.bot_data.setdefault("evidence", EvidenceStore())
    route = response.trace.route_taken
    store.save(message.chat_id, Evidence(query=message.text, route=route, chunks=tuple(chunks)))
    html_text = format_answer_html(response.text, route, has_evidence=bool(chunks))
    for part in split_message(html_text):
        await _reply_html(message, part)


async def _reply_html(message, html_text: str) -> None:
    """
    Envía HTML de Telegram. Si Telegram rechaza el marcado (BadRequest "can't parse
    entities"), reenvía el mismo contenido sin etiquetas, para que el usuario nunca
    se quede sin respuesta.
    """
    try:
        await message.reply_text(html_text, parse_mode=ParseMode.HTML, disable_web_page_preview=True)
    except BadRequest:
        logger.warning("Telegram rechazó el HTML; se reenvía como texto plano.")
        plain = re.sub(r"<[^>]+>", "", html_text).replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")
        await message.reply_text(plain)


async def evidence_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/evidencia: fragmentos LITERALES que recuperó el RAG en la última consulta del chat."""
    message = update.effective_message
    if message is None:
        return
    store: EvidenceStore = context.application.bot_data.setdefault("evidence", EvidenceStore())
    evidence = store.get(message.chat_id)
    if evidence is None:
        await message.reply_text(NO_EVIDENCE_MESSAGE)
        return
    if not evidence.chunks:
        await message.reply_text(NO_RAG_EVIDENCE_MESSAGE)
        return
    for part in evidence_messages(evidence.query, evidence.chunks, settings.github_corpus_url,
                                  settings.corpus_path):
        await _reply_html(message, part)


async def sources_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/fuentes: lista los documentos disponibles en el corpus."""
    if update.effective_message:
        await _reply_html(update.effective_message, sources_list_message(settings.corpus_path))


async def source_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    /fuente <archivo>: envía el documento real del corpus. Sin argumento, envía el
    documento más relevante de la última consulta. Solo lee dentro de data/corpus/.
    """
    message = update.effective_message
    if message is None:
        return
    store: EvidenceStore = context.application.bot_data.setdefault("evidence", EvidenceStore())
    evidence = store.get(message.chat_id)
    requested = " ".join(context.args or []).strip()
    if not requested:
        if evidence is None or not evidence.chunks:
            await _reply_html(message, FUENTE_USAGE_MESSAGE)
            return
        requested = evidence.chunks[0].source
    path = resolve_corpus_file(settings.corpus_path, requested)
    if path is None:
        await message.reply_text(FUENTE_NOT_FOUND_MESSAGE)
        return
    relative = path.relative_to(Path(settings.corpus_path).resolve()).as_posix()
    caption = document_caption(relative, evidence.chunks if evidence else ())
    with path.open("rb") as handle:
        await message.reply_document(document=handle, filename=path.name, caption=caption,
                                     parse_mode=ParseMode.HTML)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Manejador global: registra el error y avisa al usuario sin detener el bot."""
    logger.error("Error no controlado procesando un update.", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        with contextlib.suppress(Exception):
            await update.effective_message.reply_text(UNEXPECTED_ERROR_MESSAGE)


async def _register_commands(application: Application) -> None:
    """Publica el menú de comandos en Telegram (botón "/" del chat). Un fallo no detiene el bot."""
    with contextlib.suppress(Exception):
        await application.bot.set_my_commands([BotCommand(c, d) for c, d in BOT_COMMANDS])


def build_application(agent: Agent) -> Application:
    """Crea la aplicación de Telegram y registra los manejadores."""
    application = ApplicationBuilder().token(settings.telegram_bot_token).post_init(_register_commands).build()
    application.bot_data["agent"] = agent
    application.bot_data["rate_limiter"] = RateLimiter(RATE_LIMIT_MESSAGES, RATE_LIMIT_WINDOW_SECONDS)
    application.bot_data["evidence"] = EvidenceStore()
    application.add_handler(CommandHandler(["start", "ayuda", "help"], start_command))
    application.add_handler(CommandHandler("evidencia", evidence_command))
    application.add_handler(CommandHandler("fuentes", sources_command))
    application.add_handler(CommandHandler("fuente", source_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_error_handler(error_handler)
    return application


def main() -> None:
    """Punto de entrada del contenedor: valida credenciales, arma el agente e inicia el polling."""
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # Evita filtrar el token en los logs.

    settings.require_secrets()  # Fail fast si faltan credenciales en .env.
    # Render (Web Service) define PORT y exige un puerto abierto. Se inicia ANTES de
    # construir el agente para que el healthcheck responda desde el primer segundo.
    # En local (sin PORT) no se abre ningún puerto.
    maybe_start_health_server(os.environ)
    agent = build_agent()
    application = build_application(agent)
    logger.info("Bot iniciado en modo Long Polling.")
    # drop_pending_updates: ignora mensajes acumulados mientras el bot estuvo apagado.
    try:
        application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)
    except InvalidToken:
        # La excepción de python-telegram-bot incluye el token COMPLETO en su mensaje;
        # se registra un aviso sin él para no filtrarlo en `docker compose logs`.
        logger.critical("Telegram rechazó TELEGRAM_BOT_TOKEN (revocado o inválido). "
                        "Actualiza el .env y reinicia el contenedor.")
        raise SystemExit(1) from None  # "from None": sin traceback encadenado que muestre el token.


if __name__ == "__main__":
    main()
