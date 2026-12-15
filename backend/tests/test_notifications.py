"""F-19 : notifications par e-mail, vérifiées contre un faux serveur SMTP."""

import socketserver
import threading
from collections.abc import Iterator

import pytest
from pydantic import SecretStr

from app.core.config import Settings, get_settings
from app.domain.etats import StatutDemande
from app.services import notifications
from app.services.notifications import Notification, send
from tests.conftest import Api
from tests.helpers import V1, submit


class _Handler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        received: list[str] = self.server.received  # type: ignore[attr-defined]
        self.wfile.write(b"220 test\r\n")
        while line := self.rfile.readline():
            command = line.strip().upper()
            if command == b"DATA":
                self.wfile.write(b"354 ok\r\n")
                body = []
                while (part := self.rfile.readline()) != b".\r\n":
                    body.append(part)
                received.append(b"".join(body).decode())
            elif command == b"QUIT":
                self.wfile.write(b"221 bye\r\n")
                return
            self.wfile.write(b"250 ok\r\n")


@pytest.fixture
def smtp(monkeypatch: pytest.MonkeyPatch, configured: None) -> Iterator[list[str]]:
    server = socketserver.ThreadingTCPServer(("127.0.0.1", 0), _Handler)
    server.received = []  # type: ignore[attr-defined]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("SCORING_SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SCORING_SMTP_PORT", str(server.server_address[1]))
    monkeypatch.setenv("SCORING_SMTP_STARTTLS", "false")
    get_settings.cache_clear()
    yield server.received  # type: ignore[attr-defined]
    server.shutdown()
    server.server_close()


def test_messages_of_a_contested_rejection(
    smtp: list[str], api: Api, clients: dict[str, int]
) -> None:
    conseiller = api("CONSEILLER")
    identifier = submit(conseiller, clients, "D005")  # rejet : le créateur est prévenu
    conseiller.post(f"{V1}/demandes/{identifier}/contester", json={"motif": "Erreur de saisie"})
    body = {"decision": "APPROUVEE", "motif": "Revenus vérifiés"}
    api("ANALYSTE").post(f"{V1}/demandes/{identifier}/decision", json=body)
    recipients = [next(x for x in m.splitlines() if x.startswith("To:")) for m in smtp]
    assert recipients == [
        "To: conseiller@example.com",
        "To: analyste@example.com",
        "To: conseiller@example.com",
    ]
    for message in smtp:
        assert "D005" in message
        for private in ("Fotso", "300000", "1000000", "88849", "Revenus", "Erreur"):
            assert private not in message


def test_return_to_adviser_sends_nothing(
    smtp: list[str], api: Api, clients: dict[str, int]
) -> None:
    identifier = submit(api("CONSEILLER"), clients, "D002")
    smtp.clear()
    body = {"decision": "RETOURNEE", "motif": "Montant à corriger"}
    api("ANALYSTE").post(f"{V1}/demandes/{identifier}/decision", json=body)
    assert smtp == []


def test_mail_failure_never_blocks_a_decision(
    monkeypatch: pytest.MonkeyPatch, api: Api, clients: dict[str, int]
) -> None:
    monkeypatch.setenv("SCORING_SMTP_HOST", "127.0.0.1")
    monkeypatch.setenv("SCORING_SMTP_PORT", "1")
    monkeypatch.setattr(notifications, "RETRY_SECONDS", 0)
    get_settings.cache_clear()
    submit(api("CONSEILLER"), clients, "D002")


def test_no_server_configured() -> None:
    settings = Settings(secret_key=SecretStr("x" * 32))
    notification = Notification(("a@example.com",), "D001", StatutDemande.APPROUVEE)
    assert send(notification, settings) is False
