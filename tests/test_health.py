"""
Pruebas de ``src/health.py`` (healthcheck HTTP para Render) y de su integración en
``src.bot.main``: con ``PORT`` se abre el puerto ANTES de construir el agente; sin
``PORT`` (local) no se abre ninguno. No se conecta a Telegram ni levanta Docker.
"""

import json
import socket
import threading
import urllib.request

import pytest

from src.health import HEALTH_BODY, maybe_start_health_server, parse_port, start_health_server


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


@pytest.fixture
def server():
    srv = start_health_server(port=0, host="127.0.0.1")
    yield srv
    srv.shutdown()
    srv.server_close()


def _request(srv, path="/", method="GET"):
    url = f"http://127.0.0.1:{srv.server_address[1]}{path}"
    with urllib.request.urlopen(urllib.request.Request(url, method=method), timeout=5) as resp:
        return resp.status, resp.headers.get("Content-Type"), resp.read()


class TestHealthServer:
    @pytest.mark.parametrize("path", ["/", "/health", "/healthz", "/cualquier/ruta?x=1"])
    def test_any_get_returns_200_status_ok_json(self, server, path):
        status, content_type, body = _request(server, path)
        assert status == 200 and content_type == "application/json"
        assert json.loads(body) == {"status": "ok"}

    def test_head_returns_200_without_body(self, server):
        status, _, body = _request(server, "/", method="HEAD")
        assert status == 200 and body == b""

    def test_runs_in_daemon_thread(self, server):
        thread = next(t for t in threading.enumerate() if t.name == "health-server")
        assert thread.daemon and thread.is_alive()

    def test_body_constant(self):
        assert json.loads(HEALTH_BODY) == {"status": "ok"}


class TestPortParsing:
    @pytest.mark.parametrize("environ", [{}, {"PORT": ""}, {"PORT": "   "}])
    def test_no_port_means_local_and_no_server(self, environ):
        assert parse_port(environ) is None
        assert maybe_start_health_server(environ) is None

    @pytest.mark.parametrize("raw", ["abc", "0", "-1", "70000", "10.5"])
    def test_invalid_port_is_ignored_without_crashing(self, raw):
        assert parse_port({"PORT": raw}) is None

    def test_valid_port_from_render(self):
        assert parse_port({"PORT": " 10000 "}) == 10000

    def test_maybe_start_opens_the_given_port(self):
        port = _free_port()
        srv = maybe_start_health_server({"PORT": str(port)})
        try:
            assert srv.server_address[1] == port
            assert _request(srv, "/health")[0] == 200
        finally:
            srv.shutdown()
            srv.server_close()


class TestBotMainIntegration:
    @staticmethod
    def _patch_main(monkeypatch, calls):
        import src.bot as bot

        class FakeApplication:
            def run_polling(self, **kwargs):
                calls.append("polling")

        monkeypatch.setattr(bot.settings.__class__, "require_secrets", lambda self: None)
        monkeypatch.setattr(bot, "build_agent", lambda: calls.append("agent"))
        monkeypatch.setattr(bot, "build_application", lambda agent: FakeApplication())
        return bot

    def test_with_port_healthcheck_starts_before_agent_and_polling(self, monkeypatch):
        calls = []
        bot = self._patch_main(monkeypatch, calls)
        monkeypatch.setenv("PORT", "10000")
        monkeypatch.setattr(bot, "maybe_start_health_server",
                            lambda environ: calls.append(f"health:{environ.get('PORT')}"))

        bot.main()

        assert calls == ["health:10000", "agent", "polling"]

    def test_without_port_no_server_and_polling_runs(self, monkeypatch):
        calls = []
        bot = self._patch_main(monkeypatch, calls)
        monkeypatch.delenv("PORT", raising=False)
        before = {t.name for t in threading.enumerate()}

        bot.main()

        assert calls == ["agent", "polling"]
        assert "health-server" not in {t.name for t in threading.enumerate()} - before
