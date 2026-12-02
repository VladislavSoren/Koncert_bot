"""Необязательный кеш: его отказ не останавливает основную операцию."""

import functools
import hashlib
import json
import logging
import os
from functools import lru_cache

try:
    import redis
except ImportError:
    redis = None

logger = logging.getLogger(__name__)
CONNECTION_ERRORS = (OSError,)
CACHE_ERRORS = (OSError, ValueError, TypeError)
if redis is not None:
    CONNECTION_ERRORS += (
        redis.exceptions.ConnectionError,
        redis.exceptions.TimeoutError,
    )
    CACHE_ERRORS += (redis.exceptions.RedisError,)


@lru_cache(maxsize=1)
def get_cache_client():
    if redis is None:
        return None
    return redis.Redis(
        host=os.getenv("REDIS_HOST", "redis"), port=int(os.getenv("REDIS_PORT", "6379")),
        decode_responses=True, socket_connect_timeout=0.25, socket_timeout=0.25,
    )


def cache_result(ttl=3600):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            digest = hashlib.sha256(repr((args, sorted(kwargs.items()))).encode()).hexdigest()
            key = f"{func.__module__}:{func.__name__}:{digest}"
            cache = None
            try:
                cache = get_cache_client()
                cached = cache.get(key) if cache is not None else None
                if cached is not None:
                    return json.loads(cached)
            except CONNECTION_ERRORS:
                cache = None
                logger.warning("Redis недоступен, текущий вызов выполняется без кеша")
            except CACHE_ERRORS:
                logger.warning("Кеш чтения недоступен, выполняется основная операция")
            result = func(*args, **kwargs)
            if cache is not None:
                try:
                    cache.setex(key, ttl, json.dumps(result))
                except CACHE_ERRORS:
                    logger.warning("Результат получен, сохранить его в кеш не удалось")
            return result
        return wrapper
    return decorator
