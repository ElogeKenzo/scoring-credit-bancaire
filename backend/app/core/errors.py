"""Erreurs applicatives, rendues au format unique ``{code, message, details}``."""

from typing import Any


class AppError(Exception):
    status = 500
    code = "ERREUR_INTERNE"

    def __init__(self, message: str, details: list[dict[str, Any]] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or []


class NonAuthentifieError(AppError):
    status = 401
    code = "NON_AUTHENTIFIE"


class AccesRefuseError(AppError):
    status = 403
    code = "ACCES_REFUSE"


class IntrouvableError(AppError):
    status = 404
    code = "INTROUVABLE"


class ConflitError(AppError):
    status = 409
    code = "CONFLIT"


class DonneesInvalidesError(AppError):
    status = 422
    code = "DONNEES_INVALIDES"


class CompteVerrouilleError(AppError):
    status = 423
    code = "COMPTE_VERROUILLE"


class TropDeRequetesError(AppError):
    status = 429
    code = "TROP_DE_REQUETES"
