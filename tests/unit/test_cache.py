from unittest.mock import Mock, patch

import pytest
from redis.exceptions import (
    ConnectionError as RedisConnectionError,
    TimeoutError as RedisTimeoutError,
)

from utils.cache import cache_result


def test_cache_hit_and_null_result():
    cache = Mock()
    cache.get.return_value = "null"
    work = Mock()
    work.__name__ = "calculate"
    with patch("utils.cache.get_cache_client", return_value=cache):
        assert cache_result()(work)() is None
    work.assert_not_called()


@pytest.mark.parametrize("operation", ["read", "write", "invalid_json"])
def test_cache_failure_preserves_result(operation):
    cache = Mock()
    cache.get.return_value = None
    if operation == "read": cache.get.side_effect = OSError("offline")
    if operation == "write": cache.setex.side_effect = OSError("offline")
    if operation == "invalid_json": cache.get.return_value = "broken"
    def calculate(): return [1, 2]
    with patch("utils.cache.get_cache_client", return_value=cache):
        assert cache_result()(calculate)() == [1, 2]
    if operation == "read":
        cache.setex.assert_not_called()
    else:
        cache.setex.assert_called_once()


@pytest.mark.parametrize("error_type", [OSError, RedisConnectionError, RedisTimeoutError])
def test_network_read_failure_skips_write_and_preserves_result(error_type):
    cache = Mock()
    cache.get.side_effect = error_type("offline")

    def calculate():
        return [1, 2]

    with patch("utils.cache.get_cache_client", return_value=cache):
        assert cache_result()(calculate)() == [1, 2]
    cache.setex.assert_not_called()


def test_cache_is_retried_on_next_call_after_read_failure():
    cache = Mock()
    cache.get.side_effect = [RedisConnectionError("offline"), None]
    calls = []

    @cache_result(ttl=600)
    def calculate():
        calls.append(1)
        return len(calls)

    with patch("utils.cache.get_cache_client", return_value=cache):
        assert calculate() == 1
        cache.setex.assert_not_called()
        assert calculate() == 2

    assert cache.get.call_count == 2
    cache.setex.assert_called_once()
    assert cache.setex.call_args.args[1:] == (600, "2")


def test_operation_errors_are_not_hidden_by_cache():
    cache = Mock(); cache.get.return_value = None
    def fail(): raise RuntimeError("operation failed")
    with patch("utils.cache.get_cache_client", return_value=cache), pytest.raises(RuntimeError):
        cache_result()(fail)()
