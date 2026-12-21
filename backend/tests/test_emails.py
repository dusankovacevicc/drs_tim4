import json
import smtplib

import fakeredis
import pytest
import redis

import worker
from app.config import Config
from app.emails import FAILED_KEY, QUEUE_KEY, send_email
from app.extensions import redis_client


class SmtpConfig(Config):
    SMTP_HOST = "smtp.test"


class FakeSMTP:
    """Umesto pravog SMTP servera: pamti poslate poruke ili baca gresku."""

    sent = []
    fail = False

    def __init__(self, host, port, timeout=None):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        pass

    def login(self, user, password):
        pass

    def send_message(self, message):
        if FakeSMTP.fail:
            raise smtplib.SMTPException("server ne radi")
        FakeSMTP.sent.append(message)


@pytest.fixture
def r(monkeypatch):
    FakeSMTP.sent, FakeSMTP.fail = [], False
    monkeypatch.setattr(worker.smtplib, "SMTP", FakeSMTP)
    monkeypatch.setattr(worker, "RETRY_SECONDS", 0)
    return fakeredis.FakeRedis(decode_responses=True)


def queue(r, to="ana@test.com", attempts=0):
    r.lpush(QUEUE_KEY, json.dumps({"to": to, "subject": "Naslov", "body": "Tekst", "attempts": attempts}))


def test_send_email_samo_stavlja_u_red(app):
    send_email("ana@test.com", "Naslov", "Tekst")
    msg = json.loads(redis_client.rpop(QUEUE_KEY))
    assert msg == {"to": "ana@test.com", "subject": "Naslov", "body": "Tekst", "attempts": 0}


def test_worker_salje_imejl(r):
    queue(r)
    assert worker.process_one(r, SmtpConfig, timeout=1) is True
    sent = FakeSMTP.sent[0]
    assert sent["To"] == "ana@test.com" and sent["Subject"] == "Naslov"
    assert sent.get_content().strip() == "Tekst"
    assert r.llen(QUEUE_KEY) == 0


def test_worker_salje_redom_kojim_su_stigli(r):
    queue(r, "prvi@test.com")
    queue(r, "drugi@test.com")
    worker.process_one(r, SmtpConfig, timeout=1)
    worker.process_one(r, SmtpConfig, timeout=1)
    assert [m["To"] for m in FakeSMTP.sent] == ["prvi@test.com", "drugi@test.com"]


def test_neuspesno_slanje_se_ponavlja_pa_odustaje(r):
    FakeSMTP.fail = True
    queue(r)
    worker.process_one(r, SmtpConfig, timeout=1)
    assert json.loads(r.lindex(QUEUE_KEY, 0))["attempts"] == 1
    worker.process_one(r, SmtpConfig, timeout=1)
    assert json.loads(r.lindex(QUEUE_KEY, 0))["attempts"] == 2
    worker.process_one(r, SmtpConfig, timeout=1)
    assert r.llen(QUEUE_KEY) == 0
    assert json.loads(r.lindex(FAILED_KEY, 0))["attempts"] == 3


def test_neispravna_poruka_ne_rusi_worker(r):
    r.lpush(QUEUE_KEY, "ovo nije json")
    r.lpush(QUEUE_KEY, json.dumps({"to": "ana@test.com"}))
    assert worker.process_one(r, SmtpConfig, timeout=1) is True
    assert worker.process_one(r, SmtpConfig, timeout=1) is True
    assert r.llen(FAILED_KEY) == 2 and FakeSMTP.sent == []


@pytest.mark.parametrize("bad", [
    {"to": "ana@test.com", "subject": "Red\nBcc: svi@test.com", "body": "Tekst"},  # novi red u naslovu
    {"to": "ana@test.com", "subject": "Naslov", "body": None},
    {"to": "ana@test.com", "subject": 5, "body": "Tekst"},
    ["nije", "recnik"],
    {"to": "ana@test.com", "subject": "Naslov", "body": "Tekst", "attempts": "x"},
    {"to": "ana@test.com", "subject": "Naslov", "body": "Tekst", "attempts": -1},
])
def test_poruka_koja_se_ne_moze_poslati_ide_u_failed(r, bad):
    r.lpush(QUEUE_KEY, json.dumps(bad))
    queue(r, "sledeci@test.com")  # stigao posle; mora da ode i pored loseg pre njega
    assert worker.process_one(r, SmtpConfig, timeout=1) is True
    assert worker.process_one(r, SmtpConfig, timeout=1) is True
    assert r.llen(FAILED_KEY) == 1
    assert [m["To"] for m in FakeSMTP.sent] == ["sledeci@test.com"]


def test_send_email_cisti_naslov_i_telo(app):
    send_email("ana@test.com\r\n", "Red\r\nBcc: svi@test.com", None)
    msg = json.loads(redis_client.rpop(QUEUE_KEY))
    assert msg["to"] == "ana@test.com"
    assert msg["subject"] == "Red Bcc: svi@test.com"
    assert msg["body"] == ""


def test_send_email_kad_redis_ne_radi(app):
    class DownRedis:
        def lpush(self, *args):
            raise redis.ConnectionError("Redis ne radi")

    redis_client.init_app(app, DownRedis())
    assert send_email("ana@test.com", "Naslov", "Tekst") is False


def test_bez_smtp_servera_samo_ispise(r, caplog):
    class NoSmtp(Config):
        SMTP_HOST = ""

    caplog.set_level("INFO")
    queue(r)
    worker.process_one(r, NoSmtp, timeout=1)
    assert FakeSMTP.sent == [] and "Naslov" in caplog.text


def test_komanda_test_email(app):
    result = app.test_cli_runner().invoke(args=["test-email", "ana@test.com"])
    assert result.exit_code == 0
    assert json.loads(redis_client.rpop(QUEUE_KEY))["to"] == "ana@test.com"
