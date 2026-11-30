"""
Pruebas de ``src/bot.py`` sin conectarse a Telegram: utilidades puras y el
manejador de mensajes con objetos simulados (AsyncMock).
"""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.bot import (
    RATE_LIMIT_MESSAGE,
    WELCOME_MESSAGE,
    RateLimiter,
    handle_message,
    split_message,
    start_command,
)


class TestRateLimiter:
    def test_allows_up_to_limit_then_blocks(self):
        limiter = RateLimiter(limit=2, window=60)
        assert [limiter.allow("u", now=t) for t in (0, 1, 2)] == [True, True, False]

    def test_window_slides(self):
        limiter = RateLimiter(limit=1, window=10)
        assert limiter.allow("u", now=0)
        assert not limiter.allow("u", now=5)
        assert limiter.allow("u", now=10)

    def test_users_are_independent(self):
        limiter = RateLimiter(limit=1, window=60)
        assert limiter.allow("a", now=0) and limiter.allow("b", now=0)


class TestSplitMessage:
    def test_short_text_is_one_part(self):
        assert split_message("hola") == ["hola"]

    def test_splits_on_newlines_within_limit(self):
        text = "\n".join(["linea" * 10] * 50)
        parts = split_message(text, limit=200)
        assert all(len(p) <= 200 for p in parts)
        assert "".join(parts).replace("\n", "") == text.replace("\n", "")

    def test_hard_cut_when_no_separators(self):
        assert split_message("x" * 25, limit=10) == ["x" * 10, "x" * 10, "x" * 5]


def _update(text="¿Qué es CQRS?", user_id=99):
    message = SimpleNamespace(text=text, chat_id=1, reply_text=AsyncMock())
    return SimpleNamespace(effective_message=message, effective_user=SimpleNamespace(id=user_id))


def _context(agent, limiter=None):
    application = SimpleNamespace(bot_data={"agent": agent, "rate_limiter": limiter or RateLimiter(10, 60)})
    return SimpleNamespace(application=application, bot=SimpleNamespace(send_chat_action=AsyncMock()))


def _agent(text="Respuesta del agente"):
    trace = SimpleNamespace(category="patron", route_taken="RAG", latency_seconds=0.5)
    agent = MagicMock()
    agent.answer.return_value = SimpleNamespace(text=text, trace=trace)
    return agent


class TestHandlers:
    def test_message_goes_through_agent_with_typing_and_reply(self):
        update, agent = _update(), _agent()
        context = _context(agent)

        asyncio.run(handle_message(update, context))

        agent.answer.assert_called_once_with("¿Qué es CQRS?", "99")
        update.effective_message.reply_text.assert_awaited_once_with("Respuesta del agente")
        context.bot.send_chat_action.assert_awaited()  # mostró "escribiendo..."

    def test_long_answers_are_sent_in_several_messages(self):
        update = _update()
        asyncio.run(handle_message(update, _context(_agent("palabra " * 1000))))
        assert update.effective_message.reply_text.await_count == 2

    def test_rate_limited_user_does_not_reach_agent(self):
        update, agent = _update(), _agent()
        limiter = RateLimiter(limit=0, window=60)
        asyncio.run(handle_message(update, _context(agent, limiter)))
        agent.answer.assert_not_called()
        update.effective_message.reply_text.assert_awaited_once_with(RATE_LIMIT_MESSAGE)

    def test_start_command_sends_welcome(self):
        update = _update("/start")
        asyncio.run(start_command(update, _context(_agent())))
        update.effective_message.reply_text.assert_awaited_once_with(WELCOME_MESSAGE)

    @pytest.mark.parametrize("message", [None, SimpleNamespace(text=None)])
    def test_ignores_updates_without_text(self, message):
        agent = _agent()
        update = SimpleNamespace(effective_message=message, effective_user=None)
        asyncio.run(handle_message(update, _context(agent)))
        agent.answer.assert_not_called()


class TestHealthServer:
    """Servidor HTTP de salud para Hugging Face Spaces (puerto 0 = puerto libre en pruebas)."""

    @pytest.fixture
    def server(self):
        from src.bot import start_health_server

        srv = start_health_server(port=0, host="127.0.0.1")
        yield srv
        srv.shutdown()
        srv.server_close()

    @staticmethod
    def _get(server, path):
        import urllib.error
        import urllib.request

        url = f"http://127.0.0.1:{server.server_address[1]}{path}"
        try:
            with urllib.request.urlopen(url, timeout=5) as response:
                return response.status, response.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.read().decode()

    @pytest.mark.parametrize("path", ["/health", "/", "/health?probe=1"])
    def test_health_and_root_return_200_ok(self, server, path):
        assert self._get(server, path) == (200, "OK")

    def test_unknown_path_returns_404(self, server):
        assert self._get(server, "/admin")[0] == 404

    def test_runs_in_daemon_thread(self, server):
        import threading

        thread = next(t for t in threading.enumerate() if t.name == "health-server")
        assert thread.daemon and thread.is_alive()


def test_invalid_token_exits_without_leaking_it(monkeypatch, caplog, capsys):
    """Si Telegram rechaza el token, el proceso sale con código 1 y el token no aparece en logs."""
    import src.bot as bot
    from telegram.error import InvalidToken

    secret = "123456:SECRETO-QUE-NO-DEBE-APARECER"

    class FakeApplication:
        def run_polling(self, **kwargs):
            raise InvalidToken(f"The token `{secret}` was rejected by the server.")

    monkeypatch.setattr(bot, "start_health_server", lambda port: None)
    monkeypatch.setattr(bot, "build_agent", lambda: None)
    monkeypatch.setattr(bot, "build_application", lambda agent: FakeApplication())
    monkeypatch.setattr(bot.settings.__class__, "require_secrets", lambda self: None)

    with pytest.raises(SystemExit) as exit_info:
        bot.main()

    assert exit_info.value.code == 1
    assert exit_info.value.__context__ is None or exit_info.value.__suppress_context__
    output = caplog.text + capsys.readouterr().err
    assert "rechazó TELEGRAM_BOT_TOKEN" in caplog.text
    assert secret not in output
