import socket

import pytest


@pytest.fixture(autouse=True)
def prevent_real_network_connections(monkeypatch):
    """Модульные проверки не должны подключаться к БД, Telegram или облаку."""

    def blocked_connect(*args, **kwargs):
        raise AssertionError("Настоящее сетевое подключение запрещено в tests/unit")

    monkeypatch.setattr(socket.socket, "connect", blocked_connect)
