from datetime import UTC, datetime, timedelta

import pytest
import time_machine

from app.core.errors import TooManyRequestsError
from app.core.rate_limit import LoginRateLimiter

START = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)


def _fail(limiter: LoginRateLimiter, times: int, key: str = "ip|a@test.com") -> None:
    for _ in range(times):
        limiter.check(key)
        limiter.register_failure(key)


def test_permite_hasta_el_maximo_de_fallos() -> None:
    limiter = LoginRateLimiter(max_failures=5)
    _fail(limiter, 4)
    limiter.check("ip|a@test.com")  # quinto intento: permitido


def test_bloquea_despues_del_maximo() -> None:
    limiter = LoginRateLimiter(max_failures=5)
    _fail(limiter, 5)
    with pytest.raises(TooManyRequestsError):
        limiter.check("ip|a@test.com")


def test_otra_clave_no_se_bloquea() -> None:
    limiter = LoginRateLimiter(max_failures=5)
    _fail(limiter, 5)
    limiter.check("ip|b@test.com")


def test_la_ventana_se_libera_con_el_tiempo() -> None:
    limiter = LoginRateLimiter(max_failures=5, window_seconds=60)
    with time_machine.travel(START, tick=False):
        _fail(limiter, 5)
    with (
        time_machine.travel(START + timedelta(seconds=59), tick=False),
        pytest.raises(TooManyRequestsError),
    ):
        limiter.check("ip|a@test.com")
    with time_machine.travel(START + timedelta(seconds=61), tick=False):
        limiter.check("ip|a@test.com")


def test_un_login_exitoso_reinicia_el_contador() -> None:
    limiter = LoginRateLimiter(max_failures=5)
    _fail(limiter, 4)
    limiter.reset("ip|a@test.com")
    _fail(limiter, 4)
    limiter.check("ip|a@test.com")
