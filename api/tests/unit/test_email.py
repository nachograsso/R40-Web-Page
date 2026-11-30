import httpx
import pytest
import respx

from app.core.config import Settings
from app.integrations.email import (
    RESEND_URL,
    ConsoleEmailSender,
    EmailError,
    ResendEmailSender,
    get_email_sender,
    render,
)


@respx.mock
def test_resend_envia_el_email() -> None:
    route = respx.post(RESEND_URL).mock(return_value=httpx.Response(200, json={"id": "abc"}))

    ResendEmailSender("re_test", "R40 <no-reply@r40.com.ar>").send(
        "ana@test.com", "Hola", "<p>x</p>"
    )

    request = route.calls.last.request
    assert request.headers["Authorization"] == "Bearer re_test"
    assert b'"to":["ana@test.com"]' in request.content.replace(b" ", b"")


@respx.mock
def test_resend_con_error_lanza_email_error() -> None:
    respx.post(RESEND_URL).mock(return_value=httpx.Response(422, json={"message": "inválido"}))

    with pytest.raises(EmailError):
        ResendEmailSender("re_test", "R40 <x@r40.com.ar>").send("ana@test.com", "Hola", "<p>x</p>")


def test_sin_api_key_usa_la_consola() -> None:
    settings = Settings(_env_file=None, environment="test")
    assert isinstance(get_email_sender(settings), ConsoleEmailSender)

    settings = Settings(_env_file=None, environment="test", resend_api_key="re_x")
    assert isinstance(get_email_sender(settings), ResendEmailSender)


def test_la_plantilla_escapa_los_valores() -> None:
    html = render("password_reset", name="<script>", link="https://x", minutes=60)

    assert "&lt;script&gt;" in html
    assert "<script>" not in html
