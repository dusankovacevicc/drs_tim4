from flask import current_app

from ..extensions import redis_client


def _fail_key(email):
    return f"auth:fail:{email}"


def _block_key(email):
    return f"auth:block:{email}"


def block_seconds_left(email):
    ttl = redis_client.ttl(_block_key(email))
    return ttl if ttl and ttl > 0 else 0


def register_failed_attempt(email):
    max_attempts = current_app.config["LOGIN_MAX_ATTEMPTS"]
    block_for = current_app.config["LOGIN_BLOCK_SECONDS"]

    key = _fail_key(email)
    attempts = redis_client.incr(key)
    if attempts == 1:
        redis_client.expire(key, block_for)

    if attempts >= max_attempts:
        redis_client.set(_block_key(email), "1", ex=block_for)
        redis_client.delete(key)
        return 0, block_for
    return max_attempts - attempts, 0


def reset_failed_attempts(email):
    redis_client.delete(_fail_key(email))