"""Límite de intentos fallidos de login por IP + email.

En memoria: alcanza porque la API corre en una sola instancia (Railway). Si se
escalara a varias, habría que moverlo a Redis o a la base.
"""

import threading
import time
from collections import defaultdict, deque

from fastapi import Request

from app.core.errors import TooManyRequestsError


class LoginRateLimiter:
    def __init__(self, max_failures: int = 5, window_seconds: float = 60) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def _prune(self, key: str, now: float) -> deque[float]:
        failures = self._failures[key]
        while failures and failures[0] <= now - self.window_seconds:
            failures.popleft()
        if not failures:
            del self._failures[key]
        return failures

    def check(self, key: str) -> None:
        """Lanza 429 si la clave ya agotó sus intentos dentro de la ventana."""
        now = time.time()
        with self._lock:
            failures = self._prune(key, now)
            if len(failures) >= self.max_failures:
                retry_after = int(failures[0] + self.window_seconds - now) + 1
                raise TooManyRequestsError(
                    "Demasiados intentos. Probá de nuevo en un minuto.",
                    details={"retry_after_seconds": retry_after},
                )

    def register_failure(self, key: str) -> None:
        with self._lock:
            self._failures[key].append(time.time())

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)


def login_key(request: Request, email: str) -> str:
    ip = request.client.host if request.client else "desconocida"
    return f"{ip}|{email.strip().lower()}"


def get_login_limiter(request: Request) -> LoginRateLimiter:
    """Un limitador por instancia de la app (los tests crean apps nuevas)."""
    return request.app.state.login_limiter
