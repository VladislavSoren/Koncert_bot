from unittest.mock import Mock, patch

import pytest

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


def test_operation_errors_are_not_hidden_by_cache():
    cache = Mock(); cache.get.return_value = None
    def fail(): raise RuntimeError("operation failed")
    with patch("utils.cache.get_cache_client", return_value=cache), pytest.raises(RuntimeError):
        cache_result()(fail)()
