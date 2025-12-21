import redis
import json
import functools
import hashlib

r = redis.Redis(host='redis', port=6379, decode_responses=True)

def cache_result(ttl=3600):
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = f"{func.__module__}:{func.__name__}"
            if args or kwargs:
                arg_hash = hashlib.md5(
                    str((args, sorted(kwargs.items()))).encode()
                ).hexdigest()[:8]
                key = f"{key}:{arg_hash}"
            
            cached = r.get(key)
            if cached:
                return json.loads(cached)
            
            result = func(*args, **kwargs)
            r.setex(key, ttl, json.dumps(result))
            return result
        return wrapper
    return decorator
