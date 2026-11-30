"""
Módulo ``bot`` — Canal de Telegram en modo Long Polling.

Propósito:
    Recibir los mensajes de Telegram, entregarlos al pipeline (``Agent.answer``)
    y devolver la respuesta, mostrando "escribiendo..." mientras se procesa.

Por qué Long Polling:
    El bot pregunta periódicamente a Telegram si hay mensajes nuevos
    (``getUpdates``). No necesita dominio, IP pública fija ni certificado HTTPS,
    a diferencia de un webhook. Por eso funciona tal cual en la VM de Azure.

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
import time
from collections import defaultdict, deque

from telegram import Update
from telegram.constants import ChatAction
from telegram.error import InvalidToken
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from src.config import settings
from src.router import Agent, build_agent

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
    "Mis respuestas citan el documento y la sección de donde salen."
)
RATE_LIMIT_MESSAGE = "Estás enviando muchos mensajes seguidos. Espera un minuto e intenta de nuevo."
UNEXPECTED_ERROR_MESSAGE = "Ocurrió un error inesperado. Intenta de nuevo en unos segundos."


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
    for part in split_message(response.text):
        await message.reply_text(part)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Manejador global: registra el error y avisa al usuario sin detener el bot."""
    logger.error("Error no controlado procesando un update.", exc_info=context.error)
    if isinstance(update, Update) and update.effective_message:
        with contextlib.suppress(Exception):
            await update.effective_message.reply_text(UNEXPECTED_ERROR_MESSAGE)


def build_application(agent: Agent) -> Application:
    """Crea la aplicación de Telegram y registra los manejadores."""
    application = ApplicationBuilder().token(settings.telegram_bot_token).build()
    application.bot_data["agent"] = agent
    application.bot_data["rate_limiter"] = RateLimiter(RATE_LIMIT_MESSAGES, RATE_LIMIT_WINDOW_SECONDS)
    application.add_handler(CommandHandler(["start", "ayuda", "help"], start_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_error_handler(error_handler)
    return application


def main() -> None:
    """Punto de entrada del contenedor: valida credenciales, arma el agente e inicia el polling."""
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)  # Evita filtrar el token en los logs.

    settings.require_secrets()  # Fail fast si faltan credenciales en .env.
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
