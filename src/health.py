"""
Módulo ``health`` — Healthcheck HTTP mínimo para plataformas tipo Render.com.

Por qué existe:
    Render (Web Service) exige que el contenedor escuche en el puerto de la variable
    ``PORT`` y responda HTTP; si no, marca el despliegue como fallido. El bot NO
    necesita HTTP: usa Long Polling (conexiones SALIENTES a Telegram). Este servidor
    existe solo para el healthcheck y para que un monitor externo (UptimeRobot,
    cron-job.org) evite que el plan gratuito apague el servicio por inactividad.

Diseño:
    - Solo se activa si la variable ``PORT`` está definida (Render). En local, sin
      ``PORT``, no abre ningún puerto (YAGNI y menor superficie de ataque).
    - ``ThreadingHTTPServer`` (subclase de ``http.server.HTTPServer``) en un hilo
      DAEMON: corre aparte del bucle de eventos de ``run_polling`` y muere junto con
      el proceso principal. No comparte estado con el agente.
    - Responde ``200 {"status": "ok"}`` a cualquier ``GET`` (y ``HEAD``). No expone
      datos del agente ni del corpus.
"""

import json
import logging
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Mapping

logger = logging.getLogger(__name__)

HEALTH_BODY = json.dumps({"status": "ok"}).encode("utf-8")
MIN_PORT, MAX_PORT = 1, 65535


class HealthHandler(BaseHTTPRequestHandler):
    """Responde 200 OK con ``{"status": "ok"}`` a cualquier ruta."""

    def _send_headers(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(HEALTH_BODY)))
        self.end_headers()

    def do_GET(self) -> None:  # noqa: N802 — nombre exigido por BaseHTTPRequestHandler.
        self._send_headers()
        self.wfile.write(HEALTH_BODY)

    def do_HEAD(self) -> None:  # noqa: N802
        self._send_headers()

    def log_message(self, format: str, *args) -> None:  # noqa: A002
        """Silencia el log por petición: un monitor cada 5 minutos llenaría los logs."""


def start_health_server(port: int, host: str = "0.0.0.0") -> ThreadingHTTPServer:
    """
    Inicia el servidor en un hilo daemon y lo devuelve (para poder cerrarlo en pruebas).

    Args:
        port: Puerto TCP (0 = uno libre, útil en pruebas).
        host: "0.0.0.0" para aceptar conexiones desde fuera del contenedor.
    """
    server = ThreadingHTTPServer((host, port), HealthHandler)
    thread = threading.Thread(target=server.serve_forever, name="health-server", daemon=True)
    thread.start()
    logger.info("Healthcheck HTTP escuchando en %s:%d", host, server.server_address[1])
    return server


def parse_port(environ: Mapping[str, str]) -> int | None:
    """
    Lee y valida ``PORT``. Devuelve None si no está definida o no es un puerto válido
    (en ese caso se registra un aviso y el bot sigue funcionando sin healthcheck).
    """
    raw = (environ.get("PORT") or "").strip()
    if not raw:
        return None
    try:
        port = int(raw)
    except ValueError:
        logger.warning("PORT=%r no es un número; no se inicia el healthcheck.", raw)
        return None
    if not MIN_PORT <= port <= MAX_PORT:
        logger.warning("PORT=%d fuera de rango; no se inicia el healthcheck.", port)
        return None
    return port


def maybe_start_health_server(environ: Mapping[str, str]) -> ThreadingHTTPServer | None:
    """Inicia el healthcheck solo si ``PORT`` está definida y es válida (Render)."""
    port = parse_port(environ)
    return start_health_server(port) if port is not None else None
