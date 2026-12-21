"""Email worker: zaseban proces koji salje imejlove iz reda u Redis-u.

Lokalno:    pipenv run python worker.py
U Docker-u: servis email-worker (pokrece ga docker compose up)
"""
import json
import logging
import signal
import smtplib
import time
from email.message import EmailMessage

import redis

from app.config import Config
from app.emails import FAILED_KEY, MAX_ATTEMPTS, QUEUE_KEY

log = logging.getLogger("email-worker")
RETRY_SECONDS = 2  # pauza pre ponovnog pokusaja: 2 s, pa 4 s
running = True


def send(msg, cfg=Config):
    email = EmailMessage()
    email["From"] = cfg.SMTP_FROM
    email["To"] = msg["to"]
    email["Subject"] = msg["subject"]
    email.set_content(msg["body"])

    if not cfg.SMTP_HOST:
        log.info("SMTP_HOST nije podesen, imejl samo ispisujem:\n%s", email)
        return
    with smtplib.SMTP(cfg.SMTP_HOST, cfg.SMTP_PORT, timeout=10) as smtp:
        if cfg.SMTP_TLS:
            smtp.starttls()
        if cfg.SMTP_USER:
            smtp.login(cfg.SMTP_USER, cfg.SMTP_PASSWORD)
        smtp.send_message(email)


def _is_valid(msg):
    attempts = msg.get("attempts", 0)
    return (
        all(isinstance(msg.get(k), str) for k in ("to", "subject", "body"))
        and isinstance(attempts, int) and not isinstance(attempts, bool) and attempts >= 0
    )


def process_one(r, cfg=Config, timeout=5):
    """Uzme jednu poruku iz reda i posalje je. Vraca False ako je red bio prazan."""
    item = r.brpop(QUEUE_KEY, timeout=timeout)  # ceka najvise `timeout` sekundi
    if item is None:
        return False
    raw = item[1]
    try:
        msg = json.loads(raw)
        valid = isinstance(msg, dict) and _is_valid(msg)
    except ValueError:
        valid = False
    if not valid:
        log.error("Neispravna poruka, prebacujem u %s: %r", FAILED_KEY, raw)
        r.lpush(FAILED_KEY, raw)
        return True

    try:
        send(msg, cfg)
        log.info("Poslato: '%s' -> %s", msg["subject"], msg["to"])
    except (OSError, smtplib.SMTPException) as e:  # server ne radi, pogresna lozinka...
        msg["attempts"] = msg.get("attempts", 0) + 1
        if msg["attempts"] < MAX_ATTEMPTS:
            log.warning("Slanje za %s nije uspelo (%s), pokusaj %d/%d",
                        msg["to"], e, msg["attempts"], MAX_ATTEMPTS)
            # Pauza zadrzi i ostale imejlove (najvise 2 + 4 s), ali ne bombarduje SMTP server
            time.sleep(RETRY_SECONDS * msg["attempts"])
            r.lpush(QUEUE_KEY, json.dumps(msg))  # na kraj reda, iza imejlova koji vec cekaju
        else:
            log.error("Odustajem od imejla za %s posle %d pokusaja: %s", msg["to"], MAX_ATTEMPTS, e)
            r.lpush(FAILED_KEY, json.dumps(msg))
    except Exception:  # sve ostalo (npr. naslov sa novim redom): ponavljanje ne bi pomoglo
        log.exception("Imejl za %s se ne moze poslati, prebacujem u %s", msg["to"], FAILED_KEY)
        r.lpush(FAILED_KEY, raw)
    return True


def stop(_signum, _frame):
    global running
    running = False


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
    signal.signal(signal.SIGTERM, stop)  # docker compose stop
    signal.signal(signal.SIGINT, stop)   # Ctrl+C

    r = redis.Redis.from_url(Config.REDIS_URL, decode_responses=True)
    log.info("Pokrenut, cekam imejlove u '%s' (SMTP: %s)", QUEUE_KEY, Config.SMTP_HOST or "samo ispis")
    while running:
        try:
            process_one(r)
        except (redis.ConnectionError, redis.TimeoutError):
            if not running:  # signal za gasenje je prekinuo cekanje na Redis
                break
            log.warning("Redis nije dostupan, pokusavam ponovo za 3 s")
            time.sleep(3)
    log.info("Zaustavljen")


if __name__ == "__main__":
    main()
