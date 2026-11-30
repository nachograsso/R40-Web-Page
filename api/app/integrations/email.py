"""Envío de emails transaccionales detrás de una interfaz (Resend, consola o fake)."""

import html
import logging
from dataclasses import dataclass, field
from pathlib import Path
from string import Template
from typing import Protocol

import httpx

from app.core.deps import AppSettings

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "templates" / "email"
RESEND_URL = "https://api.resend.com/emails"

# El logger de uvicorn ya imprime INFO en la consola de desarrollo.
logger = logging.getLogger("uvicorn.error")


class EmailError(Exception):
    """El proveedor no aceptó el email."""


class EmailSender(Protocol):
    def send(self, to: str, subject: str, html_body: str) -> None: ...


def render(template: str, **values: object) -> str:
    """Plantilla HTML de app/templates/email con los valores escapados."""
    source = (TEMPLATES_DIR / f"{template}.html").read_text(encoding="utf-8")
    return Template(source).substitute({k: html.escape(str(v)) for k, v in values.items()})


class ResendEmailSender:
    def __init__(self, api_key: str, sender: str, client: httpx.Client | None = None) -> None:
        self._api_key = api_key
        self._sender = sender
        self._client = client or httpx.Client(timeout=10)

    def send(self, to: str, subject: str, html_body: str) -> None:
        try:
            response = self._client.post(
                RESEND_URL,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={"from": self._sender, "to": [to], "subject": subject, "html": html_body},
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise EmailError(f"Resend rechazó el email a {to}: {exc}") from exc


class ConsoleEmailSender:
    """Para desarrollo local: muestra el email en la consola en vez de enviarlo."""

    def send(self, to: str, subject: str, html_body: str) -> None:
        logger.info("EMAIL (no enviado) para=%s asunto=%r\n%s", to, subject, html_body)


@dataclass
class SentEmail:
    to: str
    subject: str
    html: str


@dataclass
class FakeEmailSender:
    """Para tests: guarda los emails enviados."""

    sent: list[SentEmail] = field(default_factory=list)

    def send(self, to: str, subject: str, html_body: str) -> None:
        self.sent.append(SentEmail(to, subject, html_body))


def get_email_sender(settings: AppSettings) -> EmailSender:
    if settings.resend_api_key:
        return ResendEmailSender(settings.resend_api_key, settings.email_from)
    return ConsoleEmailSender()
