"""Pruebas de ``src/config.py``: validación de enteros y de credenciales."""

import dataclasses

import pytest

from src.config import _get_int, load_settings


def test_get_int_reads_valid_value(monkeypatch):
    monkeypatch.setenv("X_TEST", "7")
    assert _get_int("X_TEST", 1) == 7


@pytest.mark.parametrize("value", ["abc", "0", "-3"])
def test_get_int_rejects_invalid_values(monkeypatch, value):
    monkeypatch.setenv("X_TEST", value)
    with pytest.raises(ValueError):
        _get_int("X_TEST", 1)


def test_settings_are_immutable():
    with pytest.raises(dataclasses.FrozenInstanceError):
        load_settings().rag_top_k = 10


@pytest.mark.parametrize(
    "key, token, missing",
    [("", "tok", "DEEPSEEK_API_KEY"), ("sk-reemplazar-por-tu-clave", "tok", "DEEPSEEK_API_KEY"),
     ("sk-real", "reemplazar-por-tu-token", "TELEGRAM_BOT_TOKEN")],
)
def test_require_secrets_detects_missing_or_placeholder(key, token, missing):
    settings = dataclasses.replace(load_settings(), deepseek_api_key=key, telegram_bot_token=token)
    with pytest.raises(RuntimeError, match=missing):
        settings.require_secrets()


def test_require_secrets_passes_with_real_values():
    dataclasses.replace(load_settings(), deepseek_api_key="sk-x", telegram_bot_token="1:abc").require_secrets()
