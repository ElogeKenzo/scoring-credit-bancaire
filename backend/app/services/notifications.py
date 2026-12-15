"""Notifications par e-mail : référence du dossier seulement, sans montant ni nom."""

import smtplib
import ssl
import time
from dataclasses import dataclass
from email.message import EmailMessage

from app.core.config import Settings
from app.core.logging import get_logger
from app.domain.etats import StatutDemande

logger = get_logger("notifications")

ATTEMPTS = 3
RETRY_SECONDS = 5

_TEXTES = {
    StatutDemande.EN_ETUDE: ("Dossier à étudier", "Le dossier {reference} est à étudier."),
    StatutDemande.APPROUVEE: ("Dossier approuvé", "Le dossier {reference} est approuvé."),
    StatutDemande.REJETEE: ("Dossier rejeté", "Le dossier {reference} est rejeté."),
}


@dataclass(frozen=True, slots=True)
class Notification:
    destinataires: tuple[str, ...]
    reference: str
    statut: StatutDemande


def send(notification: Notification, settings: Settings) -> bool:
    """Exécutée après la réponse HTTP : un échec d'envoi n'annule jamais une décision."""
    if not notification.destinataires or settings.smtp_host is None:
        return False
    subject, body = _TEXTES[notification.statut]
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
                if settings.smtp_starttls:
                    smtp.starttls(context=ssl.create_default_context())
                if settings.smtp_user and settings.smtp_password:
                    smtp.login(settings.smtp_user, settings.smtp_password.get_secret_value())
                # Un message par destinataire : les adresses ne sont pas divulguées entre elles.
                for recipient in notification.destinataires:
                    message = EmailMessage()
                    message["From"] = settings.smtp_sender
                    message["To"] = recipient
                    message["Subject"] = f"{subject} : {notification.reference}"
                    message.set_content(
                        body.format(reference=notification.reference)
                        + "\n\nConnectez-vous à l'application pour le consulter.\n"
                    )
                    smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            logger.warning(
                "envoi de notification échoué",
                extra={"champs": {"tentative": attempt, "erreur": type(exc).__name__}},
            )
            if attempt < ATTEMPTS:
                time.sleep(RETRY_SECONDS)
        else:
            return True
    logger.error("notification abandonnée")
    return False
