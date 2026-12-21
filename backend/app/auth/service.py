"""Redis logika za autentifikaciju: neuspesne prijave, blokada i crna lista tokena."""
import time

from flask import current_app

from ..extensions import redis_client


def _fail_key(email):
    return f"auth:fail:{email}"


def _block_key(email):
    return f"auth:block:{email}"


def block_seconds_left(email):
    """Koliko sekundi je jos blokiran; 0 ako nije."""
    ttl = redis_client.ttl(_block_key(email))
    return ttl if ttl and ttl > 0 else 0


def register_failed_attempt(email):
    """Povecava brojac. Vraca (preostali_pokusaji, blokiran_sekundi)."""
    max_attempts = current_app.config["LOGIN_MAX_ATTEMPTS"]
    block_for = current_app.config["LOGIN_BLOCK_SECONDS"]

    key = _fail_key(email)
    attempts = redis_client.incr(key)
    if attempts == 1:
        # brojac ne zivi zauvek: stari promasaji isteknu posle 15 min
        redis_client.expire(key, block_for)

    if attempts >= max_attempts:
        # Brojac se NE brise: istovremeni zahtevi koji su vec prosli proveru blokade
        # nastavljaju da broje 4, 5, 6... i svi dobiju 429. Kljuc sam istekne (TTL).
        redis_client.set(_block_key(email), "1", ex=block_for)
        return 0, block_for
    return max_attempts - attempts, 0


def minutes_rounded_up(seconds):
    """900 -> 15, 61 -> 2, 1 -> 1 (zaokruzivanje navise)."""
    return -(-seconds // 60)


def reset_failed_attempts(email):
    redis_client.delete(_fail_key(email))


def _blacklist_key(jti):
    return f"auth:blacklist:{jti}"


def blacklist_token(jti, exp_timestamp):
    """Token je na crnoj listi do svog isteka; posle toga Redis sam brise kljuc."""
    ttl = int(exp_timestamp - time.time())
    if ttl > 0:
        redis_client.set(_blacklist_key(jti), "1", ex=ttl)


def is_blacklisted(jti):
    return redis_client.exists(_blacklist_key(jti)) == 1
